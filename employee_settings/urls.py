
from django.urls import path

from .views import (
    EmployeeProfileView,
    EmployeeChangePasswordView,
)


urlpatterns = [
    path(
        "profile/",
        EmployeeProfileView.as_view(),
        name="employee-profile"
    ),

    path(
        "change-password/",
        EmployeeChangePasswordView.as_view(),
        name="employee-change-password"
    ),
]
