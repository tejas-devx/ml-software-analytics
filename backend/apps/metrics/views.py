import io
import logging
import pandas as pd

from rest_framework.decorators import api_view, parser_classes
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from rest_framework.response import Response
from rest_framework import status

from ml.prediction_service import (
    predict_defect,
    predict_defect_batch,
    InvalidMetricsError,
)

logger = logging.getLogger(__name__)

MAX_CSV_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB limit


@api_view(["POST"])
def predict_module(request):
    try:
        result = predict_defect(request.data)

    except InvalidMetricsError as exc:
        return Response(
            {"error": str(exc)},
            status=status.HTTP_400_BAD_REQUEST,
        )

    except FileNotFoundError:
        return Response(
            {"error": "The trained prediction model is unavailable."},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    except Exception:
        logger.exception("Prediction failed")
        return Response(
            {"error": "The prediction model failed to run."},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    return Response(result, status=status.HTTP_200_OK)


@api_view(["POST"])
@parser_classes([MultiPartParser, FormParser, JSONParser])
def predict_batch(request):
    """Batch prediction endpoint accepting either a CSV file upload ('file')
    or a JSON body with a list of module records ('modules' or array).
    """
    filename = None
    df = None

    if "file" in request.FILES:
        uploaded_file = request.FILES["file"]
        if uploaded_file.size > MAX_CSV_SIZE_BYTES:
            return Response(
                {"error": "Uploaded file exceeds the maximum allowed size of 10MB."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        filename = uploaded_file.name
        try:
            df = pd.read_csv(uploaded_file)
        except Exception as exc:
            return Response(
                {"error": f"Failed to parse CSV file: {str(exc)}"},
                status=status.HTTP_400_BAD_REQUEST,
            )
    elif isinstance(request.data, dict) and "modules" in request.data:
        modules = request.data["modules"]
        if not isinstance(modules, list) or len(modules) == 0:
            return Response(
                {"error": "'modules' must be a non-empty list of metric objects."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        df = pd.DataFrame(modules)
    elif isinstance(request.data, list):
        if len(request.data) == 0:
            return Response(
                {"error": "Module list cannot be empty."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        df = pd.DataFrame(request.data)
    else:
        return Response(
            {"error": "Please provide a CSV file upload ('file') or a JSON array of module records."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        result = predict_defect_batch(df)
        if filename:
            result["summary"]["filename"] = filename
    except InvalidMetricsError as exc:
        resp_data = {"error": str(exc)}
        if getattr(exc, "is_source_metrics", False):
            resp_data["is_source_metrics"] = True
            resp_data["missing_metrics"] = getattr(exc, "missing_columns", [])
            resp_data["code"] = "INCOMPATIBLE_SOURCE_METRICS"
        return Response(
            resp_data,
            status=status.HTTP_400_BAD_REQUEST,
        )
    except FileNotFoundError:
        return Response(
            {"error": "The trained prediction model is unavailable."},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    except Exception:
        logger.exception("Batch prediction failed")
        return Response(
            {"error": "The batch prediction model failed to run."},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    return Response(result, status=status.HTTP_200_OK)


@api_view(["POST"])
@parser_classes([MultiPartParser, FormParser, JSONParser])
def export_screened_csv(request):
    """Export screened prediction results as standard RFC-4180 CSV with
    Content-Disposition: attachment; filename="<name>_screened.csv".
    Can be opened in any spreadsheet and re-uploaded back into the compatible CSV analysis workflow.
    """
    import csv
    from pathlib import Path
    from django.http import HttpResponse
    from apps.projects.services import sanitize_filename
    from ml.prediction_service import FEATURE_COLUMNS

    filename = None
    df = None

    if "file" in request.FILES:
        uploaded_file = request.FILES["file"]
        if uploaded_file.size > MAX_CSV_SIZE_BYTES:
            return Response(
                {"error": "Uploaded file exceeds the maximum allowed size of 10MB."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        filename = uploaded_file.name
        try:
            df = pd.read_csv(uploaded_file)
        except Exception as exc:
            return Response(
                {"error": f"Failed to parse CSV file: {str(exc)}"},
                status=status.HTTP_400_BAD_REQUEST,
            )
    elif isinstance(request.data, dict) and "modules" in request.data:
        modules = request.data["modules"]
        filename = request.data.get("filename") or request.data.get("project_name")
        if not isinstance(modules, list) or len(modules) == 0:
            return Response(
                {"error": "'modules' must be a non-empty list of metric objects."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        df = pd.DataFrame(modules)
    elif isinstance(request.data, list):
        if len(request.data) == 0:
            return Response(
                {"error": "Module list cannot be empty."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        df = pd.DataFrame(request.data)
    else:
        return Response(
            {"error": "Please provide a CSV file upload ('file') or a JSON array of module records."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        result = predict_defect_batch(df)
    except InvalidMetricsError as exc:
        resp_data = {"error": str(exc)}
        if getattr(exc, "is_source_metrics", False):
            resp_data["is_source_metrics"] = True
            resp_data["missing_metrics"] = getattr(exc, "missing_columns", [])
            resp_data["code"] = "INCOMPATIBLE_SOURCE_METRICS"
        return Response(
            resp_data,
            status=status.HTTP_400_BAD_REQUEST,
        )
    except FileNotFoundError:
        return Response(
            {"error": "The trained prediction model is unavailable."},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    except Exception:
        logger.exception("Screened CSV generation failed")
        return Response(
            {"error": "The prediction model failed to run."},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    base_name = Path(filename).stem if filename else "JEdit_Core_Analytics"
    safe_base = sanitize_filename(base_name, fallback="JEdit_Core_Analytics")
    screened_filename = f"{safe_base}_screened.csv"

    has_bugs = any("actual_bugs" in m for m in result["modules"])
    is_catboost = result["summary"].get("model") == "catboost"
    if is_catboost:
        metric_cols = FEATURE_COLUMNS
    else:
        metric_cols = list(result["modules"][0].get("metrics", {}).keys()) if result["modules"] else []

    headers = ["name", "module_name", "risk_class", "risk_score", "threshold", "model"] + metric_cols
    if has_bugs:
        headers.append("actual_bugs")

    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\r\n")
    writer.writerow(headers)

    for m in result["modules"]:
        mod_name = m.get("name", "")
        row = [
            mod_name,
            mod_name,
            m.get("risk_class", ""),
            m.get("risk_score", ""),
            result["summary"]["threshold"],
            result["summary"]["model"],
        ]
        m_metrics = m.get("metrics", {})
        for col in metric_cols:
            row.append(m_metrics.get(col, ""))
        if has_bugs:
            row.append(m.get("actual_bugs", ""))
        writer.writerow(row)

    response = HttpResponse(buffer.getvalue(), content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="{screened_filename}"'
    response["Access-Control-Expose-Headers"] = "Content-Disposition"
    return response
