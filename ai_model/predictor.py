
import hashlib
import numpy as np
from . import model_loader

MANIPULATED_LABEL = "Potentially Manipulated"
AUTHENTIC_LABEL = "Likely Authentic"


def _label_for_confidence(confidence):
    return (
        MANIPULATED_LABEL
        if confidence >= 0.5
        else AUTHENTIC_LABEL
    )


def _mock_confidence(face_array):
    digest = hashlib.sha256(face_array.tobytes()).hexdigest()
    value = int(digest[:8], 16) / 0xFFFFFFFF
    return float(value)


def predict_face(face_array):
    if model_loader.is_demo_mode():
        confidence = _mock_confidence(face_array)

        return {
            "label": _label_for_confidence(confidence),
            "confidence": round(confidence, 4),
            "mode": "demo"
        }

    model = model_loader.get_model()

    raw_output = model.predict(face_array, verbose=0)

    # Model output represents REAL probability.
    real_probability = float(np.ravel(raw_output)[0])

    # Convert REAL probability into FAKE probability.
    fake_confidence = 1.0 - real_probability

    return {
        "label": _label_for_confidence(fake_confidence),
        "confidence": round(fake_confidence, 4),
        "mode": "real"
    }


def aggregate_video_predictions(frame_predictions):
    if not frame_predictions:
        raise ValueError("No frame predictions available.")

    mean_confidence = sum(
        p["confidence"] for p in frame_predictions
    ) / len(frame_predictions)

    mode = frame_predictions[0]["mode"]

    return {
        "label": _label_for_confidence(mean_confidence),
        "confidence": round(mean_confidence, 4),
        "mode": mode,
        "frames_analyzed": len(frame_predictions)
    }
