"""
Loads the CNN deepfake-detection model.

The application supports two modes, controlled by settings.AI_MODEL_MODE:

- "demo": No trained model is required. predictor.py falls back to a
  clearly-labelled mock prediction so the full website can be built,
  demoed and tested end-to-end before a real model exists.
- "real": Loads the trained Keras/TensorFlow model from settings.MODEL_PATH.

Swapping modes/models requires no changes outside this module and
predictor.py, per the "modular AI service" requirement.
"""

from django.conf import settings

_MODEL = None
_MODEL_LOAD_ERROR = None


def is_demo_mode():
    return getattr(settings, "AI_MODEL_MODE", "demo") == "demo"


def get_model():
    """
    Lazily load and cache the trained model. Returns None in demo mode
    or if loading fails (callers must handle both cases explicitly —
    a missing model must never silently produce a "real" result).
    """
    global _MODEL, _MODEL_LOAD_ERROR

    if is_demo_mode():
        return None

    if _MODEL is not None:
        return _MODEL

    if _MODEL_LOAD_ERROR is not None:
        raise _MODEL_LOAD_ERROR

    try:
        # Imported lazily so the demo mode never requires TensorFlow
        # to be installed for a first run of the project.
        import tensorflow as tf

        _MODEL = tf.keras.models.load_model(settings.MODEL_PATH)
        return _MODEL
    except Exception as exc:  # noqa: BLE001 - surfaced to caller deliberately
        _MODEL_LOAD_ERROR = exc
        raise
