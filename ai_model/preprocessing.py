
"""
Computer-vision preprocessing utilities (OpenCV).

Responsible for:
- Reading images
- Face detection
- Face cropping
- Resizing / preprocessing for the CNN input
"""

import cv2
import numpy as np

# Must match the trained MobileNetV2 model input size
FACE_INPUT_SIZE = (160, 160)  # width, height


def _get_face_cascade():
    cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
    cascade = cv2.CascadeClassifier(cascade_path)

    if cascade.empty():
        raise RuntimeError(
            "Failed to load OpenCV Haar cascade for face detection."
        )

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
        raise ValueError(
            "Could not read image file. It may be corrupted or unsupported."
        )

    return image


def detect_faces(image_bgr):
    """Detect faces and return bounding boxes, largest first."""

    gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
    gray = cv2.equalizeHist(gray)

    cascade = get_face_cascade()

    faces = cascade.detectMultiScale(
        gray,
        scaleFactor=1.1,
        minNeighbors=5,
        minSize=(60, 60),
    )

    faces = sorted(
        faces,
        key=lambda box: box[2] * box[3],
        reverse=True
    )

    return [tuple(map(int, box)) for box in faces]


def crop_face(image_bgr, box, margin=0.25):
    """Crop a face region with a small margin."""

    x, y, w, h = box

    mx = int(w * margin)
    my = int(h * margin)

    x0 = max(0, x - mx)
    y0 = max(0, y - my)

    x1 = min(image_bgr.shape[1], x + w + mx)
    y1 = min(image_bgr.shape[0], y + h + my)

    return image_bgr[y0:y1, x0:x1]


def preprocess_face_for_model(face_bgr):
    """
    Prepare a cropped face for the trained CNN.

    Input size: 160 x 160
    Color format: RGB
    Data type: float32
    Pixel range: 0 to 255

    The model performs its own Rescaling internally.

    Returns shape: (1, 160, 160, 3)
    """

    resized = cv2.resize(
        face_bgr,
        FACE_INPUT_SIZE,
        interpolation=cv2.INTER_AREA
    )

    rgb = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB)

    # Do NOT divide by 255.
    # Model already contains a Rescaling layer.
    processed = rgb.astype(np.float32)

    return np.expand_dims(processed, axis=0)


def extract_video_frames(video_path, sample_interval=15, max_frames=40):
    """Extract video frames at a fixed interval."""

    cap = cv2.VideoCapture(video_path)

    if not cap.isOpened():
        raise ValueError(
            "Could not open video file. It may be corrupted or unsupported."
        )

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
