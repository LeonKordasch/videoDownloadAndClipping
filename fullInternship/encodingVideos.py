import subprocess
from pathlib import Path

# Video-IDs und Labels
video_ids = {
    "high_tc_low_sc": "28828078",
    "high_tc_high_sc": "30947239",
    "low_tc_low_sc": "32873548",
    "low_tc_high_sc": "29464180"
}

# NVENC-Encoder-Map
codecs = {
    "avc": "h264_nvenc",
    "hevc": "hevc_nvenc",
    "av1": "av1_nvenc"
}

# Pfade
dataset_path = Path("/home/shared2/athena2/Dataset/Pexels")
output_base = Path("./encoded_videos_nvenc")
output_base.mkdir(parents=True, exist_ok=True)

# Encoding mit Hardware-Beschleunigung
for label, vid_id in video_ids.items():
    input_file = dataset_path / f"{vid_id}.mp4"

    if not input_file.exists():
        print(f"⚠️ Datei {input_file} nicht gefunden: {input_file}")
        continue

    for codec_name, encoder in codecs.items():
        output_dir = output_base / codec_name
        output_dir.mkdir(parents=True, exist_ok=True)
        output_file = output_dir / f"{vid_id}_{codec_name}.mp4"

        ffmpeg_cmd = [
            "ffmpeg",
            "-y",  # overwrite without asking
            "-hwaccel", "cuda",
            "-i", str(input_file),
            "-c:v", encoder
        ]

        # Preset + CRF-like Einstellungen für NVENC
        if codec_name == "avc":
            ffmpeg_cmd += ["-preset", "p5", "-rc", "vbr", "-cq", "23"]
        elif codec_name == "hevc":
            ffmpeg_cmd += ["-preset", "p5", "-rc", "vbr", "-cq", "28"]
        elif codec_name == "av1":
            ffmpeg_cmd += ["-preset", "p5", "-rc", "vbr", "-cq", "30"]
        
        ffmpeg_cmd.append(str(output_file))

        print(f"🔧 Encodiere {input_file.name} mit {encoder.upper()}")
        try:
            subprocess.run(ffmpeg_cmd, check=True)
        except subprocess.CalledProcessError as e:
            print(f"❌ Fehler beim Encodieren von {input_file.name} mit {codec_name.upper()}: {e}")
