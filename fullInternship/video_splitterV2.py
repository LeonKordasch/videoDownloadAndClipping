import os
import subprocess
import json
import cv2
import numpy as np
from datetime import datetime

INPUT_DIR = './fastlocal/ki_project/videos'
OUTPUT_DIR = './fastlocal/ki_project/video_clips'
CLIP_LENGTH = 5  # in seconds
SCENE_THRESHOLD = 30.0  # sensitivity of scene detection
MIN_SCENE_GAP = 5.0  # seconds
ANALYSIS_RES = (640, 360)
ANALYSIS_FPS = 10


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
    return {
        'codec': stream['codec_name'],
        'width': stream['width'],
        'height': stream['height'],
        'fps': eval(stream['r_frame_rate']),
        'duration': float(stream.get('duration', 0))
    }


def supports_hwaccel(codec):
    unsupported = ['av1']
    return codec not in unsupported


def detect_scene_changes(video_path):
    tmp_file = 'temp_analysis.mp4'
    
    # Create low-res proxy if codec unsupported or for speed
    subprocess.run([
        'ffmpeg', '-y', '-i', video_path,
        '-vf', f'scale={ANALYSIS_RES[0]}:{ANALYSIS_RES[1]}',
        '-r', str(ANALYSIS_FPS),
        '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '35',
        tmp_file
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    cap = cv2.VideoCapture(tmp_file)
    fps = cap.get(cv2.CAP_PROP_FPS)
    min_frames_between_cuts = int(MIN_SCENE_GAP * fps)

    prev_frame = None
    cut_frames = []
    frame_count = 0

    while True:
        ret, frame = cap.read()
        if not ret:
            break
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        gray = cv2.GaussianBlur(gray, (5, 5), 0)

        if prev_frame is not None:
            diff = cv2.absdiff(gray, prev_frame)
            diff_mean = np.mean(diff)
            if diff_mean > SCENE_THRESHOLD:
                if not cut_frames or (frame_count - cut_frames[-1]) > min_frames_between_cuts:
                    cut_frames.append(frame_count)

        prev_frame = gray
        frame_count += 1

    cap.release()
    os.remove(tmp_file)

    return [round(f / fps, 2) for f in cut_frames]


def generate_clips(video_path, cut_times, info):
    cut_times = [0.0] + cut_times + [info['duration']]
    video_name = os.path.splitext(os.path.basename(video_path))[0]
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    for i in range(len(cut_times) - 1):
        start = cut_times[i]
        end = cut_times[i + 1]
        if end - start < CLIP_LENGTH:
            continue

        clip_start = start
        while clip_start + CLIP_LENGTH <= end:
            clip_end = clip_start + CLIP_LENGTH
            filename = f"{video_name}_clip{i}_{clip_start:.0f}s_{clip_end:.0f}s.mp4"
            output_path = os.path.join(OUTPUT_DIR, filename)
            create_clip(
                video_path,
                clip_start,
                clip_end,
                output_path,
                info['codec'],
                info['fps'],
                info['width'],
                info['height']
            )
            clip_start += CLIP_LENGTH


def create_clip(video_path, start, end, output_path, codec, fps, width, height):

    use_hw = supports_hwaccel(codec)
    hwaccel_args = ['-hwaccel', 'cuda'] if use_hw else []
    encode_args = ['-c:v', 'h264_nvenc'] if use_hw else ['-c:v', 'libx264']

    cmd = [
        'ffmpeg', '-y', *hwaccel_args,
        '-ss', str(start), '-i', video_path,
        '-t', str(end - start),
        '-r', str(fps),
        '-vf', f'scale={width}:{height},format=yuv420p',
        *encode_args, '-preset', 'fast', '-crf', '18',
        '-movflags', '+faststart', output_path
    ]

    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def already_processed(video_path):
    name = os.path.splitext(os.path.basename(video_path))[0]
    for file in os.listdir(OUTPUT_DIR):
        if file.startswith(name + '_clip'):
            return True
    return False


def main():
    for file in os.listdir(INPUT_DIR):
        if not file.lower().endswith(('.mp4', '.webm')):
            continue
        path = os.path.join(INPUT_DIR, file)
        if already_processed(path):
            print(f"Überspringe bereits verarbeitetes Video: {file}")
            continue

        print(f"Verarbeite: {file}")
        info = get_video_info(path)
        if not info:
            print(f"Fehler beim Lesen der Infos von {file}")
            continue

        cuts = detect_scene_changes(path)
        generate_clips(path, cuts, info)
        print(f"Fertig: {file}")


if __name__ == '__main__':
    main()
