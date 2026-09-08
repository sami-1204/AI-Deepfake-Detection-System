"""
Computer-vision preprocessing utilities (OpenCV).

Responsible for:
- Reading images
- Face detection
- Face cropping
- Resizing / normalization for the CNN input

Kept separate from Django views per project requirements (section 9).
"""

import cv2
import numpy as np

FACE_INPUT_SIZE = (224, 224)  # width, height expected by the CNN


def _get_face_cascade():
    cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
    cascade = cv2.CascadeClassifier(cascade_path)
    if cascade.empty():
        raise RuntimeError("Failed to load OpenCV Haar cascade for face detection.")
    return cascade


_FACE_CASCADE = None


def get_face_cascade():
    global _FACE_CASCADE
    if _FACE_CASCADE is None:
        _FACE_CASCADE = _get_face_cascade()
    return _FACE_CASCADE


def read_image(path):
    """Read an image from disk as a BGR numpy array."""
    image = cv2.imread(path)
    if image is None:
        raise ValueError("Could not read image file. It may be corrupted or in an unsupported format.")
    return image


def detect_faces(image_bgr):
    """
    Detect faces in a BGR image.

    Returns a list of bounding boxes (x, y, w, h), sorted largest first.
    """
    gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
    gray = cv2.equalizeHist(gray)

    cascade = get_face_cascade()
    faces = cascade.detectMultiScale(
        gray,
        scaleFactor=1.1,
        minNeighbors=5,
        minSize=(60, 60),
    )

    faces = sorted(faces, key=lambda box: box[2] * box[3], reverse=True)
    return [tuple(map(int, box)) for box in faces]


def crop_face(image_bgr, box, margin=0.25):
    """Crop a face region with a small margin around the detected box."""
    x, y, w, h = box
    mx, my = int(w * margin), int(h * margin)

    x0 = max(0, x - mx)
    y0 = max(0, y - my)
    x1 = min(image_bgr.shape[1], x + w + mx)
    y1 = min(image_bgr.shape[0], y + h + my)

    return image_bgr[y0:y1, x0:x1]


def preprocess_face_for_model(face_bgr):
    """
    Resize and normalize a cropped face for CNN input.

    Returns a float32 numpy array of shape (1, H, W, 3), values in [0, 1].
    """
    resized = cv2.resize(face_bgr, FACE_INPUT_SIZE, interpolation=cv2.INTER_AREA)
    rgb = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB)
    normalized = rgb.astype(np.float32) / 255.0
    return np.expand_dims(normalized, axis=0)


def extract_video_frames(video_path, sample_interval=15, max_frames=40):
    """
    Extract frames from a video at a fixed interval using OpenCV,
    capped at max_frames for practicality (section 7).

    Returns a list of BGR numpy frames.
    """
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise ValueError("Could not open video file. It may be corrupted or in an unsupported format.")

    frames = []
    frame_index = 0

    while cap.isOpened() and len(frames) < max_frames:
        ret, frame = cap.read()
        if not ret:
            break
        if frame_index % sample_interval == 0:
            frames.append(frame)
        frame_index += 1

    cap.release()

    if not frames:
        raise ValueError("No readable frames were found in this video.")

    return frames
