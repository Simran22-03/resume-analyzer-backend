
from django.contrib.auth import password_validation
from rest_framework import serializers

from .models import HRNotificationPreference


class HRProfileSerializer(serializers.Serializer):
    full_name = serializers.CharField(
        required=False,
        allow_blank=False,
    )

    email = serializers.EmailField(read_only=True)
    phone = serializers.CharField(required=False, allow_blank=True)
    location = serializers.CharField(required=False, allow_blank=True)
    company_name = serializers.CharField(required=False, allow_blank=True)

    def to_representation(self, instance):
        return {
            "full_name": (
                f"{instance.first_name} {instance.last_name}"
            ).strip(),
            "email": instance.email,
            "phone": instance.phone or "",
            "location": instance.location or "",
            "company_name": instance.company_name or "",
        }

    def update(self, instance, validated_data):
        if "full_name" in validated_data:
            parts = validated_data.pop("full_name").strip().split()

            instance.first_name = parts[0]
            instance.last_name = " ".join(parts[1:])

        for field in ("phone", "location", "company_name"):
            if field in validated_data:
                setattr(instance, field, validated_data[field])

        instance.save()
        return instance


class HRNotificationPreferenceSerializer(serializers.ModelSerializer):
    class Meta:
        model = HRNotificationPreference
        fields = [
            "email_notifications",
            "application_alerts",
            "screening_alerts",
            "interview_alerts",
            "recruitment_alerts",
        ]


class HRChangePasswordSerializer(serializers.Serializer):
    current_password = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
    )

    new_password = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
    )

    confirm_password = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
    )

    def validate(self, attrs):
        user = self.context["request"].user

        if not user.check_password(attrs["current_password"]):
            raise serializers.ValidationError({
                "current_password": "Current password is incorrect."
            })

        if attrs["new_password"] != attrs["confirm_password"]:
            raise serializers.ValidationError({
                "confirm_password": "New passwords do not match."
            })

        if attrs["current_password"] == attrs["new_password"]:
            raise serializers.ValidationError({
                "new_password": "New password must be different."
            })

        password_validation.validate_password(
            attrs["new_password"],
            user=user,
        )

        return attrs
