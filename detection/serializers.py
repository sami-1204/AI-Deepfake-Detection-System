from rest_framework import serializers
from .models import DetectionRecord


class DetectionRecordSerializer(serializers.ModelSerializer):
    confidence_percent = serializers.ReadOnlyField()

    class Meta:
        model = DetectionRecord
        fields = [
            "id",
            "original_filename",
            "media_type",
            "media_file",
            "prediction",
            "confidence",
            "confidence_percent",
            "risk_level",
            "model_mode",
            "frames_analyzed",
            "faces_detected",
            "processing_time",
            "created_at",
        ]
        read_only_fields = fields
