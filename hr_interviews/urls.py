
from django.urls import path

from .views import (
    CandidateApplicationsView,
    InterviewListCreateView,
    InterviewDetailView,
    InterviewDashboardView,
    InterviewQuestionListCreateView,
    InterviewQuestionDetailView,
    GenerateQuestionsView,
    InterviewEvaluationView,
    InterviewDecisionView,
    InterviewEmailView,
    EmployeeMyInterviewsView,
)

urlpatterns = [
    # HR Dashboard
    path(
        "dashboard/",
        InterviewDashboardView.as_view(),
        name="hr-interview-dashboard"
    ),

    # HR Applications
    path(
        "applications/",
        CandidateApplicationsView.as_view(),
        name="hr-interview-applications"
    ),

    # Employee Interviews
    path(
        "employee/my-interviews/",
        EmployeeMyInterviewsView.as_view(),
        name="employee-my-interviews"
    ),

    # HR Interview Management
    path(
        "",
        InterviewListCreateView.as_view(),
        name="hr-interview-list-create"
    ),

    path(
        "<int:pk>/",
        InterviewDetailView.as_view(),
        name="hr-interview-detail"
    ),

    path(
        "<int:pk>/questions/",
        InterviewQuestionListCreateView.as_view(),
        name="hr-interview-questions"
    ),

    path(
        "<int:pk>/questions/generate/",
        GenerateQuestionsView.as_view(),
        name="hr-interview-generate-questions"
    ),

    path(
        "<int:pk>/questions/<int:question_id>/",
        InterviewQuestionDetailView.as_view(),
        name="hr-interview-question-detail"
    ),

    path(
        "<int:pk>/evaluation/",
        InterviewEvaluationView.as_view(),
        name="hr-interview-evaluation"
    ),

    path(
        "<int:pk>/decision/",
        InterviewDecisionView.as_view(),
        name="hr-interview-decision"
    ),

    path(
        "<int:pk>/email/",
        InterviewEmailView.as_view(),
        name="hr-interview-email"
    ),
]
