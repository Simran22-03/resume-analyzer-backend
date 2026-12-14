
from django.urls import path

from .views import (
    HRJobListCreateView,
    HRJobDetailView,
    HRJobApplicationsView,
    HRApplicationDetailView,
    HRApplicationStatusUpdateView,
    HRBulkApplicationStatusView,
    HRApplicationResumeView,
    HRExportApplicationsView,
    EmployeeJobListView,
    EmployeeJobApplicationCreateView,
    EmployeeMyApplicationsView,
    HRApplicationScreeningView,
    HRManualResumeEvaluationView,
    HRManualResumeUploadView,
    HRManualResumeUploadForEvaluationView,
    HRUploadedResumeFileView,
    HRUploadedResumeManualEvaluationView,
    HRManualResumeScreeningFileView,
)

urlpatterns = [
    path("hr/jobs/", HRJobListCreateView.as_view(), name="hr-jobs"),
    path("hr/jobs/<int:pk>/", HRJobDetailView.as_view(), name="hr-job-detail"),

    path("hr/applications/", HRJobApplicationsView.as_view(), name="hr-applications"),
    path("hr/applications/export/", HRExportApplicationsView.as_view(), name="hr-export-applications"),
    path("hr/applications/bulk-status/", HRBulkApplicationStatusView.as_view(), name="hr-bulk-application-status"),
    path("hr/applications/<int:pk>/", HRApplicationDetailView.as_view(), name="hr-application-detail"),
    path("hr/applications/<int:pk>/status/", HRApplicationStatusUpdateView.as_view(), name="hr-application-status"),
    path("hr/applications/<int:pk>/resume/", HRApplicationResumeView.as_view(), name="hr-application-resume"),
    path("hr/applications/<int:pk>/screen/", HRApplicationScreeningView.as_view(), name="hr-application-screen"),
    path("hr/applications/<int:pk>/manual-evaluation/", HRManualResumeEvaluationView.as_view(), name="hr-manual-resume-evaluation"),

    # AI Resume Analyzer: existing Groq upload view
    path("hr/manual-resume-screening/", HRManualResumeUploadView.as_view(), name="hr-manual-resume-screening"),

    # Manual HR resume evaluation: no Groq
    path("hr/manual-resumes/", HRManualResumeUploadForEvaluationView.as_view(), name="hr-manual-resume-upload"),
    path("hr/manual-resumes/<int:pk>/resume/", HRUploadedResumeFileView.as_view(), name="hr-manual-resume-file"),
    path("hr/manual-resumes/<int:pk>/manual-evaluation/", HRUploadedResumeManualEvaluationView.as_view(), name="hr-manual-resume-manual-evaluation"),

    path("employee/jobs/", EmployeeJobListView.as_view(), name="employee-jobs"),
    path("employee/applications/", EmployeeJobApplicationCreateView.as_view(), name="employee-apply"),
    path("employee/my-applications/", EmployeeMyApplicationsView.as_view(), name="employee-my-applications"),

    path(
    "hr/manual-resume-screening/<int:pk>/resume/",
    HRManualResumeScreeningFileView.as_view(),
    name="hr-ai-manual-resume-file",
),
]
