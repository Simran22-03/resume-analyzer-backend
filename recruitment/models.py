
from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from dashboard.models import Resume


class JobPosting(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        PUBLISHED = "published", "Published"
        PAUSED = "paused", "Paused"
        CLOSED = "closed", "Closed"

    class EmploymentType(models.TextChoices):
        FULL_TIME = "full_time", "Full-time"
        PART_TIME = "part_time", "Part-time"
        CONTRACT = "contract", "Contract"
        INTERNSHIP = "internship", "Internship"
        REMOTE = "remote", "Remote"

    title = models.CharField(max_length=200)
    department = models.CharField(max_length=150)
    location = models.CharField(max_length=200)

    employment_type = models.CharField(
        max_length=20,
        choices=EmploymentType.choices,
        default=EmploymentType.FULL_TIME,
    )

    experience = models.CharField(max_length=100)
    description = models.TextField()
    responsibilities = models.TextField(blank=True, default="")
    requirements = models.TextField(blank=True)

    salary_min = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
    )

    salary_max = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
    )

    application_deadline = models.DateField(
        null=True,
        blank=True,
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
        db_index=True,
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_job_postings",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status", "created_at"]),
            models.Index(fields=["department", "status"]),
        ]

    def __str__(self):
        return f"{self.title} - {self.department}"


class JobApplication(models.Model):
    class Stage(models.TextChoices):
        APPLIED = "applied", "Applied"
        UNDER_REVIEW = "under_review", "Under Review"
        SHORTLISTED = "shortlisted", "Shortlisted"
        INTERVIEW = "interview", "Interview"
        SELECTED = "selected", "Selected"
        REJECTED = "rejected", "Rejected"

    job = models.ForeignKey(
        JobPosting,
        on_delete=models.CASCADE,
        related_name="applications",
    )

    applicant = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="job_applications",
    )

    resume = models.ForeignKey(
        Resume,
        on_delete=models.PROTECT,
        related_name="job_applications",
    )

    cover_letter = models.TextField(blank=True)

    stage = models.CharField(
        max_length=20,
        choices=Stage.choices,
        default=Stage.APPLIED,
        db_index=True,
    )

    applied_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-applied_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["job", "applicant"],
                name="unique_application_per_job_and_applicant",
            )
        ]
        indexes = [
            models.Index(fields=["job", "stage"]),
            models.Index(fields=["applicant", "applied_at"]),
        ]

    def __str__(self):
        return f"{self.applicant.email} → {self.job.title}"


class ResumeScreeningResult(models.Model):
    """Job-specific AI screening for an employee application."""

    application = models.OneToOneField(
        JobApplication,
        on_delete=models.CASCADE,
        related_name="screening_result",
    )

    job_description_snapshot = models.TextField()

    ats_score = models.PositiveSmallIntegerField(
        validators=[
            MinValueValidator(0),
            MaxValueValidator(100),
        ],
    )

    matched_skills = models.JSONField(default=list, blank=True)
    missing_skills = models.JSONField(default=list, blank=True)
    strengths = models.JSONField(default=list, blank=True)
    concerns = models.JSONField(default=list, blank=True)

    summary = models.TextField(blank=True)
    recommendation = models.CharField(max_length=40, blank=True)
    model_name = models.CharField(max_length=100, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return (
            f"Screening for application #{self.application_id} "
            f"({self.ats_score}%)"
        )


class ManualResumeEvaluation(models.Model):
    """HR's manual assessment of an applicant for a specific job."""

    class Recommendation(models.TextChoices):
        UNDER_REVIEW = "under_review", "Keep Under Review"
        SHORTLISTED = "shortlisted", "Shortlist"
        REJECTED = "rejected", "Reject"

    application = models.OneToOneField(
        JobApplication,
        on_delete=models.CASCADE,
        related_name="manual_evaluation",
    )

    technical_skills = models.PositiveSmallIntegerField(
        default=5,
        validators=[
            MinValueValidator(0),
            MaxValueValidator(10),
        ],
    )

    relevant_experience = models.PositiveSmallIntegerField(
        default=5,
        validators=[
            MinValueValidator(0),
            MaxValueValidator(10),
        ],
    )

    projects = models.PositiveSmallIntegerField(
        default=5,
        validators=[
            MinValueValidator(0),
            MaxValueValidator(10),
        ],
    )

    education = models.PositiveSmallIntegerField(
        default=5,
        validators=[
            MinValueValidator(0),
            MaxValueValidator(10),
        ],
    )

    communication = models.PositiveSmallIntegerField(
        default=5,
        validators=[
            MinValueValidator(0),
            MaxValueValidator(10),
        ],
    )

    overall_suitability = models.PositiveSmallIntegerField(
        default=5,
        validators=[
            MinValueValidator(0),
            MaxValueValidator(10),
        ],
    )

    strengths = models.TextField(blank=True)
    weaknesses = models.TextField(blank=True)
    hr_notes = models.TextField(blank=True)

    recommendation = models.CharField(
        max_length=20,
        choices=Recommendation.choices,
        default=Recommendation.UNDER_REVIEW,
    )

    evaluated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="manual_resume_evaluations",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self):
        return (
            f"Manual evaluation - application "
            f"#{self.application_id}"
        )


