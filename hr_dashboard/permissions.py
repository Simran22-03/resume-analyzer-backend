
from rest_framework.permissions import BasePermission


class IsHR(BasePermission):
    message = "Only HR users can access this dashboard."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and getattr(request.user, "role", None) == "hr"
        )
