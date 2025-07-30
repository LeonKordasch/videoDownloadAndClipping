import os
import subprocess
import random
from glob import glob
from pathlib import Path
import time
import smtplib
from email.message import EmailMessage

INPUT_DIR = "./pexel_video_clips"
OUTPUT_DIR = "./prepared_data"
FPS = 30
HR_RES = "1920x1080"
LR_RES = "960x540"
TIMEOUT_MINUTES = 10  # Timeout nach 10 Minuten Inaktivität

# Email configuration
EMAIL_SENDER = ""
EMAIL_RECEIVER = ""
SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587
SMTP_USERNAME = ""
SMTP_PASSWORD = ""

def send_email_notification(subject, body):
    """Send an email notification about the processing status"""
    msg = EmailMessage()
    msg['Subject'] = subject
    msg['From'] = EMAIL_SENDER
    msg['To'] = EMAIL_RECEIVER
    msg.set_content(body)

    with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
        server.starttls()
        server.login(SMTP_USERNAME, SMTP_PASSWORD)
        server.send_message(msg)
    print("📧 Email notification sent")

def process_video(vid):
    vid_name = Path(vid).stem
    split = get_split()
    
    out_dir_hr = os.path.join(OUTPUT_DIR, split, vid_name, "HR")
    out_dir_lr = os.path.join(OUTPUT_DIR, split, vid_name, "LR")
    os.makedirs(out_dir_hr, exist_ok=True)
    os.makedirs(out_dir_lr, exist_ok=True)

    cmd_hr = [
        "ffmpeg", "-hwaccel", "cuda", "-i", vid,
        "-vf", f"fps={FPS},scale_cuda={HR_RES}:force_original_aspect_ratio=decrease," +
               f"pad={HR_RES}:(ow-iw)/2:(oh-ih)/2",
        os.path.join(out_dir_hr, "%04d.png")
    ]

    cmd_lr = [
        "ffmpeg", "-hwaccel", "cuda", "-i", vid,
        "-vf", f"fps={FPS},scale_cuda={LR_RES}:force_original_aspect_ratio=decrease," +
               f"pad={LR_RES}:(ow-iw)/2:(oh-ih)/2",
        os.path.join(out_dir_lr, "%04d.png")
    ]

    subprocess.run(cmd_hr, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
    subprocess.run(cmd_lr, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
    print(f"✅ {vid_name} verarbeitet")

def get_split():
    # Hier könntest du eine Logik implementieren, wie Videos aufgeteilt werden sollen
    return "train"  # Vereinfacht - alle Videos gehen in 'train'

def main():
    processed_videos = set()
    last_activity_time = time.time()

    print("🚀 Starte kontinuierliche Videoverarbeitung...")
    print(f"Wird nach {TIMEOUT_MINUTES} Minuten Inaktivität beendet")
    print("Drücke Strg+C zum manuellen Stoppen")

    try:
        while True:
            current_videos = set(glob(os.path.join(INPUT_DIR, "*.mp4")))
            new_videos = current_videos - processed_videos

            if new_videos:
                for vid in new_videos:
                    process_video(vid)
                    processed_videos.add(vid)
                last_activity_time = time.time()
            else:
                if time.time() - last_activity_time > TIMEOUT_MINUTES * 60:
                    print(f"⏳ Keine neuen Videos seit {TIMEOUT_MINUTES} Minuten - Beende Programm")
                    send_email_notification(
                        "Video Processing Complete", 
                        f"Processing stopped after {TIMEOUT_MINUTES} minutes of inactivity."
                    )
                    break
                time.sleep(10)  # Warte 10 Sekunden bis zum nächsten Check

    except KeyboardInterrupt:
        print("\n🛑 Manueller Stopp durch Benutzer")
        send_email_notification(
            "Video Processing Manually Stopped",
            "The video processing was manually stopped by the user."
        )

    print("✅ Alle verfügbaren Videos wurden verarbeitet")

if __name__ == "__main__":
    main()