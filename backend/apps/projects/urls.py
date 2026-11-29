from django.urls import path
from .views import (
    list_projects,
    project_detail,
    upload_project,
    import_github_project,
    scan_project,
    project_modules,
    dashboard_summary,
    project_report,
    export_project_metrics_csv,
    export_project_ml_features_csv,
)

urlpatterns = [
    path("", list_projects, name="project-list"),
    path("upload/", upload_project, name="project-upload"),
    path("import-github/", import_github_project, name="project-import-github"),
    path("dashboard-summary/", dashboard_summary, name="dashboard-summary"),
    path("<int:pk>/", project_detail, name="project-detail"),
    path("<int:pk>/scan/", scan_project, name="project-scan"),
    path("<int:pk>/modules/", project_modules, name="project-modules"),
    path("<int:pk>/report/", project_report, name="project-report"),
    path("<int:pk>/export-csv/", export_project_metrics_csv, name="project-export-csv"),
    path("<int:pk>/export-ml-csv/", export_project_ml_features_csv, name="project-export-ml-csv"),
]
