from datetime import timedelta

from django.db.models import Count, Q, Avg
from django.db.models.functions import TruncDate
from django.utils import timezone

from recruitment.models import (
    JobPosting,
    JobApplication,
    ResumeScreeningResult,
    ManualResumeScreening,
)

from hr_interviews.models import HRInterview, InterviewEvaluation


PERIOD_DAYS = {
    "7 days": 7,
    "30 days": 30,
    "3 months": 90,
    "6 months": 180,
}


def get_period_start(period):
    days = PERIOD_DAYS.get(period, 30)
    return timezone.now() - timedelta(days=days)


def build_report_data(user, period="30 days"):
    start_date = get_period_start(period)

    # Only jobs created by the logged-in HR user.
    jobs = JobPosting.objects.filter(
        created_by=user
    )

    # Only applications received for that HR user's jobs.
    applications = JobApplication.objects.filter(
        job__created_by=user,
        applied_at__gte=start_date,
    ).select_related(
        "job",
        "applicant",
    )

    total_applications = applications.count()

    shortlisted = applications.filter(
        stage=JobApplication.Stage.SHORTLISTED
    ).count()

    selected = applications.filter(
        stage=JobApplication.Stage.SELECTED
    ).count()

    # Applications screened using the normal application workflow.
    application_screenings = ResumeScreeningResult.objects.filter(
        application__job__created_by=user,
        application__applied_at__gte=start_date,
    )

    # External resumes uploaded by HR for AI screening.
    manual_screenings = ManualResumeScreening.objects.filter(
        job__created_by=user,
        uploaded_by=user,
        created_at__gte=start_date,
        status=ManualResumeScreening.Status.COMPLETED,
    )

    resumes_screened = (
        application_screenings.count()
        + manual_screenings.count()
    )

    # ---------------------------------------------------------
    # APPLICATION TRENDS
    # ---------------------------------------------------------

    days = PERIOD_DAYS.get(period, 30)

    trend_rows = (
        applications
        .annotate(day=TruncDate("applied_at"))
        .values("day")
        .annotate(total=Count("id"))
        .order_by("day")
    )

    trend_lookup = {
        row["day"]: row["total"]
        for row in trend_rows
    }

    today = timezone.localdate()
    trend_start = today - timedelta(days=days - 1)

    application_trends = []

    for offset in range(days):
        current_day = trend_start + timedelta(days=offset)

        application_trends.append({
            "date": current_day.isoformat(),
            "label": current_day.strftime("%d %b"),
            "applications": trend_lookup.get(current_day, 0),
        })

    # ---------------------------------------------------------
    # ATS SCORE DISTRIBUTION
    # ---------------------------------------------------------

    ats_scores = list(
        application_screenings.values_list(
            "ats_score",
            flat=True,
        )
    )

    ats_scores.extend(
        manual_screenings.exclude(
            ats_score__isnull=True
        ).values_list(
            "ats_score",
            flat=True,
        )
    )

    ats_ranges = [
        ("0-20", 0, 20),
        ("21-40", 21, 40),
        ("41-60", 41, 60),
        ("61-80", 61, 80),
        ("81-100", 81, 100),
    ]

    ats_distribution = []

    for label, minimum, maximum in ats_ranges:
        count = sum(
            1
            for score in ats_scores
            if score is not None and minimum <= score <= maximum
        )

        ats_distribution.append({
            "range": label,
            "count": count,
        })

    # ---------------------------------------------------------
    # RECRUITMENT FUNNEL
    # ---------------------------------------------------------

    funnel_stages = [
        ("applied", "Applied"),
        ("under_review", "Under Review"),
        ("shortlisted", "Shortlisted"),
        ("interview", "Interview"),
        ("selected", "Selected"),
        ("rejected", "Rejected"),
    ]

    recruitment_funnel = []

    for stage_value, stage_label in funnel_stages:
        recruitment_funnel.append({
            "stage": stage_value,
            "label": stage_label,
            "count": applications.filter(
                stage=stage_value
            ).count(),
        })

    # ---------------------------------------------------------
    # JOB-WISE PERFORMANCE
    # ---------------------------------------------------------

    job_rows = (
        jobs
        .annotate(
            total_applications=Count(
                "applications",
                filter=Q(
                    applications__applied_at__gte=start_date
                ),
            ),
            shortlisted_count=Count(
                "applications",
                filter=Q(
                    applications__applied_at__gte=start_date,
                    applications__stage=JobApplication.Stage.SHORTLISTED,
                ),
            ),
            selected_count=Count(
                "applications",
                filter=Q(
                    applications__applied_at__gte=start_date,
                    applications__stage=JobApplication.Stage.SELECTED,
                ),
            ),
            rejected_count=Count(
                "applications",
                filter=Q(
                    applications__applied_at__gte=start_date,
                    applications__stage=JobApplication.Stage.REJECTED,
                ),
            ),
        )
        .filter(total_applications__gt=0)
        .order_by("-total_applications")
    )

    job_performance = []

    for job in job_rows:
        job_performance.append({
            "job_id": job.id,
            "job_title": job.title,
            "department": job.department,
            "total_applications": job.total_applications,
            "shortlisted": job.shortlisted_count,
            "selected": job.selected_count,
            "rejected": job.rejected_count,
        })

    # ---------------------------------------------------------
    # HR INTERVIEW STATISTICS
    # ---------------------------------------------------------

    interviews = HRInterview.objects.filter(
        created_by=user,
        scheduled_at__gte=start_date,
    )

    interview_evaluations = InterviewEvaluation.objects.filter(
        interview__created_by=user,
        interview__scheduled_at__gte=start_date,
    )

    average_interview_score = (
        interview_evaluations.aggregate(
            average=Avg("overall_score")
        )["average"]
    )

    interview_statistics = {
        "total": interviews.count(),
        "scheduled": interviews.filter(
            status=HRInterview.Status.SCHEDULED
        ).count(),
        "completed": interviews.filter(
            status=HRInterview.Status.COMPLETED
        ).count(),
        "cancelled": interviews.filter(
            status=HRInterview.Status.CANCELLED
        ).count(),
        "no_show": interviews.filter(
            status=HRInterview.Status.NO_SHOW
        ).count(),
        "average_score": (
            round(float(average_interview_score), 2)
            if average_interview_score is not None
            else None
        ),
    }

    # ---------------------------------------------------------
    # FINAL RESPONSE
    # ---------------------------------------------------------

    return {
        "period": period,
        "kpis": {
            "total_applications": total_applications,
            "resumes_screened": resumes_screened,
            "shortlisted": shortlisted,
            "selected_candidates": selected,
        },
        "application_trends": application_trends,
        "ats_distribution": ats_distribution,
        "recruitment_funnel": recruitment_funnel,
        "job_performance": job_performance,
        "interview_statistics": interview_statistics,
    }