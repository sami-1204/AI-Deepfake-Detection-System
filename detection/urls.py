from django.urls import path
from . import views

app_name = "detection"

urlpatterns = [
    path("dashboard/", views.dashboard, name="dashboard"),
    path("analyze/image/", views.analyze_image_view, name="analyze_image"),
    path("analyze/video/", views.analyze_video_view, name="analyze_video"),
    path("result/<int:record_id>/", views.result_view, name="result"),
    path("history/", views.history_view, name="history"),
    path("history/<int:record_id>/delete/", views.delete_record_view, name="delete_record"),
    path("profile/", views.profile_view, name="profile"),
    path(
    "history/",
    views.detection_history_view,
    name="detection_history"
),
]
