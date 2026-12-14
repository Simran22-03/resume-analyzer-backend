import csv
import mimetypes
import os

from django.db import IntegrityError, transaction
from django.http import FileResponse, HttpResponse
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.utils import timezone

from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from dashboard.models import Resume
from dashboard.services import extract_text_from_pdf
from dashboard.groq_service import analyze_resume

from .models import (
    JobPosting,
    JobApplication,
    ResumeScreeningResult,
    ManualResumeEvaluation,
    ManualResumeScreening,
    HRUploadedResume,
)
from .serializers import (
    JobPostingSerializer,
    JobApplicationSerializer,
    HRApplicationStatusSerializer,
)


# ---------------------------------------------------------
# ROLE HELPERS
# ---------------------------------------------------------

def user_role(user):
    return str(getattr(user, "role", "")).strip().lower()


def is_hr(user):
    return user_role(user) == "hr"


def is_employee(user):
    return user_role(user) == "employee"


# ---------------------------------------------------------
# PERMISSION MIXINS
# ---------------------------------------------------------

class HRPermissionMixin:
    permission_classes = [IsAuthenticated]

    def check_hr(self, request):
        if not is_hr(request.user):
            return Response(
                {"detail": "Only HR users can access this resource."},
                status=status.HTTP_403_FORBIDDEN,
            )
        return None


class EmployeePermissionMixin:
    permission_classes = [IsAuthenticated]

    def check_employee(self, request):
        if not is_employee(request.user):
            return Response(
                {"detail": "Only employees can access this resource."},
                status=status.HTTP_403_FORBIDDEN,
            )
        return None


# ---------------------------------------------------------
# HR JOB MANAGEMENT
# ---------------------------------------------------------

class HRJobListCreateView(HRPermissionMixin, generics.ListCreateAPIView):
    serializer_class = JobPostingSerializer

    def get_queryset(self):
        return JobPosting.objects.filter(
            created_by=self.request.user
        ).order_by("-created_at")

    def list(self, request, *args, **kwargs):
        denied = self.check_hr(request)
        if denied:
            return denied
        return super().list(request, *args, **kwargs)

    def create(self, request, *args, **kwargs):
        denied = self.check_hr(request)
        if denied:
            return denied
        return super().create(request, *args, **kwargs)

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


class HRJobDetailView(HRPermissionMixin, generics.RetrieveUpdateDestroyAPIView):
    serializer_class = JobPostingSerializer
    lookup_field = "pk"

    def get_queryset(self):
        return JobPosting.objects.filter(
            created_by=self.request.user
        )

    def retrieve(self, request, *args, **kwargs):
        denied = self.check_hr(request)
        if denied:
            return denied
        return super().retrieve(request, *args, **kwargs)

    def update(self, request, *args, **kwargs):
        denied = self.check_hr(request)
        if denied:
            return denied
        return super().update(request, *args, **kwargs)

    def partial_update(self, request, *args, **kwargs):
        denied = self.check_hr(request)
        if denied:
            return denied
        return super().partial_update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        denied = self.check_hr(request)
        if denied:
            return denied
        return super().destroy(request, *args, **kwargs)


# ---------------------------------------------------------
# HR CANDIDATE / APPLICATION MANAGEMENT
# ---------------------------------------------------------

def hr_applications_queryset(user):
    return (
        JobApplication.objects
        .filter(job__created_by=user)
        .select_related(
            "applicant",
            "job",
            "resume",
            "screening_result",
            "manual_evaluation",
        )
        .order_by("-applied_at")
    )


class HRJobApplicationsView(HRPermissionMixin, generics.ListAPIView):
    serializer_class = JobApplicationSerializer

    def get_queryset(self):
        return hr_applications_queryset(self.request.user)

    def list(self, request, *args, **kwargs):
        denied = self.check_hr(request)
        if denied:
            return denied
        return super().list(request, *args, **kwargs)


