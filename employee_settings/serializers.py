
from django.contrib.auth import get_user_model
from rest_framework import serializers


User = get_user_model()


def get_user_name(user):
    """
    Supports either a full_name field or first_name/last_name fields.
    """
    field_names = {field.name for field in User._meta.get_fields()}

    if "full_name" in field_names:
        return getattr(user, "full_name", "") or ""

    if "first_name" in field_names or "last_name" in field_names:
        first_name = getattr(user, "first_name", "") or ""
        last_name = getattr(user, "last_name", "") or ""
        return f"{first_name} {last_name}".strip()

    if "name" in field_names:
        return getattr(user, "name", "") or ""

    return user.get_username()


def save_user_name(user, full_name):
    """
    Saves the name using the fields available in the existing User model.
    """
    field_names = {field.name for field in User._meta.get_fields()}
    full_name = full_name.strip()

    if "full_name" in field_names:
        user.full_name = full_name

    elif "first_name" in field_names or "last_name" in field_names:
        parts = full_name.split(maxsplit=1)
        user.first_name = parts[0] if parts else ""
        user.last_name = parts[1] if len(parts) > 1 else ""

    elif "name" in field_names:
        user.name = full_name

    else:
        raise serializers.ValidationError({
            "full_name": "Your User model does not have a supported name field."
        })


class EmployeeProfileSerializer(serializers.Serializer):
    id = serializers.IntegerField(read_only=True)
    full_name = serializers.CharField(max_length=255)
    email = serializers.EmailField()

    def validate_email(self, value):
        user = self.context.get("user")

        if user:
            existing_users = User.objects.filter(email__iexact=value).exclude(
                pk=user.pk
            )

            if existing_users.exists():
                raise serializers.ValidationError(
                    "This email address is already registered."
                )

        return value

    def update(self, instance, validated_data):
        save_user_name(instance, validated_data["full_name"])
        instance.email = validated_data["email"]

        instance.save()
        return instance

    def to_representation(self, instance):
        return {
            "id": instance.pk,
            "full_name": get_user_name(instance),
            "email": instance.email,
        }


class ChangePasswordSerializer(serializers.Serializer):
    current_password = serializers.CharField(
        write_only=True,
        required=True,
        trim_whitespace=False
    )

    new_password = serializers.CharField(
        write_only=True,
        required=True,
        min_length=8,
        trim_whitespace=False
    )

    confirm_password = serializers.CharField(
        write_only=True,
        required=True,
        trim_whitespace=False
    )

    def validate(self, attrs):
        user = self.context["user"]

        if not user.check_password(attrs["current_password"]):
            raise serializers.ValidationError({
                "current_password": "Your current password is incorrect."
            })

        if attrs["new_password"] != attrs["confirm_password"]:
            raise serializers.ValidationError({
                "confirm_password": "The new passwords do not match."
            })

        from django.contrib.auth.password_validation import validate_password

        validate_password(attrs["new_password"], user=user)

        return attrs
