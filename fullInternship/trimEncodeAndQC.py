import subprocess
from pathlib import Path
import json
import re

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
working_dir = Path("./video_workdir_nvenc")
trimmed_dir = working_dir / "trimmed"
encoded_dir = working_dir / "encoded"
metrics_dir = working_dir / "metrics"

for d in [working_dir, trimmed_dir, encoded_dir, metrics_dir]:
    d.mkdir(parents=True, exist_ok=True)

# Funktion: FFMPEG-Aufruf
def run_ffmpeg(cmd):
    try:
        subprocess.run(cmd, check=True)
    except subprocess.CalledProcessError as e:
        print(f"❌ Fehler bei FFMPEG-Befehl: {e}")
        return False
    return True

# Funktion: PSNR aus Log extrahieren
def extract_psnr(psnr_log):
    try:
        with open(psnr_log) as f:
            lines = f.readlines()
        last_line = lines[-1]
        m = re.search(r'average:(\d+\.\d+)', last_line)
        return float(m.group(1)) if m else None
    except Exception as e:
        print(f"❌ PSNR konnte nicht gelesen werden: {e}")
        return None

# Funktion: VMAF aus JSON extrahieren
def extract_vmaf_mean(json_file):
    try:
        with open(json_file) as f:
            data = json.load(f)
        return data["pooled_metrics"]["vmaf"]["mean"]
    except Exception as e:
        print(f"❌ VMAF konnte nicht gelesen werden: {e}")
        return None

# Hauptverarbeitung
for label, vid_id in video_ids.items():
    input_file = dataset_path / f"{vid_id}.mp4"
    if not input_file.exists():
        print(f"⚠️ Datei {input_file} nicht gefunden.")
        continue

    # Trim auf 5 Sekunden
    trimmed_file = trimmed_dir / f"{vid_id}_trimmed.mp4"
    trim_cmd = [
        "ffmpeg", "-y",
        "-i", str(input_file),
        "-t", "5",
        "-c", "copy",
        str(trimmed_file)
    ]
    print(f"✂️ Trimme {input_file.name} → {trimmed_file.name}")
    if not run_ffmpeg(trim_cmd):
        continue

    for codec_name, encoder in codecs.items():
        output_codec_dir = encoded_dir / codec_name
        output_codec_dir.mkdir(parents=True, exist_ok=True)
        encoded_file = output_codec_dir / f"{vid_id}_{codec_name}.mp4"

        # Encoding
        enc_cmd = [
            "ffmpeg", "-y",
            "-hwaccel", "cuda",
            "-i", str(trimmed_file),
            "-c:v", encoder,
            "-qp", {"avc": "23", "hevc": "28", "av1": "30"}[codec_name],
            str(encoded_file)
        ]
        print(f"🎞️ Enkodieren mit {codec_name.upper()} → {encoded_file.name}")
        if not run_ffmpeg(enc_cmd):
            continue

        # Bitrate berechnen
        bitrate = encoded_file.stat().st_size * 8 / 5 / 1_000_000  # in Mbit/s
        print(f"📊 Bitrate: {bitrate:.2f} Mbps")

        # PSNR separat berechnen
        psnr_log = metrics_dir / f"{vid_id}_{codec_name}_psnr.log"
        psnr_cmd = [
            "ffmpeg", "-y",
            "-i", str(trimmed_file),
            "-i", str(encoded_file),
            "-lavfi", f"psnr=stats_file={psnr_log}",
            "-f", "null", "-"
        ]
        print(f"📉 Berechne PSNR für {encoded_file.name}")
        if not run_ffmpeg(psnr_cmd):
            continue
        psnr_value = extract_psnr(psnr_log)

        # VMAF mit 4K-Modell berechnen
        vmaf_json = metrics_dir / f"{vid_id}_{codec_name}_vmaf.json"
        vmaf_cmd = [
            "ffmpeg", "-y",
            "-i", str(trimmed_file),
            "-i", str(encoded_file),
            "-lavfi",
            f"[0:v][1:v]libvmaf=model_path=vmaf_4k_v0.6.1.json:log_path={vmaf_json}:log_fmt=json",
            "-f", "null", "-"
        ]
        print(f"📈 Berechne VMAF für {encoded_file.name}")
        if not run_ffmpeg(vmaf_cmd):
            continue
        vmaf_mean = extract_vmaf_mean(vmaf_json)

        # Ergebnisse speichern
        results_file = metrics_dir / f"{vid_id}_{codec_name}_results.txt"
        with open(results_file, "w") as f:
            f.write(f"Video: {vid_id} ({label})\n")
            f.write(f"Codec: {codec_name.upper()}\n")
            f.write(f"Bitrate: {bitrate:.2f} Mbps\n")
            f.write(f"PSNR: {psnr_value:.2f} dB\n" if psnr_value else "PSNR: Error\n")
            f.write(f"VMAF (mean): {vmaf_mean:.2f}\n" if vmaf_mean else "VMAF (mean): Error\n")

        print(f"💾 Ergebnisse gespeichert: {results_file}")

print("\n✅ Alles abgeschlossen.")


