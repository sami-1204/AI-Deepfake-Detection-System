
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.models import User
from django.contrib import messages
from django.shortcuts import render, redirect
from django.core.mail import send_mail
from django.contrib.auth.hashers import make_password, check_password
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.utils import timezone
from datetime import timedelta
import secrets

from django.contrib.auth.decorators import login_required
from django.urls import reverse_lazy
from django.contrib.auth.views import PasswordChangeView

from .forms import (
    RegisterForm,
    LoginForm,
    EditProfileForm,
    CustomPasswordChangeForm,
)
from .models import Profile, PasswordResetOTP


def register_view(request):
    if request.user.is_authenticated:
        return redirect("detection:dashboard")

    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            full_name = form.cleaned_data["full_name"].strip()
            email = form.cleaned_data["email"]
            password = form.cleaned_data["password"]

            first_name, _, last_name = full_name.partition(" ")

            user = User.objects.create_user(
                username=email,
                email=email,
                password=password,
                first_name=first_name,
                last_name=last_name,
            )
            Profile.objects.create(user=user)

            messages.success(
                request,
                "Account created successfully. Please log in."
            )
            return redirect("accounts:login")
    else:
        form = RegisterForm()

    return render(request, "register.html", {"form": form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect("detection:dashboard")

    if request.method == "POST":
        identifier = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")

        user_obj = User.objects.filter(
            email__iexact=identifier
        ).first()

        if user_obj:
            username = user_obj.username
        else:
            username = identifier

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:
            login(request, user)
            return redirect("detection:dashboard")

        messages.error(
            request,
            "Invalid username/email or password. Please try again."
        )

    return render(request, "login.html")


def logout_view(request):
    logout(request)
    messages.info(request, "You have been logged out.")
    return redirect("home")


# STEP 1: Send OTP to registered email
def password_reset_request(request):
    if request.method == "POST":
        email = request.POST.get("email", "").strip()

        user = User.objects.filter(
            email__iexact=email,
            is_active=True
        ).first()

        request.session.pop("password_reset_otp_id", None)
        request.session.pop("password_reset_user_id", None)
        request.session.pop("password_reset_verified", None)

        if user:
            PasswordResetOTP.objects.filter(
                user=user,
                is_used=False
            ).delete()

            otp = f"{secrets.randbelow(1000000):06d}"

            otp_record = PasswordResetOTP.objects.create(
                user=user,
                otp_hash=make_password(otp),
                expires_at=timezone.now() + timedelta(minutes=5)
            )

            try:
                sent = send_mail(
                    subject="DeepGuard AI - Password Reset OTP",
                    message=(
                        f"Your password reset OTP is: {otp}\n\n"
                        "This OTP is valid for 5 minutes.\n"
                        "Do not share this OTP with anyone."
                    ),
                    from_email=None,
                    recipient_list=[user.email],
                    fail_silently=False,
                )

                if sent != 1:
                    raise Exception("Email was not sent.")

                request.session["password_reset_otp_id"] = otp_record.id
                request.session["password_reset_user_id"] = user.id

                messages.success(
                    request,
                    "OTP sent successfully! Please check your email."
                )

            except Exception as error:
                print("OTP EMAIL ERROR:", repr(error))
                otp_record.delete()

                messages.error(
                    request,
                    "Unable to send OTP. Please check your Gmail SMTP settings."
                )

                return redirect("accounts:password_reset")

        return redirect("accounts:password_reset")

    return render(request, "password_reset.html")


# STEP 2: Verify OTP
def password_reset_verify(request):
    otp_id = request.session.get("password_reset_otp_id")
    user_id = request.session.get("password_reset_user_id")

    if not otp_id or not user_id:
        messages.error(
            request,
            "No valid OTP request found. Please try again."
        )
        return redirect("accounts:password_reset")

    otp_record = PasswordResetOTP.objects.filter(
        id=otp_id,
        user_id=user_id,
        is_used=False
    ).first()

    if not otp_record:
        messages.error(
            request,
            "OTP request is invalid. Please try again."
        )
        return redirect("accounts:password_reset")

    if request.method == "POST":
        entered_otp = request.POST.get("otp", "").strip()

        if timezone.now() > otp_record.expires_at:
            messages.error(
                request,
                "OTP has expired. Please request a new one."
            )
            return redirect("accounts:password_reset")

        if otp_record.attempts >= 5:
            messages.error(
                request,
                "Too many incorrect attempts. Request a new OTP."
            )
            return redirect("accounts:password_reset")

        if check_password(entered_otp, otp_record.otp_hash):
            request.session["password_reset_verified"] = True
            return redirect("accounts:password_reset_new_password")

        otp_record.attempts += 1
        otp_record.save(update_fields=["attempts"])

        messages.error(
            request,
            "Incorrect OTP. Please try again."
        )

    return render(request, "password_reset.html")


# STEP 3: Set new password
def password_reset_new_password(request):
    if not request.session.get("password_reset_verified"):
        return redirect("accounts:password_reset")

    otp_id = request.session.get("password_reset_otp_id")
    user_id = request.session.get("password_reset_user_id")

    otp_record = PasswordResetOTP.objects.filter(
        id=otp_id,
        user_id=user_id,
        is_used=False
    ).first()

    if not otp_record or timezone.now() > otp_record.expires_at:
        messages.error(
            request,
            "OTP expired. Please request a new one."
        )
        return redirect("accounts:password_reset")

    user = otp_record.user

    if request.method == "POST":
        password = request.POST.get("password", "")
        confirm_password = request.POST.get("confirm_password", "")

        if password != confirm_password:
            messages.error(request, "Passwords do not match.")
        else:
            try:
                validate_password(password, user=user)

                user.set_password(password)
                user.save()

                otp_record.is_used = True
                otp_record.save(update_fields=["is_used"])

                request.session.pop("password_reset_otp_id", None)
                request.session.pop("password_reset_user_id", None)
                request.session.pop("password_reset_verified", None)

                messages.success(
                    request,
                    "Password changed successfully. Please log in."
                )
                return redirect("accounts:login")

            except ValidationError as error:
                for message in error.messages:
                    messages.error(request, message)

    return render(request, "password_reset_new_password.html")


# EDIT PROFILE
@login_required
def edit_profile(request):
    if request.method == "POST":
        form = EditProfileForm(
            request.POST,
            instance=request.user
        )

        if form.is_valid():
            form.save()
            messages.success(
                request,
                "Profile updated successfully!"
            )
            return redirect("accounts:edit_profile")

    else:
        form = EditProfileForm(instance=request.user)

    return render(request, "edit_profile.html", {
        "form": form
    })


# CHANGE PASSWORD
class CustomPasswordChangeView(PasswordChangeView):
    form_class = CustomPasswordChangeForm
    template_name = "change_password.html"
    success_url = reverse_lazy("accounts:edit_profile")

    def form_valid(self, form):
        messages.success(
            self.request,
            "Your password has been changed successfully!"
        )
        return super().form_valid(form)
