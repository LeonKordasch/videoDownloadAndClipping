import cv2
import os
import matplotlib.pyplot as plt

APPROVED_DIR = "approved"
PROBLEMATIC_DIR = "problematic"


def get_first_frame(video_path):
    cap = cv2.VideoCapture(video_path)
    ret, frame = cap.read()
    cap.release()
    if ret:
        # BGR -> RGB for matplotlib
        return cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    return None


def collect_frames(folder):
    frames = []
    for filename in os.listdir(folder):
        if not filename.lower().endswith((".mp4", ".avi", ".mov", ".mkv")):
            continue
        path = os.path.join(folder, filename)
        frame = get_first_frame(path)
        if frame is not None:
            frames.append((filename, frame))
    return frames


def show_collage():
    approved_frames = collect_frames(APPROVED_DIR)
    problematic_frames = collect_frames(PROBLEMATIC_DIR)

    rows = 2
    cols = max(len(approved_frames), len(problematic_frames))

    fig, axes = plt.subplots(rows, cols, figsize=(4*cols, 4*rows))
    fig.suptitle("Approved (top) vs Problematic (bottom)", fontsize=16)

    # Approved on top
    for i, (filename, frame) in enumerate(approved_frames):
        ax = axes[0, i] if cols > 1 else axes[0]
        ax.imshow(frame)
        ax.set_title(filename, fontsize=8)
        ax.axis("off")

    # Problematic at the bottom
    for i, (filename, frame) in enumerate(problematic_frames):
        ax = axes[1, i] if cols > 1 else axes[1]
        ax.imshow(frame)
        ax.set_title(filename, fontsize=8)
        ax.axis("off")

    # Turn off empty subplots
    for r in range(rows):
        for c in range(cols):
            ax = axes[r, c] if cols > 1 else axes[r]
            if (r == 0 and c >= len(approved_frames)) or (r == 1 and c >= len(problematic_frames)):
                ax.axis("off")

    plt.tight_layout()
    plt.show()


if __name__ == "__main__":
    show_collage()