from django.contrib import admin

from .models import CandidateProfile, JobApplication, PrepMilestone


@admin.register(CandidateProfile)
class CandidateProfileAdmin(admin.ModelAdmin):
    list_display = ("full_name", "email", "target_role", "updated_at")
    search_fields = ("full_name", "email", "target_role")
    readonly_fields = ("created_at", "updated_at")


class PrepMilestoneInline(admin.TabularInline):
    model = PrepMilestone
    extra = 0
    readonly_fields = ("completed_at",)


@admin.register(JobApplication)
class JobApplicationAdmin(admin.ModelAdmin):
    list_display = (
        "company_name",
        "role_title",
        "candidate",
        "ats_match_score",
        "status",
        "created_at",
    )
    list_filter = ("status", "created_at")
    search_fields = ("company_name", "role_title", "candidate__full_name", "candidate__email")
    readonly_fields = ("created_at",)
    inlines = [PrepMilestoneInline]


@admin.register(PrepMilestone)
class PrepMilestoneAdmin(admin.ModelAdmin):
    list_display = ("application", "day_number", "topic", "skill_tag", "is_completed")
    list_filter = ("is_completed", "day_number")
    search_fields = ("topic", "skill_tag", "application__company_name")
