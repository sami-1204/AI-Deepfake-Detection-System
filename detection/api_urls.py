from django.urls import path
from . import api_views

urlpatterns = [
    path("analyze/image/", api_views.analyze_image_api, name="api_analyze_image"),
    path("analyze/video/", api_views.analyze_video_api, name="api_analyze_video"),
    path("history/", api_views.HistoryListAPIView.as_view(), name="api_history_list"),
    path("history/<int:record_id>/", api_views.HistoryDetailAPIView.as_view(), name="api_history_detail"),
]
