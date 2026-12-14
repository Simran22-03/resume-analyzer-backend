from django.db.models import Count
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from recruitment.models import JobApplication
from .models import HRInterview, InterviewQuestion, InterviewEvaluation
from .permissions import IsHR
from .serializers import CandidateApplicationSerializer, HRInterviewSerializer, InterviewQuestionSerializer, InterviewEvaluationSerializer
from .services import generate_interview_questions, send_interview_email
from .serializers import EmployeeHRInterviewSerializer

class HRBaseView(APIView):
    permission_classes = [IsAuthenticated, IsHR]
    def get_interview(self, request, pk):
        return get_object_or_404(HRInterview.objects.select_related("application__applicant", "application__job", "created_by").prefetch_related("questions"), pk=pk, created_by=request.user)

class CandidateApplicationsView(HRBaseView):
    def get(self, request):
        qs = JobApplication.objects.filter(job__created_by=request.user).select_related("applicant", "job").exclude(stage__in=[JobApplication.Stage.REJECTED, JobApplication.Stage.SELECTED]).order_by("-applied_at")
        return Response(CandidateApplicationSerializer(qs, many=True).data)

class InterviewListCreateView(HRBaseView):
    def get(self, request):
        qs = HRInterview.objects.filter(created_by=request.user).select_related("application__applicant", "application__job").prefetch_related("questions", "evaluation")
        if request.query_params.get("status"):
            qs = qs.filter(status=request.query_params["status"])
        if request.query_params.get("application"):
            qs = qs.filter(application_id=request.query_params["application"])
        return Response(HRInterviewSerializer(qs, many=True, context={"request": request}).data)
    def post(self, request):
        serializer = HRInterviewSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        interview = serializer.save(created_by=request.user)
        # Keep recruitment pipeline in sync without replacing an already final decision.
        application = interview.application
        if application.stage in [JobApplication.Stage.APPLIED, JobApplication.Stage.UNDER_REVIEW, JobApplication.Stage.SHORTLISTED]:
            application.stage = JobApplication.Stage.INTERVIEW
            application.save(update_fields=["stage", "updated_at"])
        return Response(HRInterviewSerializer(interview, context={"request": request}).data, status=status.HTTP_201_CREATED)

class InterviewDetailView(HRBaseView):
    def get(self, request, pk):
        return Response(HRInterviewSerializer(self.get_interview(request, pk), context={"request": request}).data)
    def patch(self, request, pk):
        interview = self.get_interview(request, pk)
        serializer = HRInterviewSerializer(interview, data=request.data, partial=True, context={"request": request})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)
    def delete(self, request, pk):
        self.get_interview(request, pk).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

class InterviewDashboardView(HRBaseView):
    def get(self, request):
        qs = HRInterview.objects.filter(created_by=request.user)
        today = timezone.localdate()
        return Response({"total": qs.count(), "scheduled": qs.filter(status=HRInterview.Status.SCHEDULED).count(), "completed": qs.filter(status=HRInterview.Status.COMPLETED).count(), "cancelled": qs.filter(status=HRInterview.Status.CANCELLED).count(), "upcoming": qs.filter(status=HRInterview.Status.SCHEDULED, scheduled_at__date__gte=today).count(), "recent": HRInterviewSerializer(qs.select_related("application__applicant", "application__job").prefetch_related("questions", "evaluation")[:8], many=True, context={"request": request}).data})

class InterviewQuestionListCreateView(HRBaseView):
    def get(self, request, pk):
        interview = self.get_interview(request, pk)
        return Response(InterviewQuestionSerializer(interview.questions.all(), many=True).data)
    def post(self, request, pk):
        interview = self.get_interview(request, pk)
        serializer = InterviewQuestionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        question = serializer.save(interview=interview, source=InterviewQuestion.Source.HR)
        return Response(InterviewQuestionSerializer(question).data, status=status.HTTP_201_CREATED)

