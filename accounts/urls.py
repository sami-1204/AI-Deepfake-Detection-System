
from django.urls import path
from . import views

app_name = "accounts"

urlpatterns = [
    # Register
    path("register/", views.register_view, name="register"),

    # Login
    path("login/", views.login_view, name="login"),

    # Logout
    path("logout/", views.logout_view, name="logout"),

    # Forgot Password - Enter Email
    path(
        "password-reset/",
        views.password_reset_request,
        name="password_reset",
    ),

    # Verify OTP
    path(
        "password-reset/verify/",
        views.password_reset_verify,
        name="password_reset_verify",
    ),

    # Set New Password
    path(
        "password-reset/new-password/",
        views.password_reset_new_password,
        name="password_reset_new_password",
    ),

    # Edit Profile
    path("edit-profile/", views.edit_profile, name="edit_profile"),

    # Change Password
    path(
        "change-password/",
        views.CustomPasswordChangeView.as_view(),
        name="change_password",
    ),
]
