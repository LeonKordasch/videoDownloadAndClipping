import json
import os
import re
import subprocess
import random
from yt_dlp import YoutubeDL

# Config
VALID_URLS_FILE = "valid_urls.json"
OUTPUT_CLIPS_DIR = "./video_clips"
TIGHT_CLIPS_DIR = "./tight_clips"
TEMP_DIR = "./temp"
MAX_DURATION = 7 * 3600  # 7 hours
SAMPLE_DURATION = 200  # 30-second samples
MIN_SCENE_CHANGES = 5  # Minimum scene cuts
MIN_SEGMENT_LENGTH = 5
NUM_SAMPLES = 6  # Number of random samples to check
COOKIE_FILE = "cookies.txt"  # Path to your cookies file

# Ensure directories exist
os.makedirs(OUTPUT_CLIPS_DIR, exist_ok=True)
os.makedirs(TIGHT_CLIPS_DIR, exist_ok=True)
os.makedirs(TEMP_DIR, exist_ok=True)

# Common YT-DLP options with cookie authentication
COMMON_YTDL_OPTS = {
    'cookiefile': COOKIE_FILE,
    'extractor_args': {'youtube': {'skip': ['authcheck']}},
    'quiet': True,
    'no_warnings': True,
    'retries': 10,
    'socket_timeout': 30,
    'extract_flat': False,
}

def download_sample_segments(video_url, duration=SAMPLE_DURATION, num_samples=NUM_SAMPLES):
    ydl_opts = { ... }  # Deine bestehenden Optionen

    with YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(video_url, download=False)
        total_duration = info.get('duration', 0)

        # Feste Zeitpunkte (z. B. nach 20, 40, 60 Minuten)
        segments = [
            {'start_time': 1200, 'end_time': 1300},  # 20:00–20:30
            {'start_time': 2400, 'end_time': 2470},  # 40:00–40:30
            {'start_time': 3600, 'end_time': 3680},  # 60:00–60:30
        ]
        
        ydl_opts['download_ranges'] = lambda _, __: segments
        with YoutubeDL(ydl_opts) as ydl_download:
            ydl_download.download([video_url])
        
        return [f"{TEMP_DIR}/{info['id']}_{i}.{info['ext']}" for i in range(len(segments))]

def is_video_dynamic(video_paths, min_changes_per_sample=1, min_total_changes=3):
    print(f"\n🔬 Starte Dynamik-Check für {len(video_paths)} Stichproben...")
    total_changes = 0
    samples_with_changes = 0

    for path in video_paths:
        try:
            cmd = [
                'ffmpeg',
                '-hide_banner',
                '-i', path,
                '-vf', 'scale=iw/4:ih/4,select=gt(scene,0.03)',  # 👈 Threshold reduziert & Auflösung erhöht
                '-an',
                '-f', 'null', '-',
                '-sws_flags', 'bicubi'
            ]
            result = subprocess.run(cmd, stderr=subprocess.PIPE, text=True, timeout=60)
            
            # Extrahiere alle Szenenwechsel-Zeitpunkte
            scene_times = re.findall(r'pts_time:([\d.]+)', result.stderr)
            scene_changes = len(scene_times)
            print(f"  📹 {os.path.basename(path)}: {scene_changes} Szenenwechsel (Zeitpunkte: {scene_times[:3]}...)")

            if scene_changes >= min_changes_per_sample:
                samples_with_changes += 1
            total_changes += scene_changes

        except Exception as e:
            print(f"⚠️ Fehler bei {path}: {e}")

    print(f"📊 Ergebnis: Total={total_changes} | Samples mit Wechseln={samples_with_changes}/{len(video_paths)}")
    return total_changes >= min_total_changes and samples_with_changes >= max(1, len(video_paths) // 2)

def download_full_video(url):
    """Download full video with cookie authentication and best format selection."""
    ydl_opts = {
        **COMMON_YTDL_OPTS,
        'outtmpl': f'{TEMP_DIR}/%(id)s.%(ext)s',
    }
    
    with YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=False)
        formats = info.get('formats', [])
        
        # Select best SDR 4K60 format
        preferred_formats = [
            f for f in formats
            if f.get('height') == 2160 and
               f.get('fps') == 60 and
               f.get('vcodec', '').startswith(('vp9', 'av01')) and
               'hdr' not in (f.get('format_note', '') or '').lower()
        ]
        
        if not preferred_formats:
            print("⚠️ No SDR 4K60 formats found, falling back to best available")
            best_format = 'bestvideo[height<=2160]+bestaudio'
        else:
            best_format = sorted(preferred_formats, key=lambda f: f.get('tbr', 0), reverse=True)[0]['format_id']
            best_format = f"{best_format}+bestaudio"
        
        ydl_opts['format'] = best_format
        
        try:
            with YoutubeDL(ydl_opts) as downloader:
                downloader.download([url])
            
            # Cut 14-20 minute segment
            original_file = f"{TEMP_DIR}/{info['id']}.{info['ext']}"
            clipped_file = f"{TEMP_DIR}/{info['id']}_14to20min.mp4"
            
            ffmpeg_cmd = [
                'ffmpeg',
                '-y',
                '-i', original_file,
                '-ss', "00:14:00",
                '-t', "00:06:00",
                '-c', 'copy',
                clipped_file
            ]
            subprocess.run(ffmpeg_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            os.remove(original_file)
            
            return clipped_file
        except Exception as e:
            print(f"❌ Failed to download video: {e}")
            if os.path.exists(original_file):
                os.remove(original_file)
            return None

def detect_scenes(video_path):
    """Detect scene changes in video."""
    threshold = 0.2
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-i", video_path,
        "-vf", f"scale=iw/8:ih/8,select='gt(scene,{threshold})',showinfo",
        "-an",
        "-f", "null",
        "-sws_flags", "bicubi"
        "-"
    ]
    result = subprocess.run(cmd, stderr=subprocess.PIPE, text=True)
    return sorted([float(match) for match in re.findall(r'pts_time:(\d+\.\d+)', result.stderr)])

