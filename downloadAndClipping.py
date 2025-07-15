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
MIN_SEGMENT_LENGTH = 5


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
    with YoutubeDL({'quiet': True}) as ydl:
        info = ydl.extract_info(url, download=False)
        formats = info['formats']

        # Prefer: 4K60, VP9/AV1, SDR (exclude HDR by dynamic_range or format_note)
        preferred_formats = [
            f for f in formats
            if f.get('height') == 2160 and
               f.get('fps') == 60 and
               f.get('vcodec', '').startswith(('vp9', 'av01')) and
               'hdr' not in (f.get('format_note', '') or '').lower() and
               not f.get('dynamic_range', '').lower().startswith('hdr')
        ]

        if not preferred_formats:
            print("No SDR 4K60 formats found.")

        best = sorted(preferred_formats, key=lambda f: f.get('tbr', 0), reverse=True)[0]

        # Download the selected video + best audio
        ydl_opts = {
            'format': f"{best['format_id']}+bestaudio",
            'outtmpl': f"{TEMP_DIR}/{info['id']}.{info['ext']}",
            'quiet': True,
        }

        with YoutubeDL(ydl_opts) as downloader:
            downloader.download([url])

        return f"{TEMP_DIR}/{info['id']}.{info['ext']}"

def detect_scenes(video_path):
    threshold = 0.15
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel", "info",
        "-i", str(video_path),
        "-vf", f"scale=iw/8:ih/8,select='gt(scene,{threshold})',showinfo",
        "-an",
        "-f", "null",
        "-"
    ]
    result = subprocess.run(cmd, stderr=subprocess.PIPE, text=True)
    return sorted([float(match) for match in re.findall(r'pts_time:(\d+\.\d+)', result.stderr)])

def segment_scenes(cut_timestamps, clip_length=5.0):
    segments = []
    cut_timestamps = sorted(cut_timestamps)

    if not cut_timestamps or cut_timestamps[0] != 0.0:
        cut_timestamps.insert(0, 0.0)

    for i in range(len(cut_timestamps) - 1):
        start = cut_timestamps[i]
        next_cut = cut_timestamps[i + 1]
        duration = next_cut - start

        # Nur verwenden, wenn genug Platz für genau 5 Sekunden ist
        if duration >= clip_length:
            end = start + clip_length
            segments.append({
                "start": round(start, 3),
                "end": round(end, 3),
                "duration": round(clip_length, 3),
                "type": "fixed_5s_clip"
            })

    return segments

def export_clip_ffmpeg(input_path, start, end, output_path):
    try:
        command = [
            "ffmpeg",
            "-y",
            "-i", input_path,
            "-ss", str(start),
            "-to", str(end),
            "-c","copy",
            output_path
        ]
        subprocess.run(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception as e:
        print(f"❌ Fehler beim Export mit FFmpeg: {e}")

def export_all_clips(video_path, segments):
    base_name = os.path.splitext(os.path.basename(video_path))[0]
    output_dir = "./video_clips"
    tight_dir = "./tight_clips"
    os.makedirs(output_dir, exist_ok=True)
    os.makedirs(tight_dir, exist_ok=True)

    for i, seg in enumerate(segments):
        clip_name = f"{base_name}_clip_{i:04d}.mp4"
        out_path = os.path.join(output_dir, clip_name)
        export_clip_ffmpeg(video_path, seg["start"], seg["end"], out_path)

#        if seg["tight"]:
#            tight_path = os.path.join(tight_dir, clip_name)
#            export_clip_ffmpeg(video_path, seg["start"], seg["end"], tight_path)



def process_video(url):
    """Process a single video from valid_urls.json."""
    # Step 1: Get metadata (no download)
    '''with YoutubeDL({'quiet': True}) as ydl:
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
                return False'''
    
    # Step 2: Download full video
    print(f"⬇️ Downloading: {url}")
    video_path = download_full_video(url)
    
    # Step 3: Segment and export
    timestamps = detect_scenes(video_path)
    if len(timestamps) < 2:  # No scenes detected
        print(f"⏭️ Skipping (no scenes): {url}")
        os.remove(video_path)
        return False
    
    print(f"✂️ Clipping into {len(timestamps)-1} segments...")
    segments = segment_scenes(timestamps)
    export_all_clips(video_path, segments)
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
