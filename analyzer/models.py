from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class CandidateProfile(models.Model):
    """Stores a candidate's resume details and normalized technical skills."""

    full_name = models.CharField(max_length=150)
    email = models.EmailField(unique=True)
    target_role = models.CharField(max_length=150)
    resume_text = models.TextField()
    extracted_skills = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self) -> str:
        return f"{self.full_name} ({self.email})"


class JobApplication(models.Model):
    """Stores an analyzed job application, ATS score, skill gaps, and resume tips."""

    candidate = models.ForeignKey(
        CandidateProfile,
        on_delete=models.CASCADE,
        related_name="applications",
    )
    company_name = models.CharField(max_length=150)
    role_title = models.CharField(max_length=150)
    job_description = models.TextField()
    ats_match_score = models.IntegerField(
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    matched_skills = models.JSONField(default=list, blank=True)
    missing_skills = models.JSONField(default=list, blank=True)
    resume_improvement_tips = models.JSONField(default=list, blank=True)
    status = models.CharField(max_length=40, default="ANALYZED")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.candidate.full_name} - {self.company_name} ({self.role_title})"


class PrepMilestone(models.Model):
    """Represents a single day in the 5-day interview preparation roadmap."""

    application = models.ForeignKey(
        JobApplication,
        on_delete=models.CASCADE,
        related_name="milestones",
    )
    day_number = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(30)],
    )
    topic = models.CharField(max_length=200)
    skill_tag = models.CharField(max_length=100)
    interview_question = models.TextField()
    model_answer = models.TextField()
    is_completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["day_number", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["application", "day_number"],
                name="unique_milestone_day_per_application",
            )
        ]

    def __str__(self) -> str:
        return f"Day {self.day_number}: {self.topic} ({self.skill_tag})"
