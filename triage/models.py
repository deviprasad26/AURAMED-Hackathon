from django.db import models
from django.contrib.auth.models import User


class UserProfile(models.Model):
    """Extra clinical metadata for each user. Managed in Django admin."""
    ROLE_CHOICES = [
        ("paramedic", "Paramedic"),
        ("nurse", "Nurse"),
        ("physician", "Physician"),
        ("admin", "Administrator"),
    ]
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default="paramedic")
    unit = models.CharField(max_length=100, blank=True, help_text="e.g. Field Unit 4, ER Bay 2")
    phone = models.CharField(max_length=20, blank=True)
    is_active_clinician = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.user.get_full_name() or self.user.username} ({self.role})"


class SignUpRequest(models.Model):
    """
    Self-registration requests submitted from the login page.
    Admin reviews and approves these before creating a Django User account.
    """
    ROLE_CHOICES = [
        ("paramedic", "Paramedic"),
        ("nurse", "Nurse"),
        ("physician", "Physician"),
        ("other", "Other"),
    ]
    STATUS_CHOICES = [
        ("pending", "Pending Review"),
        ("approved", "Approved"),
        ("rejected", "Rejected"),
    ]
    full_name    = models.CharField(max_length=150)
    email        = models.EmailField(unique=True)
    role         = models.CharField(max_length=20, choices=ROLE_CHOICES, default="paramedic")
    unit         = models.CharField(max_length=100, blank=True)
    phone        = models.CharField(max_length=20, blank=True)
    message      = models.TextField(blank=True, help_text="Why do you need access?")
    status       = models.CharField(max_length=10, choices=STATUS_CHOICES, default="pending")
    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-submitted_at"]
        verbose_name = "Sign-up Request"
        verbose_name_plural = "Sign-up Requests"

    def __str__(self):
        return f"{self.full_name} ({self.email}) — {self.get_status_display()}"
