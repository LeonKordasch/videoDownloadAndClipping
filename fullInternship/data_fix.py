import os
import shutil
from pathlib import Path

SEGMENTED_DIR = "./segmented_scenes"

def fix_clips():
    count_moved = 0
    video_dirs = [d for d in os.listdir(SEGMENTED_DIR) if os.path.isdir(os.path.join(SEGMENTED_DIR, d))]

    for vid in video_dirs:
        vid_path = os.path.join(SEGMENTED_DIR, vid)
        clips = sorted([f for f in os.listdir(vid_path) if f.endswith(".mp4")])

        for idx, clip in enumerate(clips, start=1):
            src = os.path.join(vid_path, clip)
            dst = os.path.join(SEGMENTED_DIR, f"{vid}_{idx:04d}.mp4")
            shutil.move(src, dst)
            count_moved += 1

        # Ordner nach dem Verschieben löschen
        shutil.rmtree(vid_path)

    print(f"✅ Fertig! {count_moved} Clips umbenannt und verschoben.")

if __name__ == "__main__":
    fix_clips()
