from django.db import transaction
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .agents.tools import extract_tech_keywords
from .models import CandidateProfile, JobApplication, PrepMilestone
from .serializers import (
    AnalyzeRequestSerializer,
    JobApplicationListSerializer,
    JobApplicationSerializer,
    PrepMilestoneSerializer,
)
from .services import (
    MissingGeminiAPIKeyError,
    PipelineExecutionError,
    run_hireflow_pipeline,
)


def index_view(request):
    """Serve the HireFlow AI single-page dashboard."""
    return render(request, "index.html")


class AnalyzeApplicationView(APIView):
    """Upsert candidate profile, run multi-agent ADK pipeline, and persist results."""

    def post(self, request):
        serializer = AnalyzeRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                {"error": "Invalid input payload.", "details": serializer.errors},
                status=status.HTTP_400_BAD_REQUEST,
            )

        data = serializer.validated_data
        resume_skills = extract_tech_keywords(data["resume_text"]).get("skills", [])

        try:
            pipeline_result = run_hireflow_pipeline(
                full_name=data["full_name"],
                target_role=data["target_role"],
                resume_text=data["resume_text"],
                company_name=data["company_name"],
                role_title=data["role_title"],
                job_description=data["job_description"],
            )
        except MissingGeminiAPIKeyError as exc:
            return Response(
                {"error": str(exc), "code": "MISSING_GEMINI_API_KEY"},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        except PipelineExecutionError as exc:
            return Response(
                {"error": str(exc), "code": "PIPELINE_EXECUTION_ERROR"},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        gap_analysis = pipeline_result["gap_analysis"]
        milestones_data = pipeline_result["milestones"]

        with transaction.atomic():
            candidate, _ = CandidateProfile.objects.update_or_create(
                email=data["email"].strip().lower(),
                defaults={
                    "full_name": data["full_name"],
                    "target_role": data["target_role"],
                    "resume_text": data["resume_text"],
                    "extracted_skills": resume_skills,
                },
            )

            application = JobApplication.objects.create(
                candidate=candidate,
                company_name=data["company_name"],
                role_title=data["role_title"],
                job_description=data["job_description"],
                ats_match_score=gap_analysis["ats_match_score"],
                matched_skills=gap_analysis["matched_skills"],
                missing_skills=gap_analysis["missing_skills"],
                resume_improvement_tips=gap_analysis["resume_improvement_tips"],
                status="ANALYZED",
            )

            milestone_objects = [
                PrepMilestone(
                    application=application,
                    day_number=item["day_number"],
                    topic=item["topic"],
                    skill_tag=item["skill_tag"],
                    interview_question=item["interview_question"],
                    model_answer=item["model_answer"],
                )
                for item in milestones_data
            ]
            PrepMilestone.objects.bulk_create(milestone_objects)

        application = JobApplication.objects.select_related("candidate").prefetch_related(
            "milestones"
        ).get(pk=application.pk)
        return Response(
            JobApplicationSerializer(application).data,
            status=status.HTTP_201_CREATED,
        )


class JobApplicationListView(APIView):
    """List past analyzed job applications."""

    def get(self, request):
        applications = (
            JobApplication.objects.select_related("candidate")
            .prefetch_related("milestones")
            .order_by("-created_at")
        )
        serializer = JobApplicationListSerializer(applications, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class JobApplicationDetailView(APIView):
    """Retrieve a single analyzed job application with its 5-day milestones."""

    def get(self, request, pk: int):
        application = get_object_or_404(
            JobApplication.objects.select_related("candidate").prefetch_related("milestones"),
            pk=pk,
        )
        serializer = JobApplicationSerializer(application)
        return Response(serializer.data, status=status.HTTP_200_OK)


class ToggleMilestoneView(APIView):
    """Toggle completion status of a preparation milestone."""

    def patch(self, request, pk: int):
        milestone = get_object_or_404(PrepMilestone, pk=pk)
        milestone.is_completed = not milestone.is_completed
        milestone.completed_at = timezone.now() if milestone.is_completed else None
        milestone.save(update_fields=["is_completed", "completed_at"])

        completed_count = milestone.application.milestones.filter(is_completed=True).count()
        total_count = milestone.application.milestones.count()

        return Response(
            {
                "milestone": PrepMilestoneSerializer(milestone).data,
                "completed_milestones_count": completed_count,
                "total_milestones_count": total_count,
            },
            status=status.HTTP_200_OK,
        )
