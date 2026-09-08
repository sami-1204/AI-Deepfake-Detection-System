import logging

from rest_framework import status
from rest_framework.decorators import api_view, permission_classes, parser_classes
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.generics import ListAPIView, RetrieveDestroyAPIView

from .forms import ImageUploadForm, VideoUploadForm
from .models import DetectionRecord
from .serializers import DetectionRecordSerializer
from . import services

logger = logging.getLogger(__name__)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
@parser_classes([MultiPartParser])
def analyze_image_api(request):
    form = ImageUploadForm(request.POST, request.FILES)
    if not form.is_valid():
        return Response(form.errors, status=status.HTTP_400_BAD_REQUEST)

    uploaded_file = form.cleaned_data["image"]
    try:
        result = services.analyze_image(uploaded_file)
    except (services.NoFaceDetectedError, services.ProcessingError) as exc:
        return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
    except Exception:
        logger.exception("Unexpected error in analyze_image_api")
        return Response({"detail": "Processing failed."}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    record = DetectionRecord.objects.create(
        user=request.user,
        original_filename=uploaded_file.name,
        media_type=DetectionRecord.IMAGE,
        media_file=result.saved_relative_path,
        prediction=result.prediction,
        confidence=result.confidence,
        risk_level=result.risk_level,
        model_mode=result.model_mode,
        faces_detected=result.faces_detected,
        processing_time=result.processing_time,
    )
    return Response(DetectionRecordSerializer(record).data, status=status.HTTP_201_CREATED)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
@parser_classes([MultiPartParser])
def analyze_video_api(request):
    form = VideoUploadForm(request.POST, request.FILES)
    if not form.is_valid():
        return Response(form.errors, status=status.HTTP_400_BAD_REQUEST)

    uploaded_file = form.cleaned_data["video"]
    try:
        result = services.analyze_video(uploaded_file)
    except (services.NoFaceDetectedError, services.ProcessingError) as exc:
        return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
    except Exception:
        logger.exception("Unexpected error in analyze_video_api")
        return Response({"detail": "Processing failed."}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    record = DetectionRecord.objects.create(
        user=request.user,
        original_filename=uploaded_file.name,
        media_type=DetectionRecord.VIDEO,
        media_file=result.saved_relative_path,
        prediction=result.prediction,
        confidence=result.confidence,
        risk_level=result.risk_level,
        model_mode=result.model_mode,
        frames_analyzed=result.frames_analyzed,
        faces_detected=result.faces_detected,
        processing_time=result.processing_time,
    )
    return Response(DetectionRecordSerializer(record).data, status=status.HTTP_201_CREATED)


class HistoryListAPIView(ListAPIView):
    serializer_class = DetectionRecordSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        # Users may only ever see their own records.
        return DetectionRecord.objects.filter(user=self.request.user)


class HistoryDetailAPIView(RetrieveDestroyAPIView):
    serializer_class = DetectionRecordSerializer
    permission_classes = [IsAuthenticated]
    lookup_url_kwarg = "record_id"

    def get_queryset(self):
        return DetectionRecord.objects.filter(user=self.request.user)
