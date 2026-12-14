
from django.contrib import admin
from django.urls import include, path
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path("admin/", admin.site.urls),

    # Authentication
    path("api/auth/", include("accounts.urls")),

    # Employee modules
    path("api/dashboard/", include("dashboard.urls")),
    path("api/resume-builder/", include("resume_builder.urls")),
    path("api/interview-prep/", include("interview_prep.urls")),

    # HR modules
    path("api/recruitment/", include("recruitment.urls")),
    path("api/hr-interviews/", include("hr_interviews.urls")),
    path("api/reports/", include("reports.urls")),
    path("api/hr-settings/", include("hr_settings.urls")),
    path("api/hr-dashboard/", include("hr_dashboard.urls")),

    # Employee Settings
    path("api/settings/", include("employee_settings.urls")),
]

if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT,
    )
