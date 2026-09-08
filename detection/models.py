from django.conf import settings
from django.db import models


class DetectionRecord(models.Model):
    IMAGE = "image"
    VIDEO = "video"
    MEDIA_TYPE_CHOICES = [(IMAGE, "Image"), (VIDEO, "Video")]

    LIKELY_AUTHENTIC = "Likely Authentic"
    POTENTIALLY_MANIPULATED = "Potentially Manipulated"
    PREDICTION_CHOICES = [
        (LIKELY_AUTHENTIC, "Likely Authentic"),
        (POTENTIALLY_MANIPULATED, "Potentially Manipulated"),
    ]

    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"
    RISK_CHOICES = [(LOW, "Low"), (MEDIUM, "Medium"), (HIGH, "High")]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="detection_records")

    original_filename = models.CharField(max_length=255)
    media_type = models.CharField(max_length=10, choices=MEDIA_TYPE_CHOICES)
    media_file = models.FileField(upload_to="uploads/%Y/%m/%d/")

    prediction = models.CharField(max_length=30, choices=PREDICTION_CHOICES)
    confidence = models.FloatField(help_text="Model confidence that the media is manipulated (0-1).")
    risk_level = models.CharField(max_length=10, choices=RISK_CHOICES)
    model_mode = models.CharField(max_length=10, default="demo", help_text="'demo' or 'real' — which AI mode produced this result.")

    frames_analyzed = models.PositiveIntegerField(null=True, blank=True)
    faces_detected = models.PositiveIntegerField(null=True, blank=True)
    processing_time = models.FloatField(help_text="Seconds taken to process this file.", default=0)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.original_filename} — {self.prediction} ({self.confidence:.0%})"

    @property
    def confidence_percent(self):
        return round(self.confidence * 100, 1)
