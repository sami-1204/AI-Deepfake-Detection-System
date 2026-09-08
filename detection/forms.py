import os

from django import forms
from django.conf import settings


class ImageUploadForm(forms.Form):
    image = forms.FileField(
        widget=forms.ClearableFileInput(attrs={"class": "form-control", "accept": ".jpg,.jpeg,.png"})
    )

    def clean_image(self):
        f = self.cleaned_data["image"]
        ext = os.path.splitext(f.name)[1].lower()

        if ext not in settings.ALLOWED_IMAGE_EXTENSIONS:
            raise forms.ValidationError("Unsupported file type. Please upload a JPG or PNG image.")

        max_bytes = settings.MAX_IMAGE_UPLOAD_SIZE_MB * 1024 * 1024
        if f.size > max_bytes:
            raise forms.ValidationError(f"File too large. Maximum size is {settings.MAX_IMAGE_UPLOAD_SIZE_MB} MB.")

        content_type = getattr(f, "content_type", None)
        if content_type and content_type not in settings.ALLOWED_IMAGE_MIME_TYPES:
            raise forms.ValidationError("The uploaded file does not appear to be a valid image.")

        return f


class VideoUploadForm(forms.Form):
    video = forms.FileField(
        widget=forms.ClearableFileInput(attrs={"class": "form-control", "accept": ".mp4,.avi,.mov"})
    )

    def clean_video(self):
        f = self.cleaned_data["video"]
        ext = os.path.splitext(f.name)[1].lower()

        if ext not in settings.ALLOWED_VIDEO_EXTENSIONS:
            raise forms.ValidationError("Unsupported file type. Please upload an MP4, AVI, or MOV video.")

        max_bytes = settings.MAX_VIDEO_UPLOAD_SIZE_MB * 1024 * 1024
        if f.size > max_bytes:
            raise forms.ValidationError(f"File too large. Maximum size is {settings.MAX_VIDEO_UPLOAD_SIZE_MB} MB.")

        content_type = getattr(f, "content_type", None)
        if content_type and content_type not in settings.ALLOWED_VIDEO_MIME_TYPES:
            raise forms.ValidationError("The uploaded file does not appear to be a valid video.")

        return f
