from django.urls import reverse
from rest_framework import serializers

from .models import (
    JobPosting,
    JobApplication,
    ResumeScreeningResult,
)


class JobPostingSerializer(serializers.ModelSerializer):
    class Meta:
        model = JobPosting
        fields = "__all__"
        read_only_fields = (
            "id",
            "created_by",
            "created_at",
            "updated_at",
        )


class JobApplicationSerializer(serializers.ModelSerializer):
    # Keep the existing frontend response keys while mapping them to
    # the current model fields (applicant and stage).
    employee = serializers.PrimaryKeyRelatedField(
        source="applicant",
        read_only=True,
    )
    status = serializers.CharField(source="stage", read_only=True)

    candidate_id = serializers.IntegerField(source="applicant.id", read_only=True)
    candidate_name = serializers.SerializerMethodField()
    candidate_email = serializers.EmailField(source="applicant.email", read_only=True)
    job_title = serializers.CharField(source="job.title", read_only=True)
    department = serializers.CharField(source="job.department", read_only=True)
    resume_name = serializers.SerializerMethodField()
    resume_url = serializers.SerializerMethodField()

    ats_score = serializers.SerializerMethodField()
    matched_skills = serializers.SerializerMethodField()
    missing_skills = serializers.SerializerMethodField()
    screening_feedback = serializers.SerializerMethodField()
    strengths = serializers.SerializerMethodField()
    weaknesses = serializers.SerializerMethodField()
    recommendations = serializers.SerializerMethodField()
    screened_at = serializers.SerializerMethodField()

    class Meta:
        model = JobApplication
        fields = [
            "id", "job", "employee", "resume", "cover_letter",
            "status", "applied_at", "updated_at",
            "candidate_id", "candidate_name", "candidate_email",
            "job_title", "department", "resume_name", "resume_url",
            "ats_score", "matched_skills", "missing_skills",
            "screening_feedback", "strengths", "weaknesses",
            "recommendations", "screened_at",
        ]
        read_only_fields = fields

    def get_candidate_name(self, obj):
        full_name = f"{obj.applicant.first_name} {obj.applicant.last_name}".strip()
        return full_name or obj.applicant.email

    def get_resume_name(self, obj):
        if obj.resume and obj.resume.file:
            return obj.resume.file.name.rsplit("/", 1)[-1]
        return "Resume unavailable"

    def get_resume_url(self, obj):
        request = self.context.get("request")
        if not request or not obj.resume or not obj.resume.file:
            return None
        return request.build_absolute_uri(
            reverse("hr-application-resume", kwargs={"pk": obj.pk})
        )

    @staticmethod
    def _screening(obj):
        try:
            return obj.screening_result
        except ResumeScreeningResult.DoesNotExist:
            return None

    def get_ats_score(self, obj):
        result = self._screening(obj)
        return result.ats_score if result else None

    def get_matched_skills(self, obj):
        result = self._screening(obj)
        return result.matched_skills if result else []

    def get_missing_skills(self, obj):
        result = self._screening(obj)
        return result.missing_skills if result else []

    def get_screening_feedback(self, obj):
        result = self._screening(obj)
        return result.summary if result else ""

    def get_strengths(self, obj):
        result = self._screening(obj)
        return result.strengths if result else []

    def get_weaknesses(self, obj):
        result = self._screening(obj)
        return result.concerns if result else []

    def get_recommendations(self, obj):
        result = self._screening(obj)
        if not result or not result.recommendation:
            return []
        return [result.recommendation]

    def get_screened_at(self, obj):
        result = self._screening(obj)
        return result.created_at if result else None


class HRApplicationStatusSerializer(serializers.ModelSerializer):
    # API keeps accepting/returning "status"; database field is "stage".
    status = serializers.ChoiceField(
        source="stage",
        choices=JobApplication.Stage.choices,
    )

    class Meta:
        model = JobApplication
        fields = ["status"]


class ResumeScreeningResultSerializer(serializers.ModelSerializer):
    class Meta:
        model = ResumeScreeningResult
        fields = "__all__"
        read_only_fields = (
            "id",
            "application",
            "job_description_snapshot",
            "ats_score",
            "matched_skills",
            "missing_skills",
            "strengths",
            "concerns",
            "summary",
            "recommendation",
            "model_name",
            "created_at",
        )
