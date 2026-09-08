from django.db import models
from django.contrib.auth.models import User


class Profile(models.Model):
    """
    Extends Django's built-in User with the extra fields required by the
    registration form (Full Name is split into first/last on the User
    model itself; this table is kept for future profile-related fields
    without touching django.contrib.auth.User directly).
    """
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Profile<{self.user.username}>"
