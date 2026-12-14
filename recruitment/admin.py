from django.contrib import admin

from .models import (
    JobPosting, JobApplication, ResumeScreeningResult,
    ManualResumeEvaluation, ManualResumeScreening,
)


@admin.register(JobPosting)
class JobPostingAdmin(admin.ModelAdmin):
    list_display = ("title", "department", "employment_type", "status", "created_by", "created_at")
    list_filter = ("status", "employment_type", "department")
    search_fields = ("title", "department", "location")


@admin.register(JobApplication)
class JobApplicationAdmin(admin.ModelAdmin):
    list_display = ("job", "applicant", "stage", "applied_at")
    list_filter = ("stage", "applied_at")
    search_fields = ("job__title", "applicant__email")


@admin.register(ResumeScreeningResult)
class ResumeScreeningResultAdmin(admin.ModelAdmin):
    list_display = ("application", "ats_score", "recommendation", "created_at")
    list_filter = ("recommendation", "created_at")
    search_fields = ("application__job__title", "application__applicant__email")


@admin.register(ManualResumeEvaluation)
class ManualResumeEvaluationAdmin(admin.ModelAdmin):
    list_display = ("application", "overall_suitability", "recommendation", "evaluated_by", "updated_at")
    list_filter = ("recommendation", "updated_at")
    search_fields = ("application__job__title", "application__applicant__email")


@admin.register(ManualResumeScreening)
class ManualResumeScreeningAdmin(admin.ModelAdmin):
    list_display = ("original_filename", "job", "status", "ats_score", "uploaded_by", "created_at")
    list_filter = ("status", "job", "created_at")
    search_fields = ("original_filename", "job__title", "uploaded_by__email")
    readonly_fields = ("created_at",)