class HRApplicationDetailView(HRPermissionMixin, generics.RetrieveAPIView):
    serializer_class = JobApplicationSerializer
    lookup_field = "pk"

    def get_queryset(self):
        return hr_applications_queryset(self.request.user)

    def retrieve(self, request, *args, **kwargs):
        denied = self.check_hr(request)
        if denied:
            return denied

        response = super().retrieve(request, *args, **kwargs)

        if response.status_code == status.HTTP_200_OK:
            application = self.get_object()
            screening = getattr(application, "screening_result", None)

            response.data["matched_skills"] = (
                screening.matched_skills if screening else []
            )
            response.data["missing_skills"] = (
                screening.missing_skills if screening else []
            )
            response.data["strengths"] = (
                screening.strengths if screening else []
            )
            response.data["weaknesses"] = (
                screening.concerns if screening else []
            )
            response.data["recommendations"] = (
                [screening.recommendation] if screening and screening.recommendation else []
            )
            response.data["ats_score"] = (
                screening.ats_score if screening else 0
            )
            response.data["ai_feedback"] = (
                screening.summary if screening else ""
            )

        return response


class HRApplicationStatusUpdateView(HRPermissionMixin, APIView):

    def patch(self, request, pk):
        denied = self.check_hr(request)
        if denied:
            return denied

        application = get_object_or_404(
            hr_applications_queryset(request.user),
            pk=pk,
        )

        serializer = HRApplicationStatusSerializer(
            application,
            data=request.data,
            partial=True,
        )

        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(
            JobApplicationSerializer(
                application,
                context={"request": request},
            ).data,
            status=status.HTTP_200_OK,
        )


