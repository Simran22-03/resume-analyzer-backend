from django.urls import path

from .views import (
    ReportsAnalyticsView,
    ReportsInsightsView,
    ReportsPDFExportView,
    ReportsExcelExportView,
)


urlpatterns = [
    path(
        "analytics/",
        ReportsAnalyticsView.as_view(),
        name="reports-analytics",
    ),

    path(
        "insights/",
        ReportsInsightsView.as_view(),
        name="reports-insights",
    ),

    path(
        "export/pdf/",
        ReportsPDFExportView.as_view(),
        name="reports-export-pdf",
    ),

    path(
        "export/excel/",
        ReportsExcelExportView.as_view(),
        name="reports-export-excel",
    ),
]