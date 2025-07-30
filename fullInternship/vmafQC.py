import subprocess
import json
from pathlib import Path
import csv

# Video-IDs
video_ids = {
    "32873548": "low_tc_low_sc",
    "28828078": "high_tc_low_sc",
    "30947239": "high_tc_high_sc",
    "29464180": "low_tc_high_sc"
}

# Zielbitraten
bitrates = [16800, 11600, 8100, 5800]  # kbps

# Pfade
base_dir = Path("video_workdir_nvenc")
trimmed_dir = base_dir / "trimmed"
encoded_dir = trimmed_dir / "encoded"
metrics_dir = base_dir / "metrics"
yuv_dir = base_dir / "yuv"
metrics_dir.mkdir(exist_ok=True, parents=True)
yuv_dir.mkdir(exist_ok=True, parents=True)

# VMAF-Modell
vmaf_model = "/home/stud/lkordasch/vmaf_4k_v0.6.1.json"

# Ergebnisliste
results = []

# Hilfsfunktion
def run(cmd):
    try:
        subprocess.run(cmd, check=True)
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Fehler bei: {' '.join(cmd)}\n{e}")
        return False

# Hauptschleife
for vid_id, label in video_ids.items():
    ref_mp4 = trimmed_dir / f"{vid_id}_trimmed.mp4"
    ref_yuv = yuv_dir / f"{vid_id}_ref.yuv"

    # Referenzvideo zu YUV
    #if not ref_yuv.exists():
    #    print(f"✂️ Konvertiere Referenz {ref_mp4.name} → {ref_yuv.name}")
    #if not run(["ffmpeg", "-y", "-i", str(ref_mp4), "-pix_fmt", "yuv420p", str(ref_yuv)]):
    #    continue

    for codec in ["avc", "hevc", "av1"]:
        ext = "mkv" if codec == "av1" else "mp4"

        for bitrate in bitrates:
            filename = f"{vid_id}_trimmed_{codec}_{bitrate}kbps.{ext}"
            enc_mp4 = encoded_dir / filename
            dist_yuv = yuv_dir / f"{vid_id}_{codec}_{bitrate}_dist.yuv"
            json_out = metrics_dir / f"{vid_id}_{codec}_{bitrate}_vmaf.json"

            #if not enc_mp4.exists():
             #   print(f"⚠️ Kodiertes Video fehlt: {enc_mp4}")
              #  continue

            # Enkodiertes Video zu YUV
            #if not dist_yuv.exists():
             #   print(f"🎞️ Konvertiere {enc_mp4.name} → {dist_yuv.name}")
            #if not run(["ffmpeg", "-y", "-i", str(enc_mp4), "-pix_fmt", "yuv420p", str(dist_yuv)]):
            #    continue

            # VMAF berechnen
            #if not json_out.exists():
                #print(f"📈 Berechne VMAF für {vid_id} - {codec.upper()} @ {bitrate}kbps")
            vmaf_cmd = [
                "vmaf",
                "-r", str(ref_yuv),
                "-d", str(dist_yuv),
                "-w", "3840",
                "-h", "2160",
                "-p", "420",
                "-b", "8",
                "-m", f"path={vmaf_model}",
                "--feature", "psnr",
                "threads", "128",
                "--json",
                "-o", str(json_out)
            ]
            #if not run(vmaf_cmd):
            #    continue

            # JSON lesen und Werte extrahieren
            try:
                with open(json_out) as f:
                    data = json.load(f)
                    vmaf_score = data["pooled_metrics"]["vmaf"]["mean"]
            except Exception as e:
                print(f"❌ Fehler beim Parsen von {json_out}: {e}")
                continue

            # Bitrate berechnen
            size_bytes = enc_mp4.stat().st_size
            duration_sec = 5
            actual_mbps = (size_bytes * 8) / (duration_sec * 1_000_000)

            # Ergebnis speichern
            results.append({
                "video": vid_id,
                "codec": codec,
                "bitrate": bitrate,
                "actual_mbps": round(actual_mbps, 2),
                "vmaf_score": round(vmaf_score, 2)
            })

print(results)
# CSV schreiben
csv_file = metrics_dir / "vmaf_results.csv"
with open(csv_file, "w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=["video", "codec", "bitrate", "actual_mbps", "vmaf_score"])
    writer.writeheader()
    writer.writerows(results)

print(f"\n✅ CSV gespeichert unter: {csv_file}")
