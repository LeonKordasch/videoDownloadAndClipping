import time
import cv2
import os
import shutil
import numpy as np

# ========================
# Settings
# ========================
INPUT_DIR = "videos"
APPROVED_DIR = "approved"
PROBLEMATIC_DIR = "problematic"
COPY_FILES = False  # True = copy files, False = move files

# Detection methods: "mediapipe", "dnn", "retinaface"
DETECTION_METHOD = "mediapipe"

# ========================
# Setup: Create target directories
# ========================
os.makedirs(APPROVED_DIR, exist_ok=True)
os.makedirs(PROBLEMATIC_DIR, exist_ok=True)

# ========================
# Mediapipe Setup
# ========================
if DETECTION_METHOD == "mediapipe":
    import mediapipe as mp
    mp_face_detection = mp.solutions.face_detection

# ========================
# OpenCV DNN Setup (ResNet SSD Caffe)
# ========================
if DETECTION_METHOD == "dnn":
    modelFile = cv2.data.haarcascades + "deploy.prototxt"
    weightFile = cv2.data.haarcascades + "res10_300x300_ssd_iter_140000_fp16.caffemodel"
    net = cv2.dnn.readNetFromCaffe(modelFile, weightFile)

# ========================
# RetinaFace
# ========================
if DETECTION_METHOD == "retinaface":
    try:
        from retinaface import RetinaFace
    except ImportError:
        RetinaFace = None

# ========================
# Helper function: Face detection
# ========================
def contains_face(video_path, frame_sample_rate=30):
    cap = cv2.VideoCapture(video_path)
    frame_count = 0
    has_face = False

    if DETECTION_METHOD == "mediapipe":
        with mp_face_detection.FaceDetection(model_selection=1, min_detection_confidence=0.8) as face_detection:
            while cap.isOpened():
                ret, frame = cap.read()
                if not ret:
                    break
                if frame_count % frame_sample_rate == 0:
                    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    results = face_detection.process(rgb)
                    if results.detections:
                        has_face = True
                        break
                frame_count += 1

    elif DETECTION_METHOD == "dnn":
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break
            if frame_count % frame_sample_rate == 0:
                h, w = frame.shape[:2]
                blob = cv2.dnn.blobFromImage(cv2.resize(frame, (300, 300)), 1.0, (300, 300), (104.0, 177.0, 123.0))
                net.setInput(blob)
                detections = net.forward()
                for i in range(detections.shape[2]):
                    confidence = detections[0, 0, i, 2]
                    if confidence > 0.5:
                        has_face = True
                        break
            if has_face:
                break
            frame_count += 1

    elif DETECTION_METHOD == "retinaface" and RetinaFace is not None:
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break
            if frame_count % frame_sample_rate == 0:
                faces = RetinaFace.detect_faces(frame)
                if isinstance(faces, dict) and len(faces) > 0:
                    has_face = True
                    break
            frame_count += 1

    cap.release()
    return has_face


# ========================
# Sort the videos
# ========================
def sort_videos():
    for filename in os.listdir(INPUT_DIR):
        if not filename.lower().endswith((".mp4", ".avi", ".mov", ".mkv")):
            continue
        video_path = os.path.join(INPUT_DIR, filename)
        print(f"Checking: {filename}")

        if contains_face(video_path):
            target = os.path.join(PROBLEMATIC_DIR, filename)
            if COPY_FILES:
                shutil.copy(video_path, target)
            else:
                shutil.move(video_path, target)
            print(f"→ Faces detected: {filename} → {PROBLEMATIC_DIR}")
        else:
            target = os.path.join(APPROVED_DIR, filename)
            if COPY_FILES:
                shutil.copy(video_path, target)
            else:
                shutil.move(video_path, target)
            print(f"→ No face detected: {filename} → {APPROVED_DIR}")


if __name__ == "__main__":
    start = time.time()
    sort_videos()
    print("Done!")
    end = time.time()
    print(f"Total duration: {end - start:.2f} seconds")