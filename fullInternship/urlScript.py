import json
import os
from yt_dlp import YoutubeDL
from concurrent.futures import ThreadPoolExecutor, as_completed

INPUT_FILE = "input_queries.json"  # New input file
OUTPUT_FILE = "valid_urls.json"

def is_valid_format(f):
    resolution = f"{f.get('width', '')}x{f.get('height', '')}"
    fps = f.get('fps', 0)
    vcodec = f.get('vcodec', '')
    return (
        resolution == "3840x2160" and
        fps == 60 and
        (vcodec.startswith("vp9") or vcodec.startswith("h264") or vcodec.startswith("av1"))
    )
def extract_video_info(video):
    url = f"https://www.youtube.com/watch?v={video.get('id')}"
    ydl_opts = {
        'quiet': True,
        'skip_download': True,
        'extract_flat': True,
    }
    try:
        with YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            
            # Skip static/long videos early
            if (info.get('duration', 0) > 5*3600 or  # >5 hours
                'ambient' in info.get('title', '').lower() or
                'live cam' in info.get('title', '').lower()):
                print(f"⏭️ Skipping (likely static): {url}")
                return None
            
            # Rest of your checks (resolution, FPS, etc.)
            for f in info.get("formats", []):
                if is_valid_format(f):
                    return url
            return None
    except Exception as e:
        print(f"❌ Error: {url} - {e}")
        return None

def load_existing_urls():
    if not os.path.exists(OUTPUT_FILE):
        return []
    with open(OUTPUT_FILE, "r", encoding="utf-8") as f:
        try:
            data = json.load(f)
            return data if isinstance(data, list) else []
        except json.JSONDecodeError:
            return []

def save_urls(url_list):
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(url_list, f, indent=2, ensure_ascii=False)

def process_query(query, max_results):
    print(f"🔍 Suche nach Videos für: '{query}'...")
    ydl_opts = {
        'quiet': True,
        'extract_flat': True,
        'skip_download': True,
        'force_generic_extractor': False,
    }

    search_url = f"ytsearch{max_results}:{query}"
    with YoutubeDL(ydl_opts) as ydl:
        result = ydl.extract_info(search_url, download=False)
        return result.get("entries", [])

def main():
    # Load queries from input file
    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        queries = json.load(f)
    
    valid_urls = load_existing_urls()
    valid_urls_set = set(valid_urls)

    for query_data in queries:
        query = query_data["query"]
        max_results = query_data["max_results"]
        
        entries = process_query(query, max_results)
        print(f"🔎 {len(entries)} Videos gefunden für '{query}'")

        print("🧪 Überprüfe Formate...")
        max_threads = os.cpu_count() * 2
        with ThreadPoolExecutor(max_workers=max_threads) as executor:
            futures = [executor.submit(extract_video_info, video) for video in entries]
            for future in as_completed(futures):
                url = future.result()
                if url and url not in valid_urls_set:
                    valid_urls.append(url)
                    valid_urls_set.add(url)

    save_urls(valid_urls)
    print(f"\n✅ {len(valid_urls)} gültige Videos gefunden.")
    print(f"💾 Gespeichert in: {OUTPUT_FILE}")

if __name__ == "__main__":
    main()