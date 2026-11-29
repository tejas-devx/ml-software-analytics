import logging
import os
from pathlib import Path
from django.conf import settings
from django.db import transaction
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view, parser_classes
from rest_framework.exceptions import ValidationError
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response

from .models import AnalysisRun, Project
from .serializers import ProjectSerializer
from .services import (
    download_github_archive,
    parse_and_validate_github_url,
    safe_delete_project_dir,
    validate_and_extract_project_zip,
)

logger = logging.getLogger(__name__)


@api_view(["POST"])
@parser_classes([MultiPartParser, FormParser])
def upload_project(request):
    """Upload and safely unpack a project ZIP archive, detect primary language,
    and register a new project and initial analysis run.
    """
    if "file" not in request.FILES:
        return Response(
            {"error": "Please provide a project ZIP file in the 'file' field."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    uploaded_file = request.FILES["file"]
    raw_name = request.data.get("name", "").strip()
    project_name = raw_name if raw_name else Path(uploaded_file.name).stem

    if not project_name:
        project_name = "Untitled Project"

    start_time = timezone.now()
    project = None

    try:
        with transaction.atomic():
            project = Project.objects.create(
                name=project_name,
                source_type=Project.SourceType.ZIP,
                source_reference="",
                primary_language=None,
            )

            destination_dir = Path(settings.PROJECT_STORAGE_DIR) / str(project.id) / "source"

            # Validate and unpack archive defensively
            stats = validate_and_extract_project_zip(uploaded_file, destination_dir)

            primary_lang = stats["primary_language"]
            project.primary_language = primary_lang
            project.source_reference = f"projects/{project.id}/source"
            project.save(update_fields=["primary_language", "source_reference"])

            # Non-Java/non-Python projects do not have an initial analysis scan.

    except ValidationError as exc:
        if project and project.id:
            safe_delete_project_dir(project.id)
        # DRF ValidationError message extraction
        detail = exc.detail
        error_msg = detail[0] if isinstance(detail, list) else str(detail)
        return Response({"error": error_msg}, status=status.HTTP_400_BAD_REQUEST)

    except Exception as exc:
        logger.exception("Project upload and extraction failed")
        if project and project.id:
            safe_delete_project_dir(project.id)
        return Response(
            {"error": f"Failed to unpack project archive: {str(exc)}"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    # Automatically scan codebase for supported languages
    if project.primary_language in (Project.Language.JAVA, Project.Language.PYTHON):
        from apps.metrics.services import scan_project_codebase
        try:
            scan_project_codebase(project)
        except Exception as exc:
            logger.error("Auto-scan failed after upload for project %s: %s", project.id, exc)

    project.refresh_from_db()
    serializer = ProjectSerializer(project)
    return Response(serializer.data, status=status.HTTP_201_CREATED)


@api_view(["POST"])
def import_github_project(request):
    """Import a public GitHub repository via URL, download archive safely,
    detect primary language, register Project and initial AnalysisRun, and auto-scan.
    """
    payload = request.data
    if isinstance(payload, str):
        try:
            import json
            payload = json.loads(payload)
        except Exception:
            payload = {}

    if not isinstance(payload, dict):
        return Response(
            {"error": "Invalid JSON payload. Expected an object with a 'url' field."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    raw_url = payload.get("url", "")
    if not isinstance(raw_url, str) or not raw_url.strip():
        return Response(
            {"error": "Please provide a valid public GitHub repository URL in the 'url' field."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    branch = payload.get("branch", "")
    if isinstance(branch, str):
        branch = branch.strip() or None
    else:
        branch = None

    custom_name = payload.get("name", "")
    if isinstance(custom_name, str):
        custom_name = custom_name.strip()
    else:
        custom_name = ""

    try:
        validated_repo = parse_and_validate_github_url(raw_url, branch=branch)
    except ValidationError as exc:
        detail = exc.detail
        msg = detail[0] if isinstance(detail, list) else str(detail)
        return Response({"error": msg}, status=status.HTTP_400_BAD_REQUEST)

    owner = validated_repo["owner"]
    repo = validated_repo["repo"]
    resolved_branch = validated_repo["branch"]
    project_name = custom_name if custom_name else repo

    # Download archive safely
    temp_zip_path = None
    try:
        temp_zip_path, snapshot_filename = download_github_archive(
            owner, repo, branch=resolved_branch
        )
    except ValidationError as exc:
        detail = exc.detail
        msg = detail[0] if isinstance(detail, list) else str(detail)
        return Response({"error": msg}, status=status.HTTP_400_BAD_REQUEST)
    except Exception as exc:
        logger.exception("GitHub archive download failed")
        return Response(
            {"error": f"Failed to download repository from GitHub: {str(exc)}"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    start_time = timezone.now()
    project = None

    source_ref = validated_repo["canonical_url"]
    if resolved_branch:
        source_ref += f" (branch: {resolved_branch})"

    try:
        with transaction.atomic():
            project = Project.objects.create(
                name=project_name,
                source_type=Project.SourceType.GITHUB,
                source_reference=source_ref,
                primary_language=None,
            )

            destination_dir = Path(settings.PROJECT_STORAGE_DIR) / str(project.id) / "source"

            # Safely unpack with root directory unnesting
            with open(temp_zip_path, "rb") as archive_file:
                stats = validate_and_extract_project_zip(
                    archive_file, destination_dir, strip_single_root_dir=True
                )

            primary_lang = stats["primary_language"]
            project.primary_language = primary_lang
            project.save(update_fields=["primary_language"])

            # Non-Java/non-Python projects do not have an initial analysis scan.

    except ValidationError as exc:
        if project and project.id:
            safe_delete_project_dir(project.id)
        detail = exc.detail
        msg = detail[0] if isinstance(detail, list) else str(detail)
        return Response({"error": msg}, status=status.HTTP_400_BAD_REQUEST)
    except Exception as exc:
        logger.exception("GitHub project registration and extraction failed")
        if project and project.id:
            safe_delete_project_dir(project.id)
        return Response(
            {"error": f"Failed to process imported repository: {str(exc)}"},
            status=status.HTTP_400_BAD_REQUEST,
        )
    finally:
        # Clean up temporary downloaded zip file
        if temp_zip_path and os.path.exists(temp_zip_path):
            try:
                os.remove(temp_zip_path)
            except OSError:
                pass

    # Automatically scan codebase for supported languages
    if project.primary_language in (Project.Language.JAVA, Project.Language.PYTHON):
        from apps.metrics.services import scan_project_codebase
        try:
            scan_project_codebase(project)
        except Exception as exc:
            logger.error("Auto-scan failed after GitHub import for project %s: %s", project.id, exc)

    project.refresh_from_db()
    serializer = ProjectSerializer(project)
    return Response(serializer.data, status=status.HTTP_201_CREATED)


@api_view(["GET"])
def list_projects(request):
    """List all registered projects in reverse chronological order."""
    projects = Project.objects.all().order_by("-created_at")
    serializer = ProjectSerializer(projects, many=True)
    return Response(serializer.data, status=status.HTTP_200_OK)


@api_view(["GET", "DELETE"])
def project_detail(request, pk):
    """Retrieve full project details or safely delete a project and its files."""
    try:
        project = Project.objects.get(pk=pk)
    except Project.DoesNotExist:
        return Response(
            {"error": f"Project with ID {pk} does not exist."},
            status=status.HTTP_404_NOT_FOUND,
        )

    if request.method == "GET":
        serializer = ProjectSerializer(project)
        return Response(serializer.data, status=status.HTTP_200_OK)

    elif request.method == "DELETE":
        project_name = project.name
        project_id = project.id

        # Delete database record (cascades to runs, modules, and metrics)
        project.delete()

        # Safely remove extracted files
        safe_delete_project_dir(project_id)

        return Response(
            {"message": f"Project '{project_name}' and all associated files were permanently deleted."},
            status=status.HTTP_200_OK,
        )


@api_view(["POST"])
def scan_project(request, pk):
    """Initiate AST code scanning and metric extraction for a project."""
    try:
        project = Project.objects.get(pk=pk)
    except Project.DoesNotExist:
        return Response(
            {"error": f"Project with ID {pk} does not exist."},
            status=status.HTTP_404_NOT_FOUND,
        )

    from apps.metrics.services import scan_project_codebase

    try:
        result = scan_project_codebase(project)
        return Response(result, status=status.HTTP_200_OK)
    except ValidationError as exc:
        detail = exc.detail
        msg = detail[0] if isinstance(detail, list) else str(detail)
        return Response({"error": msg}, status=status.HTTP_400_BAD_REQUEST)
    except Exception as exc:
        logger.exception("Project scan failed")
        return Response(
            {"error": f"Scanning failed: {str(exc)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )


@api_view(["GET"])
def project_modules(request, pk):
    """Retrieve extracted classes/modules and metrics for a project's latest completed run."""
    try:
        project = Project.objects.get(pk=pk)
    except Project.DoesNotExist:
        return Response(
            {"error": f"Project with ID {pk} does not exist."},
            status=status.HTTP_404_NOT_FOUND,
        )

    from apps.metrics.models import SoftwareModule
    from apps.metrics.serializers import SoftwareModuleSerializer

    latest_run = (
        project.analysis_runs.filter(status=AnalysisRun.Status.COMPLETED)
        .order_by("-completed_at", "-id")
        .first()
    )

    if not latest_run:
        return Response({
            "project_id": project.id,
            "project_name": project.name,
            "status": "unscanned",
            "message": "This project has not been scanned yet. Initiate a scan to extract metrics.",
            "count": 0,
            "results": [],
        }, status=status.HTTP_200_OK)

    modules_qs = latest_run.software_modules.prefetch_related("metrics").all()

    # Search filter
    search_query = request.query_params.get("search", "").strip()
    if search_query:
        modules_qs = modules_qs.filter(module_path__icontains=search_query)

    # Type filter
    module_type = request.query_params.get("type", "").strip()
    if module_type:
        modules_qs = modules_qs.filter(module_type=module_type)

    total_count = modules_qs.count()

    # Serialization
    serialized_modules = SoftwareModuleSerializer(modules_qs, many=True).data

    # Sorting
    sort_by = request.query_params.get("sort", "name_asc")
    if sort_by == "name_asc":
        serialized_modules.sort(key=lambda m: m["module_path"])
    elif sort_by == "name_desc":
        serialized_modules.sort(key=lambda m: m["module_path"], reverse=True)
    elif sort_by == "loc_desc":
        serialized_modules.sort(
            key=lambda m: m["metrics"].get("loc", m["metrics"].get("python_loc", 0)),
            reverse=True,
        )
    elif sort_by == "loc_asc":
        serialized_modules.sort(
            key=lambda m: m["metrics"].get("loc", m["metrics"].get("python_loc", 0)),
        )
    elif sort_by == "cc_desc":
        serialized_modules.sort(
            key=lambda m: m["metrics"].get("max_cc", m["metrics"].get("python_max_cc", 0)),
            reverse=True,
        )

    # Pagination
    try:
        page = max(1, int(request.query_params.get("page", 1)))
        page_size = min(100, max(1, int(request.query_params.get("page_size", 25))))
    except ValueError:
        page = 1
        page_size = 25

    total_pages = max(1, (total_count + page_size - 1) // page_size) if total_count > 0 else 1
    start_idx = (page - 1) * page_size
    paginated_results = serialized_modules[start_idx : start_idx + page_size]

    # Calculate summary averages across all modules in this run
    loc_vals = [
        m["metrics"].get("loc", m["metrics"].get("python_loc", 0))
        for m in serialized_modules
    ]
    cc_vals = [
        m["metrics"].get("max_cc", m["metrics"].get("python_max_cc", 0))
        for m in serialized_modules
    ]

    has_predictions = any(m.get("risk_score") is not None for m in serialized_modules)

    summary = {
        "total_modules": total_count,
        "total_loc": sum(loc_vals),
        "avg_cc": round(sum(cc_vals) / len(cc_vals), 2) if cc_vals else 0.0,
        "max_cc": max(cc_vals) if cc_vals else 0.0,
        "has_defect_predictions": has_predictions,
    }

    if has_predictions:
        high_risk_count = sum(1 for m in serialized_modules if m.get("risk_class") == "high_risk")
        summary["high_risk_count"] = high_risk_count
        summary["low_risk_count"] = total_count - high_risk_count
        summary["high_risk_percentage"] = (
            round((high_risk_count / total_count) * 100, 1) if total_count > 0 else 0.0
        )
        compat_notice = (
            "Experimental Defect Risk Prediction: Module-level defect risk estimates generated using the "
            "18-feature CatBoost model (decision threshold: 0.1151). Structural metrics are preserved."
        )
    elif project.primary_language == "java":
        compat_notice = (
            "Raw AST Structural Metrics — Defect risk predictions require compilable bytecode with all 18 CK metrics. "
            "Uncompiled source code was analyzed for AST structural metrics only."
        )
    else:
        compat_notice = "Python Code Metrics — Structural code quality analytics only. Java defect prediction model will not be applied."

    warnings_list = [w for w in (latest_run.error_message or "").split("\n") if w.strip()]

    return Response({
        "project_id": project.id,
        "project_name": project.name,
        "analysis_run_id": latest_run.id,
        "status": latest_run.status,
        "primary_language": project.primary_language,
        "count": total_count,
        "page": page,
        "total_pages": total_pages,
        "page_size": page_size,
        "summary": summary,
        "warnings": warnings_list,
        "compatibility_notice": compat_notice,
        "results": paginated_results,
    }, status=status.HTTP_200_OK)


@api_view(["GET"])
def dashboard_summary(request):
    """Retrieve high-level portfolio KPIs, latest codebase metrics, and recent scans."""
    from .services import get_dashboard_summary_data

    try:
        data = get_dashboard_summary_data()
        return Response(data, status=status.HTTP_200_OK)
    except Exception as exc:
        logger.exception("Failed to generate dashboard summary")
        return Response(
            {"error": f"Failed to generate dashboard summary: {str(exc)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )


@api_view(["GET"])
def project_report(request, pk):
    """Retrieve comprehensive project audit report including structural metrics,
    complexity distribution, high-complexity modules, and scientific limitations.
    """
    try:
        project = Project.objects.get(pk=pk)
    except Project.DoesNotExist:
        return Response(
            {"error": f"Project with ID {pk} does not exist."},
            status=status.HTTP_404_NOT_FOUND,
        )

    from .services import get_project_report_data

    try:
        data = get_project_report_data(project)
        return Response(data, status=status.HTTP_200_OK)
    except Exception as exc:
        logger.exception("Failed to generate project report for project %s", pk)
        return Response(
            {"error": f"Failed to generate project report: {str(exc)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )


@api_view(["GET"])
def export_project_metrics_csv(request, pk):
    """Export standard RFC-4180 CSV containing all software modules and extracted metrics
    for the project's latest completed analysis run, with meaningful Content-Disposition filename.
    """
    try:
        project = Project.objects.get(pk=pk)
    except Project.DoesNotExist:
        return Response(
            {"error": f"Project with ID {pk} does not exist."},
            status=status.HTTP_404_NOT_FOUND,
        )

    from django.http import HttpResponse
    from .services import generate_project_metrics_csv

    try:
        csv_content, filename = generate_project_metrics_csv(project)
        response = HttpResponse(csv_content, content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        response["Access-Control-Expose-Headers"] = "Content-Disposition"
        return response
    except ValidationError as exc:
        detail = exc.detail
        msg = detail[0] if isinstance(detail, list) else str(detail)
        return Response({"error": msg}, status=status.HTTP_400_BAD_REQUEST)
    except Exception as exc:
        logger.exception("Failed to export project metrics CSV for project %s", pk)
        return Response(
            {"error": f"Failed to export metrics CSV: {str(exc)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )


@api_view(["GET"])
def export_project_ml_features_csv(request, pk):
    """Export standard RFC-4180 CSV containing the exact 18 object-oriented CKJM metrics
    and CatBoost defect predictions for modules in the project's latest completed analysis run.
    Compatible with the CSV Analysis workflow.
    """
    try:
        project = Project.objects.get(pk=pk)
    except Project.DoesNotExist:
        return Response(
            {"error": f"Project with ID {pk} does not exist."},
            status=status.HTTP_404_NOT_FOUND,
        )

    from django.http import HttpResponse
    from .services import generate_project_ml_features_csv

    try:
        csv_content, filename = generate_project_ml_features_csv(project)
        response = HttpResponse(csv_content, content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        response["Access-Control-Expose-Headers"] = "Content-Disposition"
        return response
    except ValidationError as exc:
        detail = exc.detail
        msg = detail[0] if isinstance(detail, list) else str(detail)
        return Response({"error": msg}, status=status.HTTP_400_BAD_REQUEST)
    except Exception as exc:
        logger.exception("Failed to export ML features CSV for project %s", pk)
        return Response(
            {"error": f"Failed to export ML features CSV: {str(exc)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

