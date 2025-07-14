import json
import os
import re
import subprocess
from yt_dlp import YoutubeDL

# Config
VALID_URLS_FILE = "valid_urls.json"  # Only use this file
OUTPUT_CLIPS_DIR = "./video_clips"
TIGHT_CLIPS_DIR = "./tight_clips"
TEMP_DIR = "./temp"
MAX_DURATION = 7 * 3600  # Skip videos >7 hours
SAMPLE_DURATION = 120  # 2-minute sample for videos >1h
MIN_SCENE_CHANGES = 5  # Minimum scene cuts to qualify as "dynamic"

# Ensure directories exist
os.makedirs(OUTPUT_CLIPS_DIR, exist_ok=True)
os.makedirs(TIGHT_CLIPS_DIR, exist_ok=True)
os.makedirs(TEMP_DIR, exist_ok=True)

def download_sample(video_url, duration=120):
    """Download a short sample for analysis."""
    ydl_opts = {
        'format': 'best[height<=720]',
        'outtmpl': f'{TEMP_DIR}/%(id)s.%(ext)s',
        'quiet': True,
        'playlist_items': '1',
        'max_duration': duration,
    }
    with YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(video_url, download=True)
        return f"{TEMP_DIR}/{info['id']}.{info['ext']}"

def is_video_dynamic(video_path):
    """Check if video has enough scene changes."""
    cmd = [
        'ffmpeg',
        '-i', video_path,
        '-vf', 'scale=iw/4:ih/4,select=gt(scene,0.15),showinfo',
        '-an',
        '-f', 'null', '-'
    ]
    result = subprocess.run(cmd, stderr=subprocess.PIPE, text=True)
    scene_changes = len(re.findall(r'pts_time:(\d+\.\d+)', result.stderr))
    #os.remove(video_path)  # Delete sample after check
    return scene_changes >= MIN_SCENE_CHANGES

def download_full_video(url):
    """Download full video in 4K60 SDR (VP9/AV1 preferred)."""
    ydl_opts = {
        'format': (
            # 4K60 VP9/AV1 SDR preferred
            'bestvideo[width=3840][height=2160][fps=60][vcodec^=vp9][hdr<=0]+bestaudio/'
            'bestvideo[width=3840][height=2160][fps=60][vcodec^=av01][hdr<=0]+bestaudio/'
            # 4K60 any codec
            'bestvideo[width=3840][height=2160][fps=60]+bestaudio/'
        ),
        'outtmpl': f'{TEMP_DIR}/%(id)s.%(ext)s',
        'quiet': True,
        'merge_output_format': 'mp4',
    }
    with YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        return f"{TEMP_DIR}/{info['id']}.{info['ext']}"


def detect_scenes(video_path):
    threshold = 0.15
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel", "info",
        "-i", str(video_path),
        "-vf", f"scale=iw/4:ih/4,select='gt(scene,{threshold})',showinfo",
        "-an",
        "-f", "null",
        "-"
    ]
    result = subprocess.run(cmd, stderr=subprocess.PIPE, text=True)
    return sorted([float(match) for match in re.findall(r'pts_time:(\d+\.\d+)', result.stderr)])

def export_clips(video_path, timestamps):
    """Export clips and delete original."""
    base_name = os.path.splitext(os.path.basename(video_path))[0]
    for i, (start, end) in enumerate(zip(timestamps[:-1], timestamps[1:])):
        if end - start < 5.0:  # Skip very short segments
            continue
        clip_path = f"{OUTPUT_CLIPS_DIR}/{base_name}_clip_{i:03d}.mp4"
        subprocess.run([
            'ffmpeg', '-y',
            '-i', video_path,
            '-ss', str(start),
            '-to', str(end),
            '-c:v', 'libx264',
            '-pix_fmt', 'yuv420p',
            '-crf', '18',
            '-preset', 'veryfast',
            '-c:a', 'copy',
            clip_path
        ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    #os.remove(video_path)  # Clean up original

def process_video(url):
    """Process a single video from valid_urls.json."""
    # Step 1: Get metadata (no download)
    with YoutubeDL({'quiet': True}) as ydl:
        info = ydl.extract_info(url, download=False)
        duration = info.get('duration', 0)
        
        # Skip if too long or likely static
        if duration > MAX_DURATION:
            print(f"⏭️ Skipping (too long): {url}")
            return False
        if duration > 3600:  # >1 hour: download sample first
            sample_path = download_sample(url)
            if not is_video_dynamic(sample_path):
                print(f"⏭️ Skipping (static): {url}")
                return False
    
    # Step 2: Download full video
    print(f"⬇️ Downloading: {url}")
    video_path = download_full_video(url)
    
    # Step 3: Segment and export
    timestamps = detect_scenes(video_path)
    if len(timestamps) < 2:  # No scenes detected
        print(f"⏭️ Skipping (no scenes): {url}")
        #os.remove(video_path)
        return False
    
    print(f"✂️ Clipping into {len(timestamps)-1} segments...")
    export_clips(video_path, timestamps)
    #os.remove(video_path)
    return True

def main():
    """Process only URLs from valid_urls.json."""
    try:
        with open(VALID_URLS_FILE, 'r') as f:
            urls = json.load(f)
    except FileNotFoundError:
        print(f"❌ Error: {VALID_URLS_FILE} not found. Run urlScript.py first.")
        return

    print(f"Found {len(urls)} URLs in {VALID_URLS_FILE}")
    for url in urls:
        process_video(url)

if __name__ == "__main__":
    main()