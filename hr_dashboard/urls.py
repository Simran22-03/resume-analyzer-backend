
from django.urls import path

from .views import HRDashboardOverviewView


urlpatterns = [
    path(
        "overview/",
        HRDashboardOverviewView.as_view(),
        name="hr-dashboard-overview",
    ),
]
