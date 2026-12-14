
from django.conf import settings
from django.db import models


class HRNotificationPreference(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="hr_notification_preferences",
    )

    email_notifications = models.BooleanField(default=True)
    application_alerts = models.BooleanField(default=True)
    screening_alerts = models.BooleanField(default=True)
    interview_alerts = models.BooleanField(default=True)
    recruitment_alerts = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Notification preferences - {self.user.email}"