class ManualResumeScreening(models.Model):
    """
    External resume uploaded by HR for AI screening using Groq.
    This model is separate from manual HR evaluation.
    """

    class Status(models.TextChoices):
        COMPLETED = "completed", "Completed"
        FAILED = "failed", "Failed"

    job = models.ForeignKey(
        JobPosting,
        on_delete=models.CASCADE,
        related_name="manual_resume_screenings",
    )

    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="manual_resume_screenings",
    )

    resume_file = models.FileField(
        upload_to="manual_resume_screening/%Y/%m/"
    )

    original_filename = models.CharField(max_length=255)

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.FAILED,
        db_index=True,
    )

    ats_score = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[
            MinValueValidator(0),
            MaxValueValidator(100),
        ],
    )

    matched_skills = models.JSONField(default=list, blank=True)
    missing_skills = models.JSONField(default=list, blank=True)
    strengths = models.JSONField(default=list, blank=True)
    weaknesses = models.JSONField(default=list, blank=True)
    recommendations = models.JSONField(default=list, blank=True)

    ai_feedback = models.TextField(blank=True)
    error_message = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return (
            f"{self.original_filename} - "
            f"{self.job.title} ({self.status})"
        )


class HRUploadedResume(models.Model):
    """
    External resume uploaded by HR for manual evaluation only.
    Groq is NOT used for this model.
    """

    class Recommendation(models.TextChoices):
        UNDER_REVIEW = "under_review", "Under Review"
        SHORTLISTED = "shortlisted", "Shortlisted"
        REJECTED = "rejected", "Rejected"

    job = models.ForeignKey(
        JobPosting,
        on_delete=models.CASCADE,
        related_name="hr_uploaded_resumes",
    )

    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="hr_uploaded_resumes",
    )

    resume_file = models.FileField(
        upload_to="hr_manual_resumes/%Y/%m/"
    )

    original_filename = models.CharField(max_length=255)

    candidate_name = models.CharField(
        max_length=200,
        blank=True,
    )

    candidate_email = models.EmailField(blank=True)

    technical_skills = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[
            MinValueValidator(0),
            MaxValueValidator(10),
        ],
    )

    relevant_experience = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[
            MinValueValidator(0),
            MaxValueValidator(10),
        ],
    )

    projects = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[
            MinValueValidator(0),
            MaxValueValidator(10),
        ],
    )

    education = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[
            MinValueValidator(0),
            MaxValueValidator(10),
        ],
    )

    communication = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[
            MinValueValidator(0),
            MaxValueValidator(10),
        ],
    )

    overall_suitability = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[
            MinValueValidator(0),
            MaxValueValidator(10),
        ],
    )

    strengths = models.TextField(blank=True)
    weaknesses = models.TextField(blank=True)
    hr_notes = models.TextField(blank=True)

    recommendation = models.CharField(
        max_length=20,
        choices=Recommendation.choices,
        default=Recommendation.UNDER_REVIEW,
    )

    evaluated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="evaluated_external_resumes",
    )

    evaluated_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return (
            f"{self.original_filename} - "
            f"{self.job.title}"
        )
