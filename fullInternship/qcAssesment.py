import os
import subprocess
import csv

# Konfiguration
video_dir = "/home/stud/lkordasch/video_workdir_nvenc/trimmed"
bitrates_kbps = [16800, 11600, 8100, 5800]
codecs = {
    "av1": {"ext": "mkv", "codec": "libsvtav1"},
    "hevc": {"ext": "mp4", "codec": "libx265"},
    "avc": {"ext": "mp4", "codec": "libx264"}
}
output_dir = os.path.join(video_dir, "encoded")
os.makedirs(output_dir, exist_ok=True)

video_files = [f for f in os.listdir(video_dir) if f.endswith(".mp4")]
results = []

for video in video_files:
    input_path = os.path.join(video_dir, video)
    base_name = os.path.splitext(video)[0]

    for codec_name, codec_info in codecs.items():
        for bitrate in bitrates_kbps:
            output_file = f"{base_name}_{codec_name}_{bitrate}kbps.{codec_info['ext']}"
            output_path = os.path.join(output_dir, output_file)

            # Befehlszeile je nach Codec
            if codec_name == "av1":
                cmd = [
                    "ffmpeg", "-y",
                    "-i", input_path,
                    "-c:v", "libsvtav1",
                    "-preset", "6",
                    "-threads", "96",
                    "-b:v", f"{bitrate}k",
                    "-an",
                    output_path
                ]
            elif codec_name == "hevc":
                cmd = [
                    "ffmpeg", "-y",
                    "-i", input_path,
                    "-c:v", "libx265",
                    "-x265-params", "frame-threads=4",
                    "-b:v", f"{bitrate}k",
                    "-an",
                    output_path
                ]
            else:  # AVC
                cmd = [
                    "ffmpeg", "-y",
                    "-i", input_path,
                    "-c:v", "libx264",
                    "-b:v", f"{bitrate}k",
                    "-an",
                    output_path
                ]

            print(f"🎬 Encoding: {output_file}")
            result = subprocess.run(cmd, capture_output=True, text=True)

            if result.returncode != 0:
                print(f"❌ Fehler beim Encoding von {output_file}:\n{result.stderr}")
                continue

            # Dauer und tatsächliche Bitrate berechnen
            try:
                file_size_bytes = os.path.getsize(output_path)
                file_size_mbit = file_size_bytes * 8 / 1e6

                duration_cmd = [
                    "ffprobe", "-v", "error",
                    "-show_entries", "format=duration",
                    "-of", "default=noprint_wrappers=1:nokey=1",
                    output_path
                ]
                duration = float(subprocess.check_output(duration_cmd).decode().strip())
                actual_bitrate_mbps = file_size_mbit / duration

                results.append({
                    "video": video,
                    "codec": codec_name,
                    "target_kbps": bitrate,
                    "actual_mbps": round(actual_bitrate_mbps, 2)
                })

            except Exception as e:
                print(f"⚠️ Fehler beim Analysieren von {output_file}: {e}")
                continue

# CSV schreiben
csv_path = os.path.join(output_dir, "bitrate_results.csv")
with open(csv_path, mode='w', newline='') as csvfile:
    fieldnames = ["video", "codec", "target_kbps", "actual_mbps"]
    writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
    writer.writeheader()
    for row in results:
        writer.writerow(row)

print(f"\n✅ Alle gültigen Encodings abgeschlossen.")
print(f"📄 Ergebnisse gespeichert unter: {csv_path}")
