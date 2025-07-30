import os
import subprocess
import json
import time
from scenedetect import VideoManager, SceneManager
from scenedetect.detectors import ContentDetector

# Settings
INPUT_DIR = './fastlocal/ki_project/videos'
OUTPUT_DIR = './fastlocal/ki_project/video_clips'
CLIP_LENGTH = 5  # Sekunden

USE_CUDA = True
USE_FFMPEG_HWACCEL = True

# Analyse-Settings (runtergerechnet für Performance)
ANALYSE_RESOLUTION = (960, 540)
ANALYSE_FPS = 15

def get_video_info(video_path):
    cmd = [
        'ffprobe', '-v', 'error', '-select_streams', 'v:0',
        '-show_entries', 'stream=codec_name,width,height,r_frame_rate,duration',
        '-of', 'json', video_path
    ]
    result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    info = json.loads(result.stdout)
    if not info.get('streams'):
        return None
    stream = info['streams'][0]
    codec = stream['codec_name']
    width = stream['width']
    height = stream['height']
    fps = eval(stream['r_frame_rate'])
    duration = float(stream.get('duration', 0))
    return {
        'codec': codec,
        'width': width,
        'height': height,
        'fps': fps,
        'duration': duration
    }

def can_use_hwaccel(codec):
    if codec == 'av1':  # meist nicht unterstützt
        return False
    return USE_CUDA and USE_FFMPEG_HWACCEL

def detect_scenes(video_path, threshold=30.0):
    """
    Nutzt PySceneDetect ContentDetector auf einer heruntergerechneten Version für Szenenerkennung.
    Gibt Liste von Schnittzeiten (Sekunden) zurück.
    """
    # VideoManager mit Downscale
    video_manager = VideoManager([video_path])
    scene_manager = SceneManager()
    scene_manager.add_detector(ContentDetector(threshold=threshold))

    # Downscale Faktor berechnen
    info = get_video_info(video_path)
    if info is None:
        return []

    scale_w = info['width'] / ANALYSE_RESOLUTION[0]
    scale_h = info['height'] / ANALYSE_RESOLUTION[1]
    scale_factor = min(scale_w, scale_h)

    video_manager.set_downscale_factor(scale_factor)
    video_manager.start()
    scene_manager.detect_scenes(frame_source=video_manager)
    scene_list = scene_manager.get_scene_list()

    # Szene starten (Sekunden)
    cut_times = [scene[0].get_seconds() for scene in scene_list]

    video_manager.release()
    return cut_times

def create_clip(video_path, start, end, output_path, codec, fps, width, height):
    hwaccel_args = []
    hwaccel_encode = []
    if can_use_hwaccel(codec):
        hwaccel_args = ['-hwaccel', 'cuda']
        hwaccel_encode = ['-c:v', 'h264_nvenc']
    else:
        hwaccel_encode = ['-c:v', 'libx264']

    cmd = [
        'ffmpeg',
        '-y',
        *hwaccel_args,
        '-i', video_path,
        '-ss', str(start),
        '-t', str(end - start),
        '-vf', f'scale={width}:{height},format=yuv420p',
        '-r', str(fps),
        *hwaccel_encode,
        '-preset', 'fast',
        '-crf', '18',
        '-movflags', '+faststart',
        output_path
    ]
    try:
        subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        return True
    except subprocess.CalledProcessError as e:
        print(f"Fehler beim Erstellen des Clips: {e.stderr.decode()}")
        return False

def process_video(video_path):
    done_marker = video_path + ".done"
    if os.path.exists(done_marker):
        print(f"Video schon verarbeitet, übersprungen: {os.path.basename(video_path)}")
        return

    info = get_video_info(video_path)
    if not info:
        print(f"Konnte Video-Info nicht lesen: {video_path}")
        return

    print(f"Verarbeite: {os.path.basename(video_path)}")

    cuts = detect_scenes(video_path)
    print(f"Szenenschnitte erkannt: {cuts}")

    duration = info['duration']
    clips = []

    # Szenenschnitte plus Start und Ende als Marker
    cut_points = [0.0] + cuts + [duration]

    # Erstelle Clips nur wenn mindestens CLIP_LENGTH Sek ohne Schnitt dazwischen
    for i in range(len(cut_points)-1):
        segment_start = cut_points[i]
        segment_end = cut_points[i+1]
        segment_duration = segment_end - segment_start

        # Im Segment Clips der Länge CLIP_LENGTH erzeugen, ohne Szenenschnitt drin
        n_clips = int(segment_duration // CLIP_LENGTH)
        for c in range(n_clips):
            clip_start = segment_start + c * CLIP_LENGTH
            clip_end = clip_start + CLIP_LENGTH
            clips.append((clip_start, clip_end))

    if not clips:
        print("Keine Clips erzeugt (zu kurze Szenen).")
        with open(done_marker, "w") as f:
            f.write("done")
        return

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    video_name = os.path.splitext(os.path.basename(video_path))[0]

    for i, (start, end) in enumerate(clips):
        output_filename = f"{video_name}_clip{i}_{round(start,2)}s_{round(end,2)}s.mp4"
        output_path = os.path.join(OUTPUT_DIR, output_filename)
        print(f"Erstelle Clip: {output_filename}")
        success = create_clip(
            video_path, start, end, output_path,
            info['codec'], info['fps'], info['width'], info['height']
        )
        if not success:
            print(f"Fehler beim Erstellen von Clip {output_filename}")

    # Fertig-Marker schreiben
    with open(done_marker, "w") as f:
        f.write("done")

def main():
    while True:
        video_files = []
        for root, _, files in os.walk(INPUT_DIR):
            for f in files:
                if f.lower().endswith(('.mp4', '.webm')):
                    video_files.append(os.path.join(root, f))

        if not video_files:
            print("Keine Videos gefunden, warte 5 Sekunden...")
            time.sleep(5)
            continue

        for video_path in video_files:
            process_video(video_path)

        print(f"Warte {CLIP_LENGTH} Sekunden bis zum nächsten Durchlauf...")
        time.sleep(CLIP_LENGTH)

if __name__ == "__main__":
    main()
