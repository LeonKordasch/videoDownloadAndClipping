import json
import os
from yt_dlp import YoutubeDL

INPUT_FILE = "valid_urls.json"
DOWNLOAD_DIR = "./fastlocal/ki_project/videos"

def load_urls(json_file):
    with open(json_file, "r", encoding="utf-8") as f:
        return json.load(f)

def download_video(url, output_dir):
    os.makedirs(output_dir, exist_ok=True)
    ydl_opts = {
        'format': 'bv[width=3840][height=2160][fps=60][vcodec^=h264]/bv[width=3840][height=2160][fps=60][vcodec^=vp9]/b',  # bevorzugt av01 oder vp9 in 4k60fps
        'outtmpl': os.path.join(output_dir, '%(id)s.%(ext)s'),
        'quiet': False,
        'no_warnings': True,
        'noprogress': False,
        # Falls CUDA Encoding am Server verfügbar ist, kannst du es hier einbauen, z.B.:
        # 'postprocessors': [{'key': 'FFmpegVideoConvertor', 'preferedformat': 'mp4'}],
        # Für einfaches Downloaden ohne Rekodierung reicht das obige Format.
    }
    try:
        with YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])
        print(f"✅ Download abgeschlossen: {url}")
    except Exception as e:
        print(f"❌ Fehler beim Download von {url}: {e}")

def main():
    urls = load_urls(INPUT_FILE)
    print(f"Starte Download von {len(urls)} Videos...")
    for url in urls:
        download_video(url, DOWNLOAD_DIR)

if __name__ == "__main__":
    main()