class HRBulkApplicationStatusView(HRPermissionMixin, APIView):

    def patch(self, request):
        denied = self.check_hr(request)
        if denied:
            return denied

        application_ids = request.data.get("application_ids", [])
        new_status = request.data.get("status")

        if not isinstance(application_ids, list) or not application_ids:
            return Response(
                {"detail": "application_ids must be a non-empty list."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        status_serializer = HRApplicationStatusSerializer(
            data={"status": new_status}
        )
        status_serializer.is_valid(raise_exception=True)

        applications = hr_applications_queryset(
            request.user
        ).filter(id__in=application_ids)

        found_ids = set(applications.values_list("id", flat=True))
        requested_ids = set(application_ids)

        if found_ids != requested_ids:
            return Response(
                {
                    "detail": (
                        "One or more applications were not found "
                        "or are not accessible."
                    )
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        updated_count = applications.update(
            stage=new_status,
            updated_at=timezone.now(),
        )

        return Response(
            {
                "message": "Application statuses updated successfully.",
                "updated_count": updated_count,
                "status": new_status,
            },
            status=status.HTTP_200_OK,
        )


# ---------------------------------------------------------
# HR RESUME VIEW / DOWNLOAD
# ---------------------------------------------------------

class HRApplicationResumeView(HRPermissionMixin, APIView):

    def get(self, request, pk):
        denied = self.check_hr(request)
        if denied:
            return denied

        application = get_object_or_404(
            hr_applications_queryset(request.user),
            pk=pk,
        )

        if not application.resume or not application.resume.file:
            return Response(
                {"detail": "No resume is attached to this application."},
                status=status.HTTP_404_NOT_FOUND,
            )

        resume_field = application.resume.file
        file_name = resume_field.name
        storage = resume_field.storage

        try:
            if not storage.exists(file_name):
                return Response(
                    {
                        "detail": (
                            "The resume record exists, but its file is missing "
                            f"from configured storage (stored path: {file_name}). "
                            "Please re-upload the resume."
                        )
                    },
                    status=status.HTTP_404_NOT_FOUND,
                )
        except Exception as exc:
            return Response(
                {"detail": f"Unable to access resume storage: {exc}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        action = request.query_params.get("action", "view").lower()

        if action not in ("view", "download"):
            return Response(
                {"detail": "Action must be either 'view' or 'download'."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        content_type, _ = mimetypes.guess_type(file_name)
        content_type = content_type or "application/octet-stream"

        file_handle = storage.open(file_name, "rb")

        response = FileResponse(
            file_handle,
            content_type=content_type,
        )

        disposition = "inline" if action == "view" else "attachment"
        response["Content-Disposition"] = (
            f'{disposition}; filename="{os.path.basename(file_name)}"'
        )

        return response


# ---------------------------------------------------------
# HR APPLICATION EXPORT
# ---------------------------------------------------------

class HRExportApplicationsView(HRPermissionMixin, APIView):

    def get(self, request):
        denied = self.check_hr(request)
        if denied:
            return denied

        applications = hr_applications_queryset(request.user)

        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = (
            'attachment; filename="recruitment_applications.csv"'
        )

        writer = csv.writer(response)

        writer.writerow([
            "Application ID",
            "Candidate Name",
            "Candidate Email",
            "Job Title",
            "Department",
            "Status",
            "ATS Score",
            "Applied At",
            "Resume",
        ])

        for application in applications:
            employee = application.applicant

            candidate_name = (
                f"{employee.first_name} {employee.last_name}"
            ).strip() or employee.email

            screening = getattr(
                application,
                "screening_result",
                None,
            )

            writer.writerow([
                application.id,
                candidate_name,
                employee.email,
                application.job.title,
                application.job.department,
                application.stage,
                screening.ats_score if screening else "",
                application.applied_at,
                application.resume.file.name
                if application.resume and application.resume.file
                else "",
            ])

        return response


# ---------------------------------------------------------
# EMPLOYEE JOB LISTING
# ---------------------------------------------------------

class EmployeeJobListView(EmployeePermissionMixin, generics.ListAPIView):
    serializer_class = JobPostingSerializer

    def get_queryset(self):
        return JobPosting.objects.filter(
            status="published"
        ).order_by("-created_at")

    def list(self, request, *args, **kwargs):
        denied = self.check_employee(request)
        if denied:
            return denied
        return super().list(request, *args, **kwargs)


# ---------------------------------------------------------
# SHARED AI RESUME SCREENING
# ---------------------------------------------------------

def screen_application(application):
    """
    Run the existing Groq analyzer and persist this application's result.
    """

    resume = application.resume

    if not resume or not resume.file:
        raise ValueError("No resume file is attached to this application.")

    with resume.file.open("rb") as resume_file:
        resume_text = extract_text_from_pdf(resume_file)

    if not resume_text or not str(resume_text).strip():
        raise ValueError(
            "No readable text could be extracted from the PDF resume."
        )

    job = application.job

    job_description = "\n\n".join(
        part for part in [
            f"Job Title: {job.title}",
            f"Department: {job.department}" if job.department else "",
            f"Location: {job.location}" if job.location else "",
            f"Job Type: {job.get_employment_type_display()}",
            (
                f"Experience Required: {job.experience}"
                if job.experience else ""
            ),
            f"Job Description:\n{job.description}",
            f"Requirements:\n{job.requirements}" if job.requirements else "",
        ] if part
    )

    result = analyze_resume(
        resume_text=resume_text,
        job_description=job_description,
    )

    score = max(0, min(100, int(result.get("ats_score", 0))))

    matched_skills = result.get("matched_skills", [])
    strengths = result.get("strengths", [])
    missing_skills = result.get("missing_skills", [])
    weaknesses = result.get("weaknesses", [])
    recommendations = result.get("suggestions", [])

    feedback_parts = [
        f"Resume compatibility score: {score}/100."
    ]

    if matched_skills:
        feedback_parts.append(
            "Matched skills: " + "; ".join(matched_skills)
        )

    if strengths:
        feedback_parts.append(
            "Key strengths: " + "; ".join(strengths)
        )

    if missing_skills:
        feedback_parts.append(
            "Missing skills: " + "; ".join(missing_skills)
        )

    if weaknesses:
        feedback_parts.append(
            "Areas to improve: " + "; ".join(weaknesses)
        )

    if recommendations:
        feedback_parts.append(
            "Recommended actions: " + "; ".join(recommendations)
        )

    ResumeScreeningResult.objects.update_or_create(
        application=application,
        defaults={
            "job_description_snapshot": job_description,
            "ats_score": score,
            "matched_skills": matched_skills,
            "missing_skills": missing_skills,
            "strengths": strengths,
            "concerns": weaknesses,
            "summary": " ".join(feedback_parts),
            "recommendation": "; ".join(recommendations)[:40],
            "model_name": "openai/gpt-oss-20b",
        },
    )

    return application.screening_result


# ---------------------------------------------------------
# HR MANUAL / RE-SCREENING
# ---------------------------------------------------------

class HRApplicationScreeningView(HRPermissionMixin, APIView):
    """
    Allow HR to run or re-run screening for an existing application.
    """

    def post(self, request, pk):
        denied = self.check_hr(request)
        if denied:
            return denied

        application = get_object_or_404(
            hr_applications_queryset(request.user),
            pk=pk,
        )

        try:
            screen_application(application)

        except Exception as exc:
            return Response(
                {"detail": f"Resume screening failed: {exc}"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        application.refresh_from_db()

        data = JobApplicationSerializer(
            application,
            context={"request": request},
        ).data

        data["screening_completed"] = True

        return Response(
            data,
            status=status.HTTP_200_OK,
        )


# ---------------------------------------------------------
# EMPLOYEE APPLY FOR A JOB
# ---------------------------------------------------------

class EmployeeJobApplicationCreateView(EmployeePermissionMixin, APIView):

    def post(self, request):
        denied = self.check_employee(request)
        if denied:
            return denied

        job_id = request.data.get("job")
        resume_id = request.data.get("resume")
        uploaded_file = request.FILES.get("resume_file")
        cover_letter = request.data.get("cover_letter", "")

        # -------------------------------------------------
        # VALIDATE INPUT
        # -------------------------------------------------

        if not job_id:
            return Response(
                {"detail": "Job is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Employee must provide either an existing resume ID
        # OR a newly uploaded PDF, but not both.
        if bool(resume_id) == bool(uploaded_file):
            return Response(
                {
                    "detail": (
                        "Please select an existing resume or upload "
                        "a new PDF resume."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        job = get_object_or_404(
            JobPosting,
            pk=job_id,
            status="published",
        )

        # -------------------------------------------------
        # PREVENT DUPLICATE APPLICATIONS
        # -------------------------------------------------

        if JobApplication.objects.filter(
            job=job,
            applicant=request.user,
        ).exists():
            return Response(
                {"detail": "You have already applied for this job."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        resume = None
        newly_uploaded_resume = False

        # -------------------------------------------------
        # OPTION 1: EXISTING RESUME
        # -------------------------------------------------

        if resume_id:
            resume = get_object_or_404(
                Resume,
                pk=resume_id,
                user=request.user,
            )

        # -------------------------------------------------
        # OPTION 2: UPLOAD NEW PDF
        # -------------------------------------------------

        elif uploaded_file:
            file_name = uploaded_file.name.lower()
            content_type = uploaded_file.content_type

            if not file_name.endswith(".pdf"):
                return Response(
                    {"detail": "Only PDF resumes are allowed."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if content_type and content_type not in (
                "application/pdf",
                "application/octet-stream",
            ):
                return Response(
                    {"detail": "Please upload a valid PDF file."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            # Maximum upload size: 10 MB
            max_file_size = 10 * 1024 * 1024

            if uploaded_file.size > max_file_size:
                return Response(
                    {"detail": "Resume file must be smaller than 10 MB."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            # Basic PDF signature validation.
            file_header = uploaded_file.read(5)
            uploaded_file.seek(0)

            if file_header != b"%PDF-":
                return Response(
                    {"detail": "The uploaded file is not a valid PDF."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            try:
                resume = Resume.objects.create(
                    user=request.user,
                    file=uploaded_file,
                    is_analyzed=False,
                )

                newly_uploaded_resume = True

            except Exception as exc:
                return Response(
                    {
                        "detail": f"Unable to save uploaded resume: {exc}"
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

        # -------------------------------------------------
        # CREATE APPLICATION
        # -------------------------------------------------

        try:
            application = JobApplication.objects.create(
                job=job,
                applicant=request.user,
                resume=resume,
                cover_letter=cover_letter,
            )

        except IntegrityError:
            if newly_uploaded_resume and resume:
                if resume.file:
                    resume.file.delete(save=False)
                resume.delete()

            return Response(
                {"detail": "You have already applied for this job."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        except Exception as exc:
            if newly_uploaded_resume and resume:
                if resume.file:
                    resume.file.delete(save=False)
                resume.delete()

            return Response(
                {"detail": f"Unable to create application: {exc}"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # -------------------------------------------------
        # AUTOMATIC AI RESUME SCREENING
        # -------------------------------------------------

        screening_error = None

        try:
            screen_application(application)

        except Exception as exc:
            print(
                f"AI screening error for application "
                f"{application.id}: {exc}"
            )

            screening_error = (
                "Your application was submitted successfully, but "
                "AI resume screening could not be completed. "
                "HR can retry screening from candidate details."
            )

        # -------------------------------------------------
        # RETURN RESPONSE
        # -------------------------------------------------

        application.refresh_from_db()

        response_data = JobApplicationSerializer(
            application,
            context={"request": request},
        ).data

        response_data["screening_completed"] = screening_error is None

        if screening_error:
            response_data["screening_message"] = screening_error

        return Response(
            response_data,
            status=status.HTTP_201_CREATED,
        )


# ---------------------------------------------------------
# EMPLOYEE APPLICATION HISTORY
# ---------------------------------------------------------

class EmployeeMyApplicationsView(
    EmployeePermissionMixin,
    generics.ListAPIView,
):
    serializer_class = JobApplicationSerializer

    def get_queryset(self):
        return (
            JobApplication.objects
            .filter(applicant=self.request.user)
            .select_related(
                "applicant",
                "job",
                "resume",
                "screening_result",
            )
            .order_by("-applied_at")
        )

    def list(self, request, *args, **kwargs):
        denied = self.check_employee(request)
        if denied:
            return denied
        return super().list(request, *args, **kwargs)

# ---------------------------------------------------------
# HR MANUAL RESUME EVALUATION
# ---------------------------------------------------------

class HRManualResumeEvaluationView(HRPermissionMixin, APIView):
    """
    Create, retrieve, or update a manual resume evaluation.

    GET: Retrieve the saved evaluation for an application.
    POST: Create or update the evaluation for an application.
    """

    SCORE_FIELDS = (
        "technical_skills",
        "relevant_experience",
        "projects",
        "education",
        "communication",
        "overall_suitability",
    )

    TEXT_FIELDS = (
        "strengths",
        "weaknesses",
        "hr_notes",
    )

    RECOMMENDATIONS = {
        "under_review",
        "shortlisted",
        "rejected",
    }

    def get(self, request, pk):
        denied = self.check_hr(request)
        if denied:
            return denied

        application = get_object_or_404(
            hr_applications_queryset(request.user),
            pk=pk,
        )

        try:
            evaluation = application.manual_evaluation
        except ManualResumeEvaluation.DoesNotExist:
            return Response(
                {
                    "exists": False,
                    "application_id": application.id,
                    "message": "No manual evaluation found.",
                },
                status=status.HTTP_200_OK,
            )

        return Response(
            {
                "exists": True,
                "application_id": application.id,
                "technical_skills": evaluation.technical_skills,
                "relevant_experience": evaluation.relevant_experience,
                "projects": evaluation.projects,
                "education": evaluation.education,
                "communication": evaluation.communication,
                "overall_suitability": evaluation.overall_suitability,
                "strengths": evaluation.strengths,
                "weaknesses": evaluation.weaknesses,
                "hr_notes": evaluation.hr_notes,
                "recommendation": evaluation.recommendation,
                "evaluated_by": evaluation.evaluated_by_id,
                "created_at": evaluation.created_at,
                "updated_at": evaluation.updated_at,
            },
            status=status.HTTP_200_OK,
        )

    def post(self, request, pk):
        denied = self.check_hr(request)
        if denied:
            return denied

        application = get_object_or_404(
            hr_applications_queryset(request.user),
            pk=pk,
        )

        data = request.data
        values = {}

        for field in self.SCORE_FIELDS:
            if field not in data:
                return Response(
                    {"detail": f"{field} is required."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            try:
                score = int(data[field])
            except (TypeError, ValueError):
                return Response(
                    {
                        "detail": (
                            f"{field} must be an integer between 0 and 10."
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if not 0 <= score <= 10:
                return Response(
                    {"detail": f"{field} must be between 0 and 10."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            values[field] = score

        recommendation = data.get("recommendation", "under_review")

        if recommendation not in self.RECOMMENDATIONS:
            return Response(
                {"detail": "Invalid recommendation."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        for field in self.TEXT_FIELDS:
            values[field] = str(data.get(field, "") or "")

        with transaction.atomic():
            evaluation, created = (
                ManualResumeEvaluation.objects.update_or_create(
                    application=application,
                    defaults={
                        **values,
                        "recommendation": recommendation,
                        "evaluated_by": request.user,
                    },
                )
            )

            if recommendation in ("shortlisted", "rejected"):
                application.stage = recommendation
                application.save(
                    update_fields=["stage", "updated_at"]
                )

        return Response(
            {
                "message": (
                    "Manual evaluation created successfully."
                    if created
                    else "Manual evaluation updated successfully."
                ),
                "exists": True,
                "application_id": application.id,
                "recommendation": evaluation.recommendation,
                "updated_at": evaluation.updated_at,
            },
            status=(
                status.HTTP_201_CREATED
                if created
                else status.HTTP_200_OK
            ),
        )



# ---------------------------------------------------------
# HR UPLOAD EXTERNAL RESUMES FOR AI SCREENING
# ---------------------------------------------------------

class HRManualResumeUploadView(HRPermissionMixin, APIView):
    """Upload up to 10 external PDF resumes and screen them against one HR job."""

    MAX_FILES = 10
    MAX_FILE_SIZE = 10 * 1024 * 1024

    def get(self, request):
        """List external AI-screened resumes uploaded by this HR user."""
        denied = self.check_hr(request)
        if denied:
            return denied

        queryset = (
            ManualResumeScreening.objects
            .filter(job__created_by=request.user)
            .select_related("job", "uploaded_by")
            .order_by("-created_at")
        )

        job_id = request.query_params.get("job_id")
        if job_id and job_id != "all":
            queryset = queryset.filter(job_id=job_id)

        results = []
        for record in queryset:
            resume_url = None
            if record.resume_file:
                resume_url = request.build_absolute_uri(
                    reverse("hr-ai-manual-resume-file", kwargs={"pk": record.pk})
                )

            results.append({
                "id": record.pk,
                "job": record.job_id,
                "job_title": record.job.title,
                "filename": record.original_filename,
                "original_filename": record.original_filename,
                "candidate_name": os.path.splitext(record.original_filename)[0],
                "candidate_email": "",
                "status": record.status,
                "ats_score": record.ats_score,
                "matched_skills": record.matched_skills or [],
                "missing_skills": record.missing_skills or [],
                "strengths": record.strengths or [],
                "weaknesses": record.weaknesses or [],
                "recommendations": record.recommendations or [],
                "ai_feedback": record.ai_feedback,
                "error_message": record.error_message,
                "resume_url": resume_url,
                "created_at": record.created_at.isoformat() if record.created_at else None,
            })

        return Response({"count": len(results), "results": results})

    def post(self, request):
        denied = self.check_hr(request)
        if denied:
            return denied

        job_id = request.data.get("job_id")
        files = request.FILES.getlist("files")

        if not job_id:
            return Response({"detail": "Select a job before uploading resumes."}, status=status.HTTP_400_BAD_REQUEST)
        job = get_object_or_404(JobPosting, pk=job_id, created_by=request.user)

        if not files:
            return Response({"detail": "Choose at least one PDF resume."}, status=status.HTTP_400_BAD_REQUEST)
        if len(files) > self.MAX_FILES:
            return Response({"detail": f"Upload a maximum of {self.MAX_FILES} resumes at a time."}, status=status.HTTP_400_BAD_REQUEST)

        job_description = "\n\n".join(part for part in [
            f"Job Title: {job.title}",
            f"Department: {job.department}" if job.department else "",
            f"Location: {job.location}" if job.location else "",
            f"Employment Type: {job.get_employment_type_display()}",
            f"Experience Required: {job.experience}" if job.experience else "",
            f"Job Description:\n{job.description}",
            f"Requirements:\n{job.requirements}" if job.requirements else "",
        ] if part)

        results = []
        for uploaded_file in files:
            original_name = os.path.basename(uploaded_file.name)[:255]
            if not original_name.lower().endswith(".pdf"):
                results.append({"filename": original_name, "status": "failed", "error": "Only PDF files are allowed."})
                continue
            if uploaded_file.size > self.MAX_FILE_SIZE:
                results.append({"filename": original_name, "status": "failed", "error": "File exceeds the 10 MB limit."})
                continue
            header = uploaded_file.read(5)
            uploaded_file.seek(0)
            if header != b"%PDF-":
                results.append({"filename": original_name, "status": "failed", "error": "The file is not a valid PDF."})
                continue

            record = ManualResumeScreening.objects.create(
                job=job, uploaded_by=request.user, resume_file=uploaded_file,
                original_filename=original_name, status=ManualResumeScreening.Status.FAILED,
            )
            try:
                with record.resume_file.open("rb") as resume_stream:
                    resume_text = extract_text_from_pdf(resume_stream)
                if not resume_text or not str(resume_text).strip():
                    raise ValueError("No readable text could be extracted from this PDF.")

                ai_result = analyze_resume(
                    resume_text=resume_text, job_description=job_description
                )
                score = max(0, min(100, int(ai_result.get("ats_score", 0))))
                matched = ai_result.get("matched_skills", []) or []
                missing = ai_result.get("missing_skills", []) or []
                strengths = ai_result.get("strengths", []) or []
                weaknesses = ai_result.get("weaknesses", []) or []
                recommendations = ai_result.get("suggestions", []) or []
                feedback = str(ai_result.get("summary") or ai_result.get("feedback") or "")
                if not feedback:
                    feedback = f"Resume compatibility score: {score}/100."

                record.status = ManualResumeScreening.Status.COMPLETED
                record.ats_score = score
                record.matched_skills = matched
                record.missing_skills = missing
                record.strengths = strengths
                record.weaknesses = weaknesses
                record.recommendations = recommendations
                record.ai_feedback = feedback
                record.save(update_fields=[
                    "status", "ats_score", "matched_skills", "missing_skills",
                    "strengths", "weaknesses", "recommendations", "ai_feedback",
                ])
                results.append({
                    "id": record.id, "filename": original_name,
                    "original_filename": original_name,
                    "status": "completed", "ats_score": score,
                    "matched_skills": matched, "missing_skills": missing,
                    "strengths": strengths, "weaknesses": weaknesses,
                    "recommendations": recommendations, "ai_feedback": feedback,
                    "resume_url": request.build_absolute_uri(
                        reverse("hr-ai-manual-resume-file", kwargs={"pk": record.pk})
                    ),
                })
            except Exception as exc:
                record.error_message = str(exc)
                record.save(update_fields=["error_message"])
                results.append({
                    "id": record.id, "filename": original_name,
                    "status": "failed", "error": str(exc),
                })

        completed = sum(1 for item in results if item["status"] == "completed")
        return Response({
            "job_id": job.id, "job_title": job.title,
            "total": len(results), "completed": completed,
            "failed": len(results) - completed, "results": results,
        }, status=status.HTTP_200_OK)


class HRManualResumeScreeningFileView(HRPermissionMixin, APIView):
    """Serve a previously AI-screened external PDF to its owning HR user."""

    def get(self, request, pk):
        denied = self.check_hr(request)
        if denied:
            return denied

        record = get_object_or_404(
            ManualResumeScreening, pk=pk, job__created_by=request.user
        )
        if not record.resume_file or not record.resume_file.storage.exists(record.resume_file.name):
            return Response({"detail": "Resume file not found."}, status=status.HTTP_404_NOT_FOUND)

        response = FileResponse(record.resume_file.open("rb"), content_type="application/pdf")
        response["Content-Disposition"] = f'inline; filename="{os.path.basename(record.original_filename)}"'
        return response


# ---------------------------------------------------------
# EXTERNAL RESUMES FOR HR-ONLY MANUAL EVALUATION (NO AI)
# ---------------------------------------------------------

class HRManualResumeUploadForEvaluationView(HRPermissionMixin, APIView):
    """Upload external PDFs for manual review. This view never calls Groq."""

    MAX_FILES = 10
    MAX_FILE_SIZE = 10 * 1024 * 1024

    def post(self, request):
        denied = self.check_hr(request)
        if denied:
            return denied

        job_id = request.data.get("job_id")
        files = request.FILES.getlist("files")
        if not job_id:
            return Response({"detail": "Select a job before uploading resumes."}, status=status.HTTP_400_BAD_REQUEST)

        job = get_object_or_404(JobPosting, pk=job_id, created_by=request.user)
        if not files:
            return Response({"detail": "Choose at least one PDF resume."}, status=status.HTTP_400_BAD_REQUEST)
        if len(files) > self.MAX_FILES:
            return Response({"detail": "Upload a maximum of 10 resumes at a time."}, status=status.HTTP_400_BAD_REQUEST)

        results = []
        for uploaded_file in files:
            filename = os.path.basename(uploaded_file.name)[:255]
            if not filename.lower().endswith(".pdf"):
                results.append({"filename": filename, "status": "failed", "error": "Only PDF files are allowed."})
                continue
            if uploaded_file.size > self.MAX_FILE_SIZE:
                results.append({"filename": filename, "status": "failed", "error": "File exceeds the 10 MB limit."})
                continue
            header = uploaded_file.read(5)
            uploaded_file.seek(0)
            if header != b"%PDF-":
                results.append({"filename": filename, "status": "failed", "error": "The file is not a valid PDF."})
                continue

            candidate = HRUploadedResume.objects.create(
                job=job, uploaded_by=request.user,
                resume_file=uploaded_file, original_filename=filename,
            )
            results.append({
                "id": candidate.pk,
                "filename": filename,
                "original_filename": filename,
                "candidate_name": candidate.candidate_name or filename.rsplit(".", 1)[0],
                "candidate_email": candidate.candidate_email,
                "status": "uploaded",
                "resume_url": request.build_absolute_uri(
                    reverse("hr-manual-resume-file", kwargs={"pk": candidate.pk})
                ),
            })

        uploaded = sum(1 for item in results if item["status"] == "uploaded")
        return Response({
            "job_id": job.pk, "job_title": job.title,
            "total": len(results), "uploaded": uploaded,
            "failed": len(results) - uploaded,
            "results": results,
            "candidates": results,
        }, status=status.HTTP_201_CREATED)


class HRUploadedResumeFileView(HRPermissionMixin, APIView):
    """Serve uploaded external PDF resumes for HR manual review."""

    def get(self, request, pk):
        denied = self.check_hr(request)
        if denied:
            return denied

        candidate = get_object_or_404(
            HRUploadedResume, pk=pk, job__created_by=request.user
        )
        if not candidate.resume_file or not candidate.resume_file.storage.exists(candidate.resume_file.name):
            return Response({"detail": "Resume file not found."}, status=status.HTTP_404_NOT_FOUND)

        response = FileResponse(candidate.resume_file.open("rb"), content_type="application/pdf")
        response["Content-Disposition"] = f'inline; filename="{os.path.basename(candidate.original_filename)}"'
        return response


class HRUploadedResumeManualEvaluationView(HRPermissionMixin, APIView):
    """Persist scores and notes entered by HR. No AI scoring occurs here."""

    SCORE_FIELDS = (
        "technical_skills", "relevant_experience", "projects",
        "education", "communication", "overall_suitability",
    )
    TEXT_FIELDS = ("strengths", "weaknesses", "hr_notes")
    RECOMMENDATIONS = {"under_review", "shortlisted", "rejected"}

    def get_candidate(self, request, pk):
        return get_object_or_404(
            HRUploadedResume, pk=pk, job__created_by=request.user
        )

    def get(self, request, pk):
        denied = self.check_hr(request)
        if denied:
            return denied
        candidate = self.get_candidate(request, pk)
        return Response({
            "exists": candidate.evaluated_at is not None,
            "id": candidate.pk,
            "candidate_name": candidate.candidate_name,
            "candidate_email": candidate.candidate_email,
            "filename": candidate.original_filename,
            "resume_url": request.build_absolute_uri(
                reverse("hr-manual-resume-file", kwargs={"pk": candidate.pk})
            ),
            **{field: getattr(candidate, field) for field in self.SCORE_FIELDS},
            **{field: getattr(candidate, field) for field in self.TEXT_FIELDS},
            "recommendation": candidate.recommendation,
            "evaluated_at": candidate.evaluated_at,
        })

    def post(self, request, pk):
        denied = self.check_hr(request)
        if denied:
            return denied
        candidate = self.get_candidate(request, pk)
        values = {}

        for field in self.SCORE_FIELDS:
            if field not in request.data:
                return Response({"detail": f"{field} is required."}, status=status.HTTP_400_BAD_REQUEST)
            try:
                score = int(request.data[field])
            except (TypeError, ValueError):
                return Response({"detail": f"{field} must be an integer from 0 to 10."}, status=status.HTTP_400_BAD_REQUEST)
            if not 0 <= score <= 10:
                return Response({"detail": f"{field} must be between 0 and 10."}, status=status.HTTP_400_BAD_REQUEST)
            values[field] = score

        recommendation = request.data.get("recommendation", "under_review")
        if recommendation not in self.RECOMMENDATIONS:
            return Response({"detail": "Invalid recommendation."}, status=status.HTTP_400_BAD_REQUEST)

        for field in self.TEXT_FIELDS:
            values[field] = str(request.data.get(field, "") or "")

        for field, value in values.items():
            setattr(candidate, field, value)

        candidate.candidate_name = str(request.data.get("candidate_name", candidate.candidate_name) or "")
        candidate.candidate_email = str(request.data.get("candidate_email", candidate.candidate_email) or "")
        candidate.recommendation = recommendation
        candidate.evaluated_by = request.user
        candidate.evaluated_at = timezone.now()
        candidate.save()

        return Response({
            "message": "Manual HR evaluation saved successfully.",
            "exists": True,
            "id": candidate.pk,
            "recommendation": candidate.recommendation,
            "evaluated_at": candidate.evaluated_at,
        }, status=status.HTTP_200_OK)
