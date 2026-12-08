from rest_framework import serializers

from .models import CandidateProfile, JobApplication, PrepMilestone


class AnalyzeRequestSerializer(serializers.Serializer):
    """Validates incoming payload for POST /api/analyze/."""

    full_name = serializers.CharField(max_length=150, trim_whitespace=True)
    email = serializers.EmailField()
    target_role = serializers.CharField(max_length=150, trim_whitespace=True)
    resume_text = serializers.CharField(min_length=20, trim_whitespace=True)
    company_name = serializers.CharField(max_length=150, trim_whitespace=True)
    role_title = serializers.CharField(max_length=150, trim_whitespace=True)
    job_description = serializers.CharField(min_length=20, trim_whitespace=True)


class CandidateProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = CandidateProfile
        fields = [
            "id",
            "full_name",
            "email",
            "target_role",
            "resume_text",
            "extracted_skills",
            "created_at",
            "updated_at",
        ]


class PrepMilestoneSerializer(serializers.ModelSerializer):
    class Meta:
        model = PrepMilestone
        fields = [
            "id",
            "day_number",
            "topic",
            "skill_tag",
            "interview_question",
            "model_answer",
            "is_completed",
            "completed_at",
        ]


class JobApplicationSerializer(serializers.ModelSerializer):
    candidate = CandidateProfileSerializer(read_only=True)
    milestones = PrepMilestoneSerializer(many=True, read_only=True)
    completed_milestones_count = serializers.SerializerMethodField()
    total_milestones_count = serializers.SerializerMethodField()

    class Meta:
        model = JobApplication
        fields = [
            "id",
            "candidate",
            "company_name",
            "role_title",
            "job_description",
            "ats_match_score",
            "matched_skills",
            "missing_skills",
            "resume_improvement_tips",
            "status",
            "created_at",
            "completed_milestones_count",
            "total_milestones_count",
            "milestones",
        ]

    def get_completed_milestones_count(self, obj: JobApplication) -> int:
        return sum(1 for m in obj.milestones.all() if m.is_completed)

    def get_total_milestones_count(self, obj: JobApplication) -> int:
        return obj.milestones.count()


class JobApplicationListSerializer(serializers.ModelSerializer):
    candidate_name = serializers.CharField(source="candidate.full_name", read_only=True)
    candidate_email = serializers.EmailField(source="candidate.email", read_only=True)
    completed_milestones_count = serializers.SerializerMethodField()
    total_milestones_count = serializers.SerializerMethodField()

    class Meta:
        model = JobApplication
        fields = [
            "id",
            "candidate_name",
            "candidate_email",
            "company_name",
            "role_title",
            "ats_match_score",
            "matched_skills",
            "missing_skills",
            "status",
            "created_at",
            "completed_milestones_count",
            "total_milestones_count",
        ]

    def get_completed_milestones_count(self, obj: JobApplication) -> int:
        return sum(1 for m in obj.milestones.all() if m.is_completed)

    def get_total_milestones_count(self, obj: JobApplication) -> int:
        return obj.milestones.count()
