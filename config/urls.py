from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from detection import views as detection_views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", detection_views.home, name="home"),
    path("about/", detection_views.about, name="about"),
    path("accounts/", include("accounts.urls")),
    path("app/", include("detection.urls")),
    path("api/", include("detection.api_urls")),
    path("profile/", detection_views.profile_view, name="profile"),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
