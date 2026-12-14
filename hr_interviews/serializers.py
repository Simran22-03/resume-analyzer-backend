from rest_framework import serializers
from .models import HRInterview, InterviewQuestion, InterviewEvaluation
from recruitment.models import JobApplication

class CandidateApplicationSerializer(serializers.ModelSerializer):
    candidate_name = serializers.SerializerMethodField()
    candidate_email = serializers.EmailField(source="applicant.email", read_only=True)
    job_title = serializers.CharField(source="job.title", read_only=True)
    department = serializers.CharField(source="job.department", read_only=True)
    class Meta:
        model = JobApplication
        fields = ["id", "candidate_name", "candidate_email", "job_title", "department", "stage", "applied_at"]
    def get_candidate_name(self, obj):
        name = f"{obj.applicant.first_name} {obj.applicant.last_name}".strip()
        return name or obj.applicant.email

class InterviewQuestionSerializer(serializers.ModelSerializer):
    class Meta:
        model = InterviewQuestion
        fields = ["id", "question_text", "category", "source", "sort_order", "created_at"]
        read_only_fields = ["id", "source", "created_at"]

class InterviewEvaluationSerializer(serializers.ModelSerializer):
    class Meta:
        model = InterviewEvaluation
        fields = ["id", "technical_score", "communication_score", "problem_solving_score", "role_fit_score", "overall_score", "strengths", "improvement_areas", "interviewer_feedback", "private_notes", "evaluated_by", "created_at", "updated_at"]
        read_only_fields = ["id", "overall_score", "evaluated_by", "created_at", "updated_at"]

class HRInterviewSerializer(serializers.ModelSerializer):
    candidate = CandidateApplicationSerializer(source="application", read_only=True)
    questions = InterviewQuestionSerializer(many=True, read_only=True)
    evaluation = InterviewEvaluationSerializer(read_only=True)
    class Meta:
        model = HRInterview
        fields = ["id", "application", "candidate", "round_number", "round_title", "interview_type", "mode", "scheduled_at", "duration_minutes", "interviewer_name", "interviewer_email", "meeting_url", "location", "instructions", "status", "decision", "internal_notes", "invitation_sent_at", "reminder_sent_at", "questions", "evaluation", "created_at", "updated_at"]
        read_only_fields = ["id", "created_by", "invitation_sent_at", "reminder_sent_at", "created_at", "updated_at"]
    def validate(self, attrs):
        mode = attrs.get("mode", getattr(self.instance, "mode", HRInterview.Mode.ONLINE))
        if mode == HRInterview.Mode.ONLINE and not attrs.get("meeting_url", getattr(self.instance, "meeting_url", "")):
            raise serializers.ValidationError({"meeting_url": "A meeting link is required for an external video interview."})
        if mode == HRInterview.Mode.OFFLINE and not attrs.get("location", getattr(self.instance, "location", "")):
            raise serializers.ValidationError({"location": "A physical interview location is required."})
        return attrs
    def validate_application(self, application):
        request = self.context.get("request")
        if request and application.job.created_by_id != request.user.id:
            raise serializers.ValidationError("You can only schedule interviews for applications to your own job postings.")
        return application
    
class EmployeeInterviewEvaluationSerializer(serializers.ModelSerializer):
    """
    Employee-safe evaluation details.
    Private notes are intentionally excluded.
    """

    class Meta:
        model = InterviewEvaluation
        fields = [
            "overall_score",
            "strengths",
            "improvement_areas",
            "interviewer_feedback",
        ]
        read_only_fields = fields


class EmployeeHRInterviewSerializer(serializers.ModelSerializer):
    job_title = serializers.CharField(
        source="application.job.title",
        read_only=True
    )

    evaluation = EmployeeInterviewEvaluationSerializer(
        read_only=True
    )

    class Meta:
        model = HRInterview
        fields = [
            "id",
            "application",
            "job_title",
            "round_number",
            "round_title",
            "interview_type",
            "mode",
            "scheduled_at",
            "duration_minutes",
            "interviewer_name",
            "meeting_url",
            "location",
            "instructions",
            "status",
            "decision",
            "evaluation",
        ]
        read_only_fields = fields

