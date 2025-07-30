import os
import subprocess
import time
import numpy as np
import ffmpeg
import cv2
import re
from concurrent.futures import ProcessPoolExecutor
from tqdm import tqdm
from scenedetect import VideoManager, SceneManager
from scenedetect.detectors import ContentDetector
print('ffmpeg:')
print(ffmpeg.__file__)

def print_debug(message):
    """Hilfsfunktion für Debug-Ausgaben mit Zeitstempel."""
    print(f"[DEBUG] {time.strftime('%H:%M:%S')} - {message}")

def detect_cuts(video_path, threshold=45.0, min_clip_length=5):
    """
    Schnelle Schnittdetektion mit PySceneDetect.
    - threshold: Sensitivität (höher = weniger Schnitte)
    - min_clip_length: minimale Länge zwischen Cuts (Sekunden)
    """
    print_debug(f"[PySceneDetect] Starte Schnittdetektion für {video_path}...")

    video_manager = VideoManager([video_path])
    scene_manager = SceneManager()
    scene_manager.add_detector(ContentDetector(threshold=threshold))

    #video_manager.set_downscale_factor(4)   # Lower resolution = faster
    #video_manager.set_duration()            # Ensure proper timing
    #video_manager.set_frame_skip(5)         # Only every 5th frame not supported

    video_manager.start()
    scene_manager.detect_scenes(frame_source=video_manager)

    scene_list = scene_manager.get_scene_list()
    cut_times = [scene[0].get_seconds() for scene in scene_list]

    # Nur relevante Cuts behalten
    final_cuts = [0.0]
    for t in cut_times:
        if t - final_cuts[-1] >= min_clip_length:
            final_cuts.append(t)

    duration = get_video_duration(video_path)
    final_cuts.append(duration)
    
    print_debug(f"{len(final_cuts)-1} Cuts erkannt")
    return final_cuts

    return final_cuts

def get_video_duration(video_path):
    """Extrahiere die Dauer des Videos in Sekunden."""
    print_debug(f"Lese Videolänge aus: {video_path}")
    try:
        probe = ffmpeg.probe(video_path)
        duration = float(probe['format']['duration'])
        print_debug(f"Video-Dauer: {duration:.2f}s")
        return duration
    except ffmpeg.Error as e:
        print_debug(f"Fehler beim Lesen der Dauer: {e.stderr.decode()}")
        raise


def export_clip(args):
    input_path, start, duration, output_path = args
    try:
        (
        ffmpeg.input(input_path, ss=start, t=duration)
        .output(output_path, codec='copy')  
        .overwrite_output()
        .run(quiet=True)
        )
    except ffmpeg.Error as e:
        print_debug(f"Fehler bei Clip {output_path}: {e.stderr.decode() if e.stderr else str(e)}")

def cut_video(input_path, output_dir, cut_times, clip_length=5):
    os.makedirs(output_dir, exist_ok=True)
    print_debug(f"Starte paralleles Schneiden...")

    tasks = []
    for i in range(len(cut_times) - 1):
        start = cut_times[i]
        next_cut = cut_times[i + 1]
        segment_duration = next_cut - start

        if segment_duration < clip_length:
            print_debug(f"Überspringe Clip {i}: nur {segment_duration:.2f}s lang (zu kurz)")
            continue

        output_path = os.path.join(output_dir, f"clip_{i}.mp4")
        tasks.append((input_path, start, clip_length, output_path))

    if not tasks:
        print_debug("Keine Clips zum Exportieren gefunden.")
        return

    with ProcessPoolExecutor(max_workers=os.cpu_count()) as executor:
        list(tqdm(executor.map(export_clip, tasks), total=len(tasks)))

def process_video(input_path, output_dir):
    """Verarbeite ein einzelnes Video."""
    cut_times = detect_cuts(input_path)
    print_debug(f"Cut Times: {cut_times}")
    print(cut_times)
    cut_video(input_path, output_dir, cut_times)

if __name__ == "__main__":
    # Pfade anpassen (Windows)
    input_dir = './fastlocal/ki_project/videos'
    output_dir = './fastlocal/ki_project/video_clips'


    
    print_debug("=== Video Cutter gestartet ===")
    print_debug(f"Input: {input_dir}, Output: {output_dir}")
    
    # Verarbeite alle Videos im Eingabeordner
    for filename in os.listdir(input_dir):
        if filename.lower().endswith((".mp4", ".webm")):
            video_path = os.path.join(input_dir, filename)
            print_debug(f"\nVerarbeite {filename}...")
            process_video(video_path, output_dir)
    
    print_debug("=== Verarbeitung abgeschlossen ===")
    
