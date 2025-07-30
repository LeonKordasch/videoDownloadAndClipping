import os
import subprocess
import pandas as pd
from glob import glob
from concurrent.futures import ProcessPoolExecutor, as_completed

VCA_EXECUTABLE = "./vca"
VCA_DIR = "/home/stud/lkordasch/VCA/build/source/apps/vca"
VIDEO_DIR = "/home/shared2/athena2/Dataset/Inter4K"
SCENE_CUT_CSV = "scene_cut_results.csv"
OUTPUT_CSV = "video_averages_inter4k_parallel.csv"

def run_single_video(video_path):
    """Analysiert ein Video mit VCA und gibt (video_id, avg_E, avg_h, avg_L) zurück."""
    video_id = os.path.splitext(os.path.basename(video_path))[0]
    temp_csv = f"{VCA_DIR}/{video_id}_frame_data.csv"

    try:
        # VCA auf Video anwenden
        cmd = f'ffmpeg -i "{video_path}" -f yuv4mpegpipe - | {VCA_EXECUTABLE} --y4m --input stdin --complexity-csv "{temp_csv}"'
        subprocess.run(cmd, shell=True, cwd=VCA_DIR, check=True)

        # Frame-Daten einlesen
        df = pd.read_csv(temp_csv)
        avg_E, avg_h, avg_L = df['E'].mean(), df['h'].mean(), df['L'].mean()

        os.remove(temp_csv)

        return (video_id, avg_E, avg_h, avg_L)

    except Exception as e:
        print(f"Fehler bei {video_id}: {e}")
        return None

def process_videos_parallel():
    # Scene Cuts laden
    scene_cuts_df = pd.read_csv(SCENE_CUT_CSV, delimiter=",")
    clean_videos = scene_cuts_df[scene_cuts_df['scene_cut'] == 0]['video'].astype(str).tolist()

    # Alle Video-Pfade finden
    video_files = glob(os.path.join(VIDEO_DIR, "**/*.mp4"), recursive=True)

    # Nur saubere Videos auswählen
    selected_videos = [
    v for v in video_files
    if any(os.path.basename(v).startswith(f'{int(clean_id):04d}') for clean_id in clean_videos)
    ]
    print(selected_videos)

    # Für den Test auf 100 Videos begrenzen (oder alle nehmen)
    selected_videos = selected_videos[:10000]

    print(f"{len(selected_videos)} Videos für Parallel-Verarbeitung ausgewählt.")

    results = []

    # Parallelisierung mit ProcessPool
    max_workers = os.cpu_count() // 2  # Nutze die Hälfte der Kerne, um Überlast zu vermeiden
    with ProcessPoolExecutor(max_workers=max_workers) as executor:
        futures = {executor.submit(run_single_video, video): video for video in selected_videos}

        for future in as_completed(futures):
            res = future.result()
            if res:
                video_id, avg_E, avg_h, avg_L = res
                results.append({
                    'video': video_id,
                    'avg_E': avg_E,
                    'avg_h': avg_h,
                    'avg_L': avg_L
                })

    # Ergebnisse speichern
    df_results = pd.DataFrame(results)
    df_results.to_csv(OUTPUT_CSV, sep=";", index=False, decimal=",", float_format="%.6f")

    # Gesamtdurchschnitt ausgeben
    print("\n--- Gesamt-Durchschnitt ---")
    print(df_results[['avg_E', 'avg_h', 'avg_L']].mean())

if __name__ == "__main__":
    process_videos_parallel()
