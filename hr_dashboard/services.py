
from datetime import timedelta

from django.utils import timezone

from recruitment.models import (
    JobPosting,
    JobApplication,
    ResumeScreeningResult,
    ManualResumeScreening,
)

from hr_interviews.models import HRInterview


def percentage(value, total):
    if not total:
        return 0

    return round((value / total) * 100)


def get_dashboard_data(user):
    now = timezone.now()

    month_start = now.replace(
        day=1,
        hour=0,
        minute=0,
        second=0,
        microsecond=0,
    )

    active_since = now - timedelta(days=30)

    # --------------------------------------------------
    # HR-OWNED JOBS AND APPLICATIONS
    # --------------------------------------------------

    jobs = JobPosting.objects.filter(
        created_by=user
    )

    applications = JobApplication.objects.filter(
        job__created_by=user
    ).select_related(
        "job",
        "applicant",
    )

    total_candidates = (
        applications
        .values("applicant_id")
        .distinct()
        .count()
    )

    # --------------------------------------------------
    # RESUME ANALYSES THIS MONTH
    # --------------------------------------------------

    application_screenings = ResumeScreeningResult.objects.filter(
        application__job__created_by=user,
        created_at__gte=month_start,
    )

    manual_screenings = ManualResumeScreening.objects.filter(
        job__created_by=user,
        uploaded_by=user,
        status=ManualResumeScreening.Status.COMPLETED,
        created_at__gte=month_start,
    )

    resume_analyses = (
        application_screenings.count()
        + manual_screenings.count()
    )

    # --------------------------------------------------
    # COMPLETED HR INTERVIEWS THIS MONTH
    # --------------------------------------------------

    interviews = HRInterview.objects.filter(
        created_by=user
    )

    completed_interviews = interviews.filter(
        status=HRInterview.Status.COMPLETED,
        updated_at__gte=month_start,
    ).count()

    # --------------------------------------------------
    # ENGAGEMENT
    # --------------------------------------------------

    screened_candidates = (
        applications
        .filter(screening_result__isnull=False)
        .values("applicant_id")
        .distinct()
        .count()
    )

    interviewed_candidates = (
        interviews
        .filter(status=HRInterview.Status.COMPLETED)
        .values("application__applicant_id")
        .distinct()
        .count()
    )

    active_candidates = (
        applications
        .filter(updated_at__gte=active_since)
        .values("applicant_id")
        .distinct()
        .count()
    )

    resume_engagement = percentage(
        screened_candidates,
        total_candidates,
    )

    interview_engagement = percentage(
        interviewed_candidates,
        total_candidates,
    )

    active_engagement = percentage(
        active_candidates,
        total_candidates,
    )

    engagement_score = (
        round(
            (
                resume_engagement
                + interview_engagement
                + active_engagement
            ) / 3
        )
        if total_candidates
        else 0
    )

    # --------------------------------------------------
    # HR INSIGHTS
    # --------------------------------------------------

    shortlisted = applications.filter(
        stage=JobApplication.Stage.SHORTLISTED
    ).count()

    selected = applications.filter(
        stage=JobApplication.Stage.SELECTED
    ).count()

    scheduled_interviews = interviews.filter(
        status=HRInterview.Status.SCHEDULED
    ).count()

    insights = []

    if total_candidates == 0:
        insights.append(
            "No candidates have applied to your job postings yet."
        )
    else:
        insights.append(
            f"You are managing {total_candidates} unique candidates "
            f"across {jobs.count()} job postings."
        )

        insights.append(
            f"{resume_engagement}% of your candidates have an "
            "AI resume screening result."
        )

        insights.append(
            f"{interview_engagement}% of your candidates have "
            "completed an HR interview."
        )

        if scheduled_interviews:
            insights.append(
                f"You currently have {scheduled_interviews} "
                "scheduled interviews."
            )

        if shortlisted or selected:
            insights.append(
                f"{shortlisted} candidates are shortlisted and "
                f"{selected} candidates are selected."
            )

    # --------------------------------------------------
    # RECENT ACTIVITY
    # --------------------------------------------------

    activity = []

    for job in jobs.order_by("-created_at")[:8]:
        activity.append({
            "type": "job",
            "title": f"Job posted: {job.title}",
            "description": job.department,
            "timestamp": job.created_at,
        })

    for application in applications.order_by("-applied_at")[:12]:
        candidate_name = (
            application.applicant.get_full_name()
            or application.applicant.email
        )

        activity.append({
            "type": "application",
            "title": f"New application from {candidate_name}",
            "description": application.job.title,
            "timestamp": application.applied_at,
        })

    for screening in application_screenings.order_by("-created_at")[:8]:
        candidate_name = (
            screening.application.applicant.get_full_name()
            or screening.application.applicant.email
        )

        activity.append({
            "type": "resume",
            "title": f"Resume analysed for {candidate_name}",
            "description": screening.application.job.title,
            "timestamp": screening.created_at,
        })

    for screening in manual_screenings.order_by("-created_at")[:8]:
        activity.append({
            "type": "manual_resume",
            "title": f"Resume analysed: {screening.original_filename}",
            "description": screening.job.title,
            "timestamp": screening.created_at,
        })

    for interview in interviews.select_related(
        "application__applicant",
        "application__job",
    ).order_by("-updated_at")[:10]:

        candidate_name = (
            interview.application.applicant.get_full_name()
            or interview.application.applicant.email
        )

        activity.append({
            "type": "interview",
            "title": (
                f"Interview {interview.status.replace('_', ' ')}: "
                f"{candidate_name}"
            ),
            "description": (
                f"{interview.application.job.title} - "
                f"{interview.round_title}"
            ),
            "timestamp": interview.updated_at,
        })

    activity.sort(
        key=lambda item: item["timestamp"],
        reverse=True,
    )

    recent_activity = [
        {
            **item,
            "timestamp": item["timestamp"].isoformat(),
        }
        for item in activity[:8]
    ]

    # --------------------------------------------------
    # RESPONSE
    # --------------------------------------------------

    return {
        "metrics": {
            "total_candidates": total_candidates,
            "resume_analyses_this_month": resume_analyses,
            "interviews_completed_this_month": completed_interviews,
        },

        "engagement": {
            "score": engagement_score,
            "resume_engagement": resume_engagement,
            "interview_engagement": interview_engagement,
            "active_candidates": active_engagement,
            "active_candidate_count": active_candidates,
        },

        "insights": insights,

        "recent_activity": recent_activity,

        "meta": {
            "month": now.strftime("%B %Y"),
            "active_window_days": 30,
        },
    }