def segment_scenes(cut_timestamps, clip_length=5.0):
    """Create segments from scene cuts."""
    segments = []
    cut_timestamps = sorted(cut_timestamps)
    
    if not cut_timestamps or cut_timestamps[0] != 0.0:
        cut_timestamps.insert(0, 0.0)
    
    for i in range(len(cut_timestamps) - 1):
        start = cut_timestamps[i]
        next_cut = cut_timestamps[i + 1]
        duration = next_cut - start
        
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
    """Export video clip using FFmpeg."""
    try:
        command = [
            "ffmpeg",
            "-y",
            "-i", input_path,
            "-ss", str(start),
            "-to", str(end),
            "-c", "copy",
            output_path
        ]
        subprocess.run(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception as e:
        print(f"❌ Clip export failed: {e}")

def export_all_clips(video_path, segments):
    """Export all video clips."""
    base_name = os.path.splitext(os.path.basename(video_path))[0]
    
    for i, seg in enumerate(segments):
        clip_name = f"{base_name}_clip_{i:04d}.mp4"
        out_path = os.path.join(OUTPUT_CLIPS_DIR, clip_name)
        export_clip_ffmpeg(video_path, seg["start"], seg["end"], out_path)

def process_video(url):
    """Überarbeitete Video-Verarbeitung mit flexibleren Regeln"""
    print(f"\n🔗 Verarbeite: {url}")
    
    # 1. Video-Info abrufen
    try:
        with YoutubeDL(COMMON_YTDL_OPTS) as ydl:  # Hier wurde YTDL_OPTS durch COMMON_YTDL_OPTS ersetzt
            info = ydl.extract_info(url, download=False)
            duration = info.get('duration', 0)
            
            if duration > MAX_DURATION:
                print(f"⏭️ Übersprungen (zu lang): {duration//3600}h")
                return False
                
            # Für sehr lange Videos andere Regeln
            is_long_video = duration > 1800  # >30 Minuten
    except Exception as e:
        print(f"❌ Info-Abruf fehlgeschlagen: {str(e)}")
        return False
    
    # 2. Dynamik prüfen (mit angepassten Regeln für lange Videos)
    if duration > 300:  # >5 Minuten
        print("🔍 Prüfe Video-Dynamik...")
        samples = download_sample_segments(url)
        
        # Angepasste Schwellenwerte für lange Videos
        if is_long_video:
            if not is_video_dynamic(samples, min_changes_per_sample=0, min_total_changes=2):
                print("⏭️ Übersprungen (statischer Inhalt in Stichproben)")
                return False
        else:
            if not is_video_dynamic(samples):
                print("⏭️ Übersprungen (statischer Inhalt)")
                return False
        
        # Download and process video
        try:  # Hier wurde das fehlende try hinzugefügt
            print(f"⬇️ Downloading: {url}")
            video_path = download_full_video(url)
            if not video_path:
                return False
            
            print("🔎 Detecting scene changes...")
            timestamps = detect_scenes(video_path)
            if len(timestamps) < 2:
                print(f"⏭️ Skipping (no scenes detected): {url}")
                os.remove(video_path)
                return False
            
            print(f"✂️ Creating {len(timestamps)-1} segments...")
            segments = segment_scenes(timestamps)
            export_all_clips(video_path, segments)
            os.remove(video_path)
            
            print(f"✅ Successfully processed: {url}")
            return True
        except Exception as e:  # Jetzt ist das except korrekt eingerückt und hat ein zugehöriges try
            print(f"❌ Error processing {url}: {str(e)}")
            return False

def main():
    """Main processing loop."""
    try:
        with open(VALID_URLS_FILE, 'r') as f:
            urls = json.load(f)
    except FileNotFoundError:
        print(f"❌ Error: {VALID_URLS_FILE} not found")
        return
    
    print(f"🔗 Found {len(urls)} URLs in {VALID_URLS_FILE}")
    for url in urls:
        process_video(url)

if __name__ == "__main__":
    main()