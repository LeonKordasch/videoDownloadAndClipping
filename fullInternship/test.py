from yt_dlp import YoutubeDL
from concurrent.futures import ThreadPoolExecutor, as_completed
import os

SEARCH_QUERY = "4k nature"
MAX_RESULTS = 10
OUTPUT_FILE = "valid_urls.txt"

def is_valid_format(f):
    resolution = f"{f.get('width', '')}x{f.get('height', '')}"
    fps = f.get('fps', 0)
    vcodec = f.get('vcodec', '')
    return (
        resolution == "3840x2160" and
        fps == 60 and
        (vcodec.startswith("av01") or vcodec.startswith("vp9"))
    )

def extract_video_info(video):
    url = f"https://www.youtube.com/watch?v={video.get('id')}"
    ydl_opts = {
        'quiet': True,
        'skip_download': True,
    }

    try:
        with YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            if info.get("license"):
                print(f"⛔ Lizenzbeschränkt: {url}")
                return None
            for f in info.get("formats", []):
                if is_valid_format(f):
                    print(f"✅ Gültig: {url}")
                    return url
            print(f"⚠️ Kein gültiges Format: {url}")
            return None
    except Exception as e:
        print(f"❌ Fehler bei {url}: {e}")
        return None

def main():
    # Schritt 1: 1000 Suchergebnisse holen
    print("🔍 Suche nach Videos...")
    ydl_opts = {
        'quiet': True,
        'extract_flat': True,
        'skip_download': True,
        'force_generic_extractor': False,
    }

    search_url = f"ytsearch{MAX_RESULTS}:{SEARCH_QUERY}"
    with YoutubeDL(ydl_opts) as ydl:
        result = ydl.extract_info(search_url, download=False)
        entries = result.get("entries", [])
        print(f"🔎 {len(entries)} Videos gefunden")

    # Schritt 2: Parallel analysieren
    valid_urls = []
    print("🧪 Überprüfe Formate...")
    max_threads = os.cpu_count() * 2  # Hyperthreading nutzen
    with ThreadPoolExecutor(max_workers=max_threads) as executor:
        futures = [executor.submit(extract_video_info, video) for video in entries]
        for future in as_completed(futures):
            result = future.result()
            if result:
                valid_urls.append(result)

    # Schritt 3: Speichern
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        for url in valid_urls:
            f.write(url + "\n")

    print(f"\n✅ {len(valid_urls)} gültige Videos gefunden.")
    print(f"💾 Gespeichert in: {OUTPUT_FILE}")

if __name__ == "__main__":
    main()

