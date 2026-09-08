from django.contrib import admin
from .models import DetectionRecord


@admin.register(DetectionRecord)
class DetectionRecordAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "user",
        "original_filename",
        "media_type",
        "prediction",
        "confidence",
        "risk_level",
        "model_mode",
        "created_at",
    )
    list_filter = ("media_type", "prediction", "risk_level", "model_mode", "created_at")
    search_fields = ("original_filename", "user__username", "user__email")
    readonly_fields = (
        "user",
        "original_filename",
        "media_type",
        "media_file",
        "prediction",
        "confidence",
        "risk_level",
        "model_mode",
        "frames_analyzed",
        "faces_detected",
        "processing_time",
        "created_at",
    )

    def has_add_permission(self, request):
        # Records are only ever created by the detection pipeline.
        return False
