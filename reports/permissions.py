from rest_framework.permissions import BasePermission


class IsHR(BasePermission):
    message = "Only authenticated HR users can access recruitment reports."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and getattr(request.user, "role", "") == "hr"
        )