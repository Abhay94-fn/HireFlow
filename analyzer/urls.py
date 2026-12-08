from django.urls import path

from .views import (
    AnalyzeApplicationView,
    JobApplicationDetailView,
    JobApplicationListView,
    ToggleMilestoneView,
    index_view,
)

app_name = "analyzer"

urlpatterns = [
    path("", index_view, name="index"),
    path("api/analyze/", AnalyzeApplicationView.as_view(), name="analyze"),
    path("api/applications/", JobApplicationListView.as_view(), name="application-list"),
    path(
        "api/applications/<int:pk>/",
        JobApplicationDetailView.as_view(),
        name="application-detail",
    ),
    path(
        "api/milestones/<int:pk>/toggle/",
        ToggleMilestoneView.as_view(),
        name="milestone-toggle",
    ),
]
