import logging
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import render, redirect, get_object_or_404
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from .models import DetectionRecord
from .forms import ImageUploadForm, VideoUploadForm
from .models import DetectionRecord
from . import services

logger = logging.getLogger(__name__)


def home(request):
    return render(request, "home.html")


def about(request):
    return render(request, "about.html")


@login_required
def dashboard(request):
    records = DetectionRecord.objects.filter(user=request.user)

    context = {
        "total_analyses": records.count(),
        "images_analyzed": records.filter(media_type=DetectionRecord.IMAGE).count(),
        "videos_analyzed": records.filter(media_type=DetectionRecord.VIDEO).count(),
        "manipulated_count": records.filter(prediction=DetectionRecord.POTENTIALLY_MANIPULATED).count(),
        "authentic_count": records.filter(prediction=DetectionRecord.LIKELY_AUTHENTIC).count(),
        "recent_records": records[:5],
        "demo_mode": settings.AI_MODEL_MODE == "demo",
    }
    return render(request, "dashboard.html", context)


@login_required
def analyze_image_view(request):
    if request.method == "POST":
        form = ImageUploadForm(request.POST, request.FILES)
        if form.is_valid():
            uploaded_file = form.cleaned_data["image"]
            try:
                result = services.analyze_image(uploaded_file)
            except services.NoFaceDetectedError as exc:
                messages.error(request, str(exc))
                return render(request, "analyze_image.html", {"form": form})
            except services.ProcessingError as exc:
                messages.error(request, str(exc))
                return render(request, "analyze_image.html", {"form": form})
            except Exception:
                logger.exception("Unexpected error while analyzing image")
                messages.error(request, "Something went wrong while analysing this image. Please try again.")
                return render(request, "analyze_image.html", {"form": form})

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
            return redirect("detection:result", record_id=record.id)
    else:
        form = ImageUploadForm()

    return render(request, "analyze_image.html", {"form": form})


@login_required
def analyze_video_view(request):
    if request.method == "POST":
        form = VideoUploadForm(request.POST, request.FILES)
        if form.is_valid():
            uploaded_file = form.cleaned_data["video"]
            try:
                result = services.analyze_video(uploaded_file)
            except services.NoFaceDetectedError as exc:
                messages.error(request, str(exc))
                return render(request, "analyze_video.html", {"form": form})
            except services.ProcessingError as exc:
                messages.error(request, str(exc))
                return render(request, "analyze_video.html", {"form": form})
            except Exception:
                logger.exception("Unexpected error while analyzing video")
                messages.error(request, "Something went wrong while analysing this video. Please try again.")
                return render(request, "analyze_video.html", {"form": form})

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
            return redirect("detection:result", record_id=record.id)
    else:
        form = VideoUploadForm()

    return render(request, "analyze_video.html", {"form": form})


@login_required
def result_view(request, record_id):
    record = get_object_or_404(DetectionRecord, id=record_id, user=request.user)
    return render(request, "result.html", {"record": record})


@login_required
def history_view(request):
    records = DetectionRecord.objects.filter(user=request.user)
    paginator = Paginator(records, 10)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)
    return render(request, "history.html", {"page_obj": page_obj})


@login_required
def delete_record_view(request, record_id):
    record = get_object_or_404(DetectionRecord, id=record_id, user=request.user)
    if request.method == "POST":
        record.media_file.delete(save=False)
        record.delete()
        messages.success(request, "Detection record deleted.")
    return redirect("detection:history")

@login_required
def profile_view(request):
    user_records = DetectionRecord.objects.filter(user=request.user)

    total_scans = user_records.count()

    image_scans = user_records.filter(
        media_type=DetectionRecord.IMAGE
    ).count()

    video_scans = user_records.filter(
        media_type=DetectionRecord.VIDEO
    ).count()

    recent_scans = user_records.order_by("-created_at")[:5]

    context = {
        "total_scans": total_scans,
        "image_scans": image_scans,
        "video_scans": video_scans,
        "recent_scans": recent_scans,
    }

    return render(request, "profile.html", context)

@login_required
def scan_detail_view(request, record_id):
    scan = get_object_or_404(
        DetectionRecord,
        id=record_id,
        user=request.user
    )

    return render(request, "scan_detail.html", {
        "scan": scan
    })

@login_required
def detection_history_view(request):
    scans = DetectionRecord.objects.filter(
        user=request.user
    ).order_by("-created_at")

    return render(request, "history.html", {
        "scans": scans
    })