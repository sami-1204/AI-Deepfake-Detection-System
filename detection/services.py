"""
Business logic that connects uploaded media -> OpenCV preprocessing ->
ai_model prediction -> risk classification.

Kept out of views.py so the CV/AI pipeline can be tested, reused (e.g.
from the DRF API) and swapped independently of the request/response cycle.
"""

import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from django.conf import settings
from django.core.files.storage import default_storage
from django.core.files.uploadedfile import UploadedFile

from ai_model import preprocessing, predictor


class NoFaceDetectedError(Exception):
    pass


class ProcessingError(Exception):
    pass


@dataclass
class AnalysisResult:
    prediction: str
    confidence: float
    risk_level: str
    model_mode: str
    faces_detected: int
    processing_time: float
    frames_analyzed: Optional[int] = None
    saved_relative_path: str = ""


def classify_risk(confidence: float) -> str:
    thresholds = settings.RISK_THRESHOLDS
    if confidence < thresholds["LOW_MAX"]:
        return "Low"
    if confidence < thresholds["MEDIUM_MAX"]:
        return "Medium"
    return "High"


def _save_upload(uploaded_file: UploadedFile, subfolder: str) -> str:
    """Save the uploaded file under MEDIA_ROOT with a safe, unique filename."""
    ext = Path(uploaded_file.name).suffix.lower()
    safe_name = f"{uuid.uuid4().hex}{ext}"
    relative_path = f"uploads/{subfolder}/{safe_name}"
    saved_path = default_storage.save(relative_path, uploaded_file)
    return saved_path


def _delete_saved_file(saved_relative_path: str) -> None:
    """Best-effort cleanup of a file we saved but ended up not keeping."""
    try:
        if saved_relative_path and default_storage.exists(saved_relative_path):
            default_storage.delete(saved_relative_path)
    except Exception:  # noqa: BLE001 - cleanup must never mask the original error
        pass


def analyze_image(uploaded_file: UploadedFile) -> AnalysisResult:
    start = time.time()

    saved_relative_path = _save_upload(uploaded_file, "images")
    absolute_path = default_storage.path(saved_relative_path)

    try:
        image = preprocessing.read_image(absolute_path)

        faces = preprocessing.detect_faces(image)
        if not faces:
            raise NoFaceDetectedError(
                "No detectable face was found in this image. Please upload a clear image containing a visible face."
            )

        # Use the largest detected face for the primary prediction.
        face_crop = preprocessing.crop_face(image, faces[0])
        face_array = preprocessing.preprocess_face_for_model(face_crop)

        result = predictor.predict_face(face_array)
        risk_level = classify_risk(result["confidence"])

        return AnalysisResult(
            prediction=result["label"],
            confidence=result["confidence"],
            risk_level=risk_level,
            model_mode=result["mode"],
            faces_detected=len(faces),
            processing_time=round(time.time() - start, 3),
            saved_relative_path=saved_relative_path,
        )
    except ValueError as exc:
        _delete_saved_file(saved_relative_path)
        raise ProcessingError(str(exc)) from exc
    except Exception:
        # Covers NoFaceDetectedError and anything unexpected: a file is only
        # ever kept on disk if a DetectionRecord is going to be created for it.
        _delete_saved_file(saved_relative_path)
        raise


def analyze_video(uploaded_file: UploadedFile) -> AnalysisResult:
    start = time.time()

    saved_relative_path = _save_upload(uploaded_file, "videos")
    absolute_path = default_storage.path(saved_relative_path)

    try:
        frames = preprocessing.extract_video_frames(
            absolute_path,
            sample_interval=settings.VIDEO_FRAME_SAMPLE_INTERVAL,
            max_frames=settings.MAX_FRAMES_TO_ANALYZE,
        )

        frame_predictions = []
        total_faces = 0

        for frame in frames:
            faces = preprocessing.detect_faces(frame)
            if not faces:
                continue
            total_faces += len(faces)
            face_crop = preprocessing.crop_face(frame, faces[0])
            face_array = preprocessing.preprocess_face_for_model(face_crop)
            frame_predictions.append(predictor.predict_face(face_array))

        if not frame_predictions:
            raise NoFaceDetectedError(
                "No detectable face was found in the analysed frames of this video. "
                "Please upload a video containing a clear, visible face."
            )

        aggregated = predictor.aggregate_video_predictions(frame_predictions)
        risk_level = classify_risk(aggregated["confidence"])

        return AnalysisResult(
            prediction=aggregated["label"],
            confidence=aggregated["confidence"],
            risk_level=risk_level,
            model_mode=aggregated["mode"],
            faces_detected=total_faces,
            processing_time=round(time.time() - start, 3),
            frames_analyzed=aggregated["frames_analyzed"],
            saved_relative_path=saved_relative_path,
        )
    except ValueError as exc:
        _delete_saved_file(saved_relative_path)
        raise ProcessingError(str(exc)) from exc
    except Exception:
        _delete_saved_file(saved_relative_path)
        raise
