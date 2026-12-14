
from django.contrib.auth import get_user_model
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

from .serializers import (
    EmployeeProfileSerializer,
    ChangePasswordSerializer,
)


User = get_user_model()


class EmployeeProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        serializer = EmployeeProfileSerializer(
            request.user,
            context={"user": request.user}
        )

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )

    def patch(self, request):
        serializer = EmployeeProfileSerializer(
            request.user,
            data=request.data,
            context={"user": request.user}
        )

        if serializer.is_valid():
            user = serializer.save()

            response_serializer = EmployeeProfileSerializer(
                user,
                context={"user": user}
            )

            return Response(
                {
                    "message": "Profile updated successfully.",
                    "profile": response_serializer.data,
                },
                status=status.HTTP_200_OK
            )

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )


class EmployeeChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(
            data=request.data,
            context={"user": request.user}
        )

        if serializer.is_valid():
            user = request.user
            user.set_password(serializer.validated_data["new_password"])
            user.save()

            return Response(
                {
                    "message": "Password updated successfully."
                },
                status=status.HTTP_200_OK
            )

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )
