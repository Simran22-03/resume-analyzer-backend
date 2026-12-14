from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from recruitment.models import JobApplication

class HRInterview(models.Model):
    class InterviewType(models.TextChoices):
        TECHNICAL = "technical", "Technical"
        HR = "hr", "HR"
        MIXED = "mixed", "Mixed"
        MANAGERIAL = "managerial", "Managerial"

    class Mode(models.TextChoices):
        ONLINE = "online", "External video call"
        OFFLINE = "offline", "In person"

    class Status(models.TextChoices):
        SCHEDULED = "scheduled", "Scheduled"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"
        RESCHEDULED = "rescheduled", "Rescheduled"
        NO_SHOW = "no_show", "No show"

    class Decision(models.TextChoices):
        PENDING = "pending", "Pending"
        NEXT_ROUND = "next_round", "Move to next round"
        SELECTED = "selected", "Selected"
        REJECTED = "rejected", "Rejected"
        ON_HOLD = "on_hold", "On hold"

    application = models.ForeignKey(JobApplication, on_delete=models.CASCADE, related_name="hr_interviews")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="created_hr_interviews")
    round_number = models.PositiveSmallIntegerField(default=1, validators=[MinValueValidator(1), MaxValueValidator(20)])
    round_title = models.CharField(max_length=120, default="Round 1")
    interview_type = models.CharField(max_length=20, choices=InterviewType.choices, default=InterviewType.TECHNICAL)
    mode = models.CharField(max_length=12, choices=Mode.choices, default=Mode.ONLINE)
    scheduled_at = models.DateTimeField(db_index=True)
    duration_minutes = models.PositiveSmallIntegerField(default=45, validators=[MinValueValidator(5), MaxValueValidator(480)])
    interviewer_name = models.CharField(max_length=150)
    interviewer_email = models.EmailField(blank=True)
    meeting_url = models.URLField(blank=True)
    location = models.CharField(max_length=255, blank=True)
    instructions = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.SCHEDULED, db_index=True)
    decision = models.CharField(max_length=20, choices=Decision.choices, default=Decision.PENDING)
    internal_notes = models.TextField(blank=True)
    invitation_sent_at = models.DateTimeField(null=True, blank=True)
    reminder_sent_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["scheduled_at", "round_number"]
        indexes = [models.Index(fields=["created_by", "status", "scheduled_at"]), models.Index(fields=["application", "round_number"])]

    def __str__(self):
        return f"{self.application.applicant.email} - {self.round_title}"

class InterviewQuestion(models.Model):
    class Source(models.TextChoices):
        AI = "ai", "AI generated"
        HR = "hr", "Added by HR"
    interview = models.ForeignKey(HRInterview, on_delete=models.CASCADE, related_name="questions")
    question_text = models.TextField()
    category = models.CharField(max_length=100, default="General")
    source = models.CharField(max_length=5, choices=Source.choices, default=Source.AI)
    sort_order = models.PositiveSmallIntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ["sort_order", "id"]

class InterviewEvaluation(models.Model):
    interview = models.OneToOneField(HRInterview, on_delete=models.CASCADE, related_name="evaluation")
    technical_score = models.PositiveSmallIntegerField(default=0, validators=[MinValueValidator(0), MaxValueValidator(10)])
    communication_score = models.PositiveSmallIntegerField(default=0, validators=[MinValueValidator(0), MaxValueValidator(10)])
    problem_solving_score = models.PositiveSmallIntegerField(default=0, validators=[MinValueValidator(0), MaxValueValidator(10)])
    role_fit_score = models.PositiveSmallIntegerField(default=0, validators=[MinValueValidator(0), MaxValueValidator(10)])
    overall_score = models.DecimalField(max_digits=4, decimal_places=2, default=0)
    strengths = models.TextField(blank=True)
    improvement_areas = models.TextField(blank=True)
    interviewer_feedback = models.TextField(blank=True)
    private_notes = models.TextField(blank=True)
    evaluated_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="hr_interview_evaluations")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    def save(self, *args, **kwargs):
        self.overall_score = round((self.technical_score + self.communication_score + self.problem_solving_score + self.role_fit_score) / 4, 2)
        super().save(*args, **kwargs)
