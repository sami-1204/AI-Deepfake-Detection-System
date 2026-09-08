from django.contrib.auth import login, logout
from django.contrib.auth.models import User
from django.contrib import messages
from django.shortcuts import render, redirect

from .forms import RegisterForm, LoginForm
from .models import Profile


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

            # Django's User.objects.create_user() hashes the password —
            # plain text passwords are never stored.
            user = User.objects.create_user(
                username=email,
                email=email,
                password=password,
                first_name=first_name,
                last_name=last_name,
            )
            Profile.objects.create(user=user)

            messages.success(request, "Account created successfully. Please log in.")
            return redirect("accounts:login")
    else:
        form = RegisterForm()

    return render(request, "accounts/register.html", {"form": form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect("detection:dashboard")

    if request.method == "POST":
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            login(request, form.get_user())
            return redirect("detection:dashboard")
        else:
            messages.error(request, "Invalid credentials. Please try again.")
    else:
        form = LoginForm()

    return render(request, "accounts/login.html", {"form": form})


def logout_view(request):
    logout(request)
    messages.info(request, "You have been logged out.")
    return redirect("home")
