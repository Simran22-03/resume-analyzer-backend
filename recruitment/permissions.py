
from rest_framework.permissions import BasePermission


class IsHR(BasePermission):
    """
    Allows access only to authenticated HR users.
    """

    message = "Only HR users can access this resource."

    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.role == "hr"
        )


class IsEmployee(BasePermission):
    """
    Allows access only to authenticated employees.
    """

    message = "Only employees can access this resource."

    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.role == "employee"
        )
