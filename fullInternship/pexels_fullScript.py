import os
import json
import requests
import subprocess
import shutil
from urllib.parse import quote

PEXELS_API_KEY = "YOUR_KEY"
OUTPUT_DIR = "./pexel_video_clips"
METADATA_FILE = "./downloaded_videos.json"

HEADERS = {"Authorization": PEXELS_API_KEY}
PER_PAGE = 80  # Maximale API-Größe

if not os.path.exists(OUTPUT_DIR):
    os.makedirs(OUTPUT_DIR)

# Lade Query-Datei
with open("search_queries.json", "r") as f:
    query_data = json.load(f)

queries = query_data.get("queries", [])
users = query_data.get("users", [])

# Lade existierende Metadaten falls vorhanden
if os.path.exists(METADATA_FILE):
    with open(METADATA_FILE, "r") as f:
        metadata_log = json.load(f)
else:
    metadata_log = []

def download_and_check(video):
    video_id = video["id"]
    url = video["video_files"][0]["link"]  # Höchste Auflösung wird zuerst geliefert
    temp_file = f"/tmp/{video_id}.mp4"

    try:
        # Download
        r = requests.get(url, stream=True, timeout=60)
        with open(temp_file, "wb") as f:
            for chunk in r.iter_content(chunk_size=8192):
                f.write(chunk)

        # Metadaten prüfen
        ffprobe_cmd = [
            "ffprobe", "-v", "error",
            "-select_streams", "v:0",
            "-show_entries", "stream=width,height,r_frame_rate,pix_fmt,duration",
            "-of", "default=noprint_wrappers=1:nokey=0",
            temp_file
        ]
        result = subprocess.run(ffprobe_cmd, capture_output=True, text=True)
        output = result.stdout

        width = height = fps = pix_fmt = duration = None
        for line in output.strip().split("\n"):
            if line.startswith("width="):
                width = int(line.split("=")[1])
            elif line.startswith("height="):
                height = int(line.split("=")[1])
            elif line.startswith("r_frame_rate="):
                num, denom = line.split("=")[1].split("/")
                fps = float(num) / float(denom)
            elif line.startswith("pix_fmt="):
                pix_fmt = line.split("=")[1]
            elif line.startswith("duration="):
                duration = float(line.split("=")[1])

        # Gültigkeitsprüfung
        valid = True
        issues = []

        if fps < 30:
            valid = False
            issues.append(f"Framerate zu niedrig ({fps:.2f} FPS)")

        if pix_fmt not in ["yuv420p", "yuv422p"]:
            valid = False
            issues.append(f"Pixelformat nicht 8-bit SDR ({pix_fmt})")

        # Metadaten speichern
        metadata_log.append({
            "id": video_id,
            "url": url,
            "width": width,
            "height": height,
            "fps": fps,
            "pix_fmt": pix_fmt,
            "duration": duration,
            "valid": valid,
            "issues": issues
        })

        # Video speichern
        if valid:
            output_path = os.path.join(OUTPUT_DIR, f"{video_id}.mp4")
            shutil.move(temp_file, output_path)
            print(f"✔️ Video {video_id} gespeichert.")
        else:
            os.remove(temp_file)
            print(f"❌ Video {video_id} ignoriert: {', '.join(issues)}")

    except Exception as e:
        if os.path.exists(temp_file):
            os.remove(temp_file)
        print(f"⚠️ Fehler bei Video {video_id}: {str(e)}")

def search_videos(query, max_valid=1000000):
    page = 1
    valid_count = 0

    while True:
        url = f"https://api.pexels.com/videos/search?query={quote(query)}&per_page={PER_PAGE}&page={page}"
        r = requests.get(url, headers=HEADERS)
        if r.status_code != 200:
            print(f"❗ Fehler bei Suchanfrage '{query}': {r.status_code}")
            break

        data = r.json()
        videos = data.get("videos", [])
        if not videos:
            break

        for video in videos:
            download_and_check(video)

            # Prüfe, ob das Video gültig war
            if metadata_log[-1]["valid"]:
                valid_count += 1

            if valid_count >= max_valid:
                print(f"✅ Genug gültige Videos für '{query}' gefunden ({valid_count}).")
                return

        if len(videos) < PER_PAGE:
            break  # Letzte Seite
        page += 1


def get_user_videos(user_name):
    # Entferne "@" und encode
    user = user_name.replace("@", "")
    url = f"https://api.pexels.com/videos/search?user={quote(user)}&per_page={PER_PAGE}"
    r = requests.get(url, headers=HEADERS)
    if r.status_code != 200:
        print(f"❗ Fehler bei Benutzer {user_name}: {r.status_code}")
        return

    data = r.json()
    for video in data.get("videos", []):
        download_and_check(video)

# Queries verarbeiten
for q in queries:
    print(f"🔍 Suche nach: {q}")
    search_videos(q)

for user in users:
    print(f"🔍 Hole Videos von Benutzer: {user}")
    get_user_videos(user)

# Metadaten speichern
with open(METADATA_FILE, "w") as f:
    json.dump(metadata_log, f, indent=2)
