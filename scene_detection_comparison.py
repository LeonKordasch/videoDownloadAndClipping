import os
import cv2
import numpy as np
from scenedetect import VideoManager, SceneManager
from scenedetect.detectors import ContentDetector
import ffmpeg
import time
import subprocess
import re
VIDEO_FOLDER = "./fastlocal/ki_project/videos"
MIN_SEGMENT_LENGTH = 5.0 

# Richtwerte
GROUND_TRUTH = [
    0.0, 6.840166307036472, 12.278932687753276, 19.135782327245934, 27.277248565864955,
    33.950581548339564, 37.78774801326246, 42.40903110362613, 45.54549760538919,
    56.33961370454187, 61.86179674753961, 67.16709646860691, 71.93852955107626,
    76.79337929582654, 81.64822904057681, 85.08499552655124, 91.72496184411347,
    98.94884479764222, 107.34056102310404, 112.14536077048577, 128.07794326614388,
    133.43329298457977, 137.03689279511605, 141.72490921530445, 146.56307562759855,
    150.8173254039261, 154.32082521972526, 158.79195831798327, 162.42892479343192,
    167.4005578653755, 174.35750749960528, 179.2957739066365, 183.76690700489448,
    188.73854007683806, 202.3020893637177, 210.9774222409347, 217.95105520762064,
    223.2229882637756, 227.99442134624493, 231.34777116993843, 235.2349876322299,
    245.12820377874849, 250.900636808589, 257.40713646650175, 262.74580285248146,
    266.7998526393348, 277.2769854218199, 280.88058523235617, 290.6737013841377,
    294.81116783327195, 300.50018420083154, 305.18820062102
]

def compare_with_ground_truth(detected, ground_truth, tolerance=0.5):
    matched = sum(any(abs(d - g) < tolerance for g in ground_truth) for d in detected)
    return matched, len(detected), len(ground_truth)

def detect_scenes_opencv_hist_optimized(video_path):
    start = time.time()
    cap = cv2.VideoCapture(video_path)
    fps = cap.get(cv2.CAP_PROP_FPS)
    frame_interval = int(fps // 5)  # Nur 5 FPS analysieren
    scene_changes = []
    prev_hist = None
    frame_num = 0
    threshold = 0.5  # Feinjustierbar

    while True:
        ret = cap.grab()
        if not ret:
            break
        if frame_num % frame_interval == 0:
            ret, frame = cap.retrieve()
            if not ret:
                break

            # Run histogram comparison on HSV
            hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
            hist = cv2.calcHist([hsv], [0, 1], None, [50, 60], [0, 180, 0, 256])
            hist = cv2.normalize(hist, hist).flatten()

            if prev_hist is not None:
                diff = cv2.compareHist(prev_hist, hist, cv2.HISTCMP_BHATTACHARYYA)
                if diff > threshold:
                    scene_changes.append(frame_num / fps)

            prev_hist = hist
        frame_num += 1

    cap.release()
    return scene_changes, time.time() - start

def detect_scenes_ffmpeg_scaled(video_path, threshold=0.15, scale_factor=4):
    start = time.time()

    # 4K → 3840x2160 → 3840 / 4 = 960
    # FFmpeg skaliert mit "scale=width:height"
    scale_filter = f"scale=iw/{scale_factor}:ih/{scale_factor}"

    command = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel", "info",
        #"-hwaccel", "cuda",  # ⬅️ GPU-Decoding
        "-threads", "auto",  # ⬅️ Volle CPU-Nutzung
        "-i", video_path,
        "-vf", f"{scale_filter},select='gt(scene,{threshold})',showinfo",
        "-an",
        "-f", "null", "-"
    ]

    process = subprocess.Popen(command, stderr=subprocess.PIPE, stdout=subprocess.DEVNULL, universal_newlines=True)
    timestamps = []

    for line in process.stderr:
        if "showinfo" in line and "pts_time:" in line:
            match = re.search(r"pts_time:([\d\.]+)", line)
            if match:
                timestamps.append(float(match.group(1)))

    process.wait()
    return sorted(timestamps), time.time() - start


def detect_scenes_pyscenedetect_final(video_path):
    start = time.time()

    video_manager = VideoManager([video_path])
    video_manager.set_downscale_factor(4)  # 4K → 960x540
    scene_manager = SceneManager()
    detector = ContentDetector(threshold=30.0, min_scene_len=12)
    scene_manager.add_detector(detector)

    
    video_manager.start()

    scene_manager.detect_scenes(video_manager, frame_skip=True)
    scenes = scene_manager.get_scene_list()
    timestamps = [scene[0].get_seconds() for scene in scenes]

    video_manager.release()
    return timestamps, time.time() - start