class InterviewQuestionDetailView(HRBaseView):
    def patch(self, request, pk, question_id):
        question = get_object_or_404(InterviewQuestion, pk=question_id, interview__pk=pk, interview__created_by=request.user)
        serializer = InterviewQuestionSerializer(question, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)
    def delete(self, request, pk, question_id):
        question = get_object_or_404(InterviewQuestion, pk=question_id, interview__pk=pk, interview__created_by=request.user)
        question.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

class GenerateQuestionsView(HRBaseView):
    def post(self, request, pk):
        interview = self.get_interview(request, pk)
        try:
            generated = generate_interview_questions(interview, request.data.get("count", 10))
        except Exception as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        start = interview.questions.count()
        created = [InterviewQuestion.objects.create(interview=interview, question_text=item["question_text"], category=item["category"], source=InterviewQuestion.Source.AI, sort_order=start+i+1) for i, item in enumerate(generated)]
        return Response({"count": len(created), "questions": InterviewQuestionSerializer(created, many=True).data}, status=status.HTTP_201_CREATED)

class InterviewEvaluationView(HRBaseView):
    def get(self, request, pk):
        interview = self.get_interview(request, pk)
        try: evaluation = interview.evaluation
        except InterviewEvaluation.DoesNotExist: return Response({})
        return Response(InterviewEvaluationSerializer(evaluation).data)
    def put(self, request, pk):
        interview = self.get_interview(request, pk)
        try: evaluation = interview.evaluation
        except InterviewEvaluation.DoesNotExist: evaluation = None
        serializer = InterviewEvaluationSerializer(evaluation, data=request.data)
        serializer.is_valid(raise_exception=True)
        evaluation = serializer.save(interview=interview, evaluated_by=request.user)
        if interview.status != HRInterview.Status.CANCELLED:
            interview.status = HRInterview.Status.COMPLETED
            interview.decision = request.data.get("decision", interview.decision)
            interview.save(update_fields=["status", "decision", "updated_at"])
        return Response(InterviewEvaluationSerializer(evaluation).data)

class InterviewDecisionView(HRBaseView):
    def patch(self, request, pk):
        interview = self.get_interview(request, pk)
        decision = request.data.get("decision")
        allowed = [choice[0] for choice in HRInterview.Decision.choices]
        if decision not in allowed: return Response({"decision": "Invalid decision."}, status=400)
        interview.decision = decision
        interview.save(update_fields=["decision", "updated_at"])
        application = interview.application
        if decision == HRInterview.Decision.SELECTED: application.stage = JobApplication.Stage.SELECTED
        elif decision == HRInterview.Decision.REJECTED: application.stage = JobApplication.Stage.REJECTED
        elif decision == HRInterview.Decision.NEXT_ROUND: application.stage = JobApplication.Stage.INTERVIEW
        application.save(update_fields=["stage", "updated_at"])
        return Response(HRInterviewSerializer(interview, context={"request": request}).data)

class InterviewEmailView(HRBaseView):
    def post(self, request, pk):
        interview = self.get_interview(request, pk)
        reminder = bool(request.data.get("reminder", False))
        try:
            send_interview_email(interview, reminder=reminder)
        except Exception as exc:
            return Response({"detail": f"Email could not be sent: {exc}"}, status=502)
        now = timezone.now()
        if reminder: interview.reminder_sent_at = now
        else: interview.invitation_sent_at = now
        interview.save(update_fields=["reminder_sent_at" if reminder else "invitation_sent_at", "updated_at"])
        return Response({"detail": "Reminder sent successfully." if reminder else "Interview invitation sent successfully."})
    
class EmployeeMyInterviewsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """
        Return interviews belonging only to the logged-in employee.
        """

        interviews = (
            HRInterview.objects
            .filter(application__applicant=request.user)
            .select_related(
                "application",
                "application__job",
            )
            .prefetch_related("evaluation")
            .order_by("scheduled_at", "round_number")
        )

        serializer = EmployeeHRInterviewSerializer(
            interviews,
            many=True
        )

        return Response(serializer.data)

