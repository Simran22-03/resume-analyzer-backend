from django.urls import path
from .views import (
    HRProfileView,
    HRNotificationPreferenceView,
    HRChangePasswordView,
    HRSecurityView,
)

urlpatterns = [
    path("profile/", HRProfileView.as_view()),
    path("notifications/", HRNotificationPreferenceView.as_view()),
    path("change-password/", HRChangePasswordView.as_view()),
    path("security/", HRSecurityView.as_view()),
]