
from django.contrib.auth import update_session_auth_hash
from rest_framework import status
from rest_framework.permissions import IsAuthenticated, BasePermission
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import HRNotificationPreference
from .serializers import (
    HRProfileSerializer,
    HRNotificationPreferenceSerializer,
    HRChangePasswordSerializer,
)


class IsHRUser(BasePermission):
    message = "Only HR users can access these settings."

    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.role == "hr"
        )


class HRSettingsBaseView(APIView):
    permission_classes = [IsAuthenticated, IsHRUser]


class HRProfileView(HRSettingsBaseView):

    def get(self, request):
        serializer = HRProfileSerializer(request.user)
        return Response(serializer.data)

    def patch(self, request):
        serializer = HRProfileSerializer(
            request.user,
            data=request.data,
            partial=True,
        )

        if serializer.is_valid():
            serializer.save()
            return Response({
                "message": "Profile updated successfully.",
                "profile": HRProfileSerializer(request.user).data,
            })

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST,
        )


class HRNotificationPreferenceView(HRSettingsBaseView):

    def get(self, request):
        preferences, _ = HRNotificationPreference.objects.get_or_create(
            user=request.user
        )

        serializer = HRNotificationPreferenceSerializer(preferences)
        return Response(serializer.data)

    def patch(self, request):
        preferences, _ = HRNotificationPreference.objects.get_or_create(
            user=request.user
        )

        serializer = HRNotificationPreferenceSerializer(
            preferences,
            data=request.data,
            partial=True,
        )

        if serializer.is_valid():
            serializer.save()
            return Response({
                "message": "Notification preferences updated successfully.",
                "preferences": serializer.data,
            })

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST,
        )


class HRChangePasswordView(HRSettingsBaseView):

    def post(self, request):
        serializer = HRChangePasswordSerializer(
            data=request.data,
            context={"request": request},
        )

        if serializer.is_valid():
            request.user.set_password(
                serializer.validated_data["new_password"]
            )
            request.user.save()

            # Preserve the current Django session if session auth is used.
            update_session_auth_hash(request, request.user)

            return Response({
                "message": "Password changed successfully."
            })

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST,
        )


class HRSecurityView(HRSettingsBaseView):

    def get(self, request):
        user = request.user

        return Response({
            "account_status": "Active" if user.is_active else "Inactive",
            "authentication": "Enabled",
            "role": user.role,
            "last_login": user.last_login,
            "account_created": user.date_joined,
            "two_factor_authentication": "Not configured",
        })
