from django.contrib import admin
from .models import HRInterview, InterviewQuestion, InterviewEvaluation
class InterviewQuestionInline(admin.TabularInline):
    model = InterviewQuestion
    extra = 0
@admin.register(HRInterview)
class HRInterviewAdmin(admin.ModelAdmin):
    list_display = ("id", "application", "round_title", "scheduled_at", "status", "decision", "created_by")
    list_filter = ("status", "decision", "interview_type", "mode")
    search_fields = ("application__applicant__email", "application__job__title", "interviewer_name")
    inlines = [InterviewQuestionInline]
@admin.register(InterviewEvaluation)
class InterviewEvaluationAdmin(admin.ModelAdmin):
    list_display = ("interview", "overall_score", "evaluated_by", "updated_at")
