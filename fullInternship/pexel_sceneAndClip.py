import os
import time
import smtplib
import shutil
import subprocess
from email.message import EmailMessage
from scenedetect import VideoManager, SceneManager
from scenedetect.detectors import ContentDetector
from scenedetect.video_splitter import split_video_ffmpeg

DOWNLOAD_DIR = "./pexel_video_clips"
OUTPUT_DIR = "./segmented_scenes"
TIMEOUT_MINUTES = 10

EMAIL_SENDER = ""
EMAIL_RECEIVER = ""
SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587
SMTP_USERNAME = ""
SMTP_PASSWORD = ""

if not os.path.exists(OUTPUT_DIR):
    os.makedirs(OUTPUT_DIR)

def send_email(subject, body):
    msg = EmailMessage()
    msg['Subject'] = subject
    msg['From'] = EMAIL_SENDER
    msg['To'] = EMAIL_RECEIVER
    msg.set_content(body)

    with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
        server.starttls()
        server.login(SMTP_USERNAME, SMTP_PASSWORD)
        server.send_message(msg)

    print("📧 Statusmail versendet.")

def split_video_into_scenes(input_video, output_dir):
    video_manager = VideoManager([input_video])
    scene_manager = SceneManager()
    scene_manager.add_detector(ContentDetector(threshold=30.0))

    video_manager.set_downscale_factor()
    video_manager.start()
    scene_manager.detectg_scenes(frame_source=video_manager)

    scene_list = scene_manager.get_scene_list()
    video_manager.release()

    if len(scene_list) == 0:
        # Fallback: Ganzen Clip speichern
        output_path = os.path.join(output_dir, os.path.basename(input_video))
        shutil.copy(input_video, output_path)
        return 1  # 1 Clip (ganzes Video)

    split_video_ffmpeg(input_video, scene_list, output_dir, show_progress=False)
    return len(scene_list)

def get_dir_size(path):
    total_size = 0
    for dirpath, dirnames, filenames in os.walk(path):
        for f in filenames:
            fp = os.path.join(dirpath, f)
            if os.path.isfile(fp):
                total_size += os.path.getsize(fp)
    return total_size

def human_readable_size(size_bytes):
    for unit in ['B','KB','MB','GB','TB']:
        if size_bytes < 1024:
            return f"{size_bytes:.2f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.2f} TB"

def process_videos():
    start_time = time.time()
    last_activity = time.time()
    total_videos = 0
    total_clips = 0

    try:
        while True:
            videos = [f for f in os.listdir(DOWNLOAD_DIR) if f.lower().endswith(".mp4")]

            if videos:
                for video_file in videos:
                    video_path = os.path.join(DOWNLOAD_DIR, video_file)

                    scene_output_dir = os.path.join(OUTPUT_DIR, os.path.splitext(video_file)[0])
                    os.makedirs(scene_output_dir, exist_ok=True)

                    try:
                        num_clips = split_video_into_scenes(video_path, scene_output_dir)
                        os.remove(video_path)
                        total_videos += 1
                        total_clips += num_clips
                        print(f"🎬 {video_file} → {num_clips} Clips extrahiert und gelöscht.")
                    except Exception as e:
                        print(f"❗ Fehler bei {video_file}: {str(e)}")

                    last_activity = time.time()

            else:
                if time.time() - last_activity > TIMEOUT_MINUTES * 60:
                    end_time = time.time()
                    total_time = end_time - start_time
                    dir_size = get_dir_size(OUTPUT_DIR)

                    body = (
                        f"✅ Szenenerkennung beendet (Timeout)\n\n"
                        f"⏱️ Laufzeit: {int(total_time // 60)} Minuten {int(total_time % 60)} Sekunden\n"
                        f"🎥 Verarbeitete Videos: {total_videos}\n"
                        f"✂️ Clips erstellt: {total_clips}\n"
                        f"💾 Gesamtgröße: {human_readable_size(dir_size)}"
                    )

                    send_email("Szenensplitter: Verarbeitung abgeschlossen (Timeout)", body)
                    return

                time.sleep(10)

    except KeyboardInterrupt:
        end_time = time.time()
        total_time = end_time - start_time
        dir_size = get_dir_size(OUTPUT_DIR)

        body = (
            f"🛑 Verarbeitung manuell gestoppt.\n\n"
            f"⏱️ Laufzeit: {int(total_time // 60)} Minuten {int(total_time % 60)} Sekunden\n"
            f"🎥 Verarbeitete Videos: {total_videos}\n"
            f"✂️ Clips erstellt: {total_clips}\n"
            f"💾 Gesamtgröße: {human_readable_size(dir_size)}"
        )

        send_email("Szenensplitter: Verarbeitung manuell gestoppt", body)

if __name__ == "__main__":
    print("🚀 Starte Szenensplitter mit Benachrichtigung...")
    process_videos()