def segment_scenes(cut_timestamps, clip_length=5.0, tight_margin=1.0):
    segments = []
    cut_timestamps = sorted(cut_timestamps)
    
    if not cut_timestamps or cut_timestamps[0] != 0.0:
        cut_timestamps.insert(0, 0.0)
    
    for i in range(len(cut_timestamps) - 1):
        start = cut_timestamps[i]
        end_cut = cut_timestamps[i + 1]
        duration = end_cut - start
        
        if duration >= MIN_SEGMENT_LENGTH:
            end = start + clip_length
            if end > end_cut:  # Clip würde den nächsten Schnitt überschreiten
                continue

            remaining = duration - clip_length
            is_tight = duration < (clip_length + tight_margin)

            segments.append({
                "start": round(start, 3),
                "end": round(end, 3),
                "duration": round(clip_length, 3),
                "remaining": round(remaining, 3),
                "total_span": round(duration, 3),
                "tight": is_tight,
                "type": "full_clip" if not is_tight else "tight_clip"
            })
    
    return segments

def run_all_detections(video_path):
    print(f"\n🎬 Testing: {os.path.basename(video_path)}")

    for method_name, method_func in [
        ("FFmpeg Scaled", detect_scenes_ffmpeg_scaled), #sufficient accuracy
        #("PySceneDetect", detect_scenes_pyscenedetect_final),
    ]:
        try:
            timestamps, duration = method_func(video_path)
            matched, total_found, total_expected = compare_with_ground_truth(timestamps, GROUND_TRUTH)

            print(f"\n▶️ {method_name}")
            print(f"⏱️ Dauer: {duration:.2f}s")
            print(f"🎯 Treffer: {matched}/{total_expected} (Gefunden: {total_found})")

            segments = segment_scenes(timestamps)

            print("\n📊 Segmentierungsergebnis:")
            print(f"{'Start':>8} {'End':>8} {'Dauer':>6} {'Rest':>6} {'Total':>6} {'Typ':>12}")
            print("-" * 50)
            for seg in segments:
                tight_mark = "!" if seg['tight'] else " "
                print(f"{seg['start']:8.2f} {seg['end']:8.2f} {seg['duration']:6.2f} "
                      f"{seg['remaining']:6.2f} {seg['total_span']:6.2f} "
                      f"{tight_mark}{'tight' if seg['tight'] else 'normal':>11}")

            print(f"\n📍 Original Schnittzeiten: {np.round(timestamps, 2).tolist()}")

            # 📤 Clips exportieren
            export_all_clips(video_path, segments, method_name.replace(" ", "_"))

        except Exception as e:
            print(f"⚠️ Fehler bei {method_name}: {e}")

def export_all_clips(video_path, segments, method_label):
    base_name = os.path.splitext(os.path.basename(video_path))[0]
    output_dir = "/home/stud/lkordasch/fastlocal/ki_project/video_clips"
    tight_dir = "/home/stud/lkordasch/fastlocal/ki_project/tight"
    os.makedirs(output_dir, exist_ok=True)
    os.makedirs(tight_dir, exist_ok=True)

    for i, seg in enumerate(segments):
        clip_name = f"{base_name}_{method_label}_clip_{i:03d}.mp4"
        out_path = os.path.join(output_dir, clip_name)
        export_clip_ffmpeg(video_path, seg["start"], seg["end"], out_path)

        if seg["tight"]:
            tight_path = os.path.join(tight_dir, clip_name)
            export_clip_ffmpeg(video_path, seg["start"], seg["end"], tight_path)

def export_clip_ffmpeg(input_path, start, end, output_path):
    try:
        command = [
            "ffmpeg",
            "-y",  # überschreiben
            "-i", input_path,
            "-ss", str(start),
            "-to", str(end),
            "-c", "copy",  # schnell, kein Re-Encoding
            output_path
        ]
        subprocess.run(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception as e:
        print(f"❌ Fehler beim Export mit FFmpeg: {e}")

def main():
    for filename in os.listdir(VIDEO_FOLDER):
        if filename.endswith(".webm"):
            video_path = os.path.join(VIDEO_FOLDER, filename)
            run_all_detections(video_path)

if __name__ == "__main__":
    main()
