import os
import subprocess
import re
import time
from scenedetect import VideoManager, SceneManager
from scenedetect.detectors import ContentDetector
import argparse

REFERENCE_CUTS = [  # gekürzt für Beispiel
    0.0, 6.8401, 12.2789, 19.1357, 27.2772, 33.9505, 37.7877,
    42.4090, 45.5454, 56.3396, 61.8617, 67.1670, 71.9385
]

def detect_scenes_ffmpeg_scaled(video_path, threshold=0.20, scale_factor=4):
    scale_filter = f"scale=iw/{scale_factor}:ih/{scale_factor}"
    command = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel", "error",
        "-hwaccel", "cuda",
        "-threads", "auto",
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
    return sorted(timestamps)

def detect_scenes_pyscenedetect(video_path):
    video_manager = VideoManager([video_path])
    video_manager.set_downscale_factor(4)
    scene_manager = SceneManager()
    scene_manager.add_detector(ContentDetector(threshold=30.0, min_scene_len=12))
    video_manager.start()
    scene_manager.detect_scenes(video_manager, frame_skip=True)
    scene_list = scene_manager.get_scene_list()
    timestamps = [scene[0].get_seconds() for scene in scene_list]
    video_manager.release()
    return sorted(timestamps)

def segment_scenes(cuts, clip_len=5.0, tight_margin=1.0):
    segments = []
    for i in range(len(cuts) - 1):
        start, next_cut = cuts[i], cuts[i+1]
        span = next_cut - start
        if span >= clip_len:
            segments.append({
                "start": round(start, 3),
                "end": round(start + clip_len, 3),
                "tight": span <= (clip_len + tight_margin)
            })
    return segments

def clip_segment_ffmpeg(video_path, start, end, out_path):
    command = [
        "ffmpeg",
        "-y",
        "-hide_banner",
        "-loglevel", "error",
        "-ss", str(start),
        "-to", str(end),
        "-i", video_path,
        "-c:v", "libx264",
        "-preset", "fast",
        "-an",
        out_path
    ]
    subprocess.run(command)

def save_segments(segments, video_path, base_name, out_dir, tight_dir):
    for i, seg in enumerate(segments):
        target_dir = tight_dir if seg["tight"] else out_dir
        os.makedirs(target_dir, exist_ok=True)
        out_file = os.path.join(target_dir, f"{base_name}_clip_{i:03d}.mp4")
        clip_segment_ffmpeg(video_path, seg["start"], seg["end"], out_file)

def evaluate_accuracy(detected, reference, tolerance=1.0):
    hits = 0
    ref = reference.copy()
    for d in detected:
        for r in ref:
            if abs(d - r) <= tolerance:
                hits += 1
                ref.remove(r)
                break
    return hits, len(reference)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("video_path", help="Pfad zur Videodatei")
    parser.add_argument("--mode", choices=["ffmpeg", "pyscenedetect"], default="ffmpeg", help="Schnittmethode")
    args = parser.parse_args()

    video_path = args.video_path
    video_name = os.path.splitext(os.path.basename(video_path))[0]

    print(f"🎞️ Verarbeite: {video_path}")
    t0 = time.time()

    if args.mode == "ffmpeg":
        cuts = detect_scenes_ffmpeg_scaled(video_path)
    else:
        cuts = detect_scenes_pyscenedetect(video_path)

    print(f"🔪 Cuts gefunden: {len(cuts)}")

    segments = segment_scenes(cuts)
    print(f"🎬 Clips erzeugbar (≥5s): {len(segments)}")
    tight_count = sum(1 for s in segments if s["tight"])
    print(f"⚠️ Tight Clips: {tight_count}")

    # Speicherorte
    OUT_DIR = "/home/stud/lkordasch/fastlocal/ki_project/video_clips"
    TIGHT_DIR = "/home/stud/lkordasch/fastlocal/ki_project/tight"
    save_segments(segments, video_path, video_name, OUT_DIR, TIGHT_DIR)

    # Genauigkeit prüfen
    hits, missed = evaluate_accuracy(cuts, REFERENCE_CUTS)
    print(f"✅ Treffer im Vergleich zur Referenz: {hits}/{len(REFERENCE_CUTS)}")
    print(f"⏱️ Dauer: {round(time.time() - t0, 2)}s")

if __name__ == "__main__":
    main()
