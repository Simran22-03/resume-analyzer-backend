
from django.contrib import admin

from .models import HRNotificationPreference


@admin.register(HRNotificationPreference)
class HRNotificationPreferenceAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "email_notifications",
        "application_alerts",
        "screening_alerts",
        "interview_alerts",
        "recruitment_alerts",
    )
    search_fields = ("user__email",)
