import logging
import os
import time
from pathlib import Path
from django.conf import settings
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.projects.models import AnalysisRun, Project
from apps.projects.services import EXCLUDED_DIR_NAMES, EXCLUDED_FILE_NAMES, should_exclude_path
from .models import SoftwareMetric, SoftwareModule
from .parsers import JavaParseError, PythonParseError, parse_java_source, parse_python_source

logger = logging.getLogger(__name__)

MAX_SINGLE_FILE_BYTES = 5 * 1024 * 1024  # 5 MB per individual source file


def read_source_file_safely(file_path):
    """Read a source file with UTF-8 encoding and fallback to latin-1."""
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            return f.read()
    except UnicodeDecodeError:
        with open(file_path, "r", encoding="latin-1", errors="replace") as f:
            return f.read()


def scan_project_codebase(project):
    """Scan extracted source files for a project, extract object-oriented and structural
    metrics using language-specific AST parsers, and atomically record SoftwareModule
    and SoftwareMetric records under a dedicated AnalysisRun.
    """
    # Prevent concurrent / duplicate scans on the same project
    if project.analysis_runs.filter(status=AnalysisRun.Status.RUNNING).exists():
        raise ValidationError(f"An analysis scan is already in progress for project '{project.name}'.")

    if project.primary_language not in (Project.Language.JAVA, Project.Language.PYTHON):
        raise ValidationError(
            f"Project '{project.name}' has no supported Java or Python source files to scan."
        )

    source_root = Path(settings.PROJECT_STORAGE_DIR) / str(project.id) / "source"
    if not source_root.exists():
        raise ValidationError(f"Source directory for project '{project.name}' not found on disk.")

    canonical_root = os.path.realpath(str(source_root))

    # Initialize a new AnalysisRun in RUNNING state
    start_time = timezone.now()
    t0 = time.time()
    run = AnalysisRun.objects.create(
        project=project,
        status=AnalysisRun.Status.RUNNING,
        detected_language=project.primary_language,
        started_at=start_time,
    )

    modules_to_create = []  # list of dicts: {module_path, module_type, metrics_dict}
    warnings = []
    skipped_count = 0

    try:
        # First attempt: If Java, try automated compilation and CKJM analysis for the full 18 features
        has_full_ckjm = False
        if project.primary_language == Project.Language.JAVA:
            from .parsers.ckjm_analyzer import compile_and_extract_ckjm_metrics
            from ml.prediction_service import predict_defect
            try:
                ckjm_results = compile_and_extract_ckjm_metrics(canonical_root)
                if ckjm_results:
                    for item in ckjm_results:
                        # Feed the 18 exact features into the pre-trained CatBoost model
                        pred = predict_defect(item["features_18"])
                        item["metrics"]["risk_score"] = pred["risk_score"]
                        item["metrics"]["risk_class"] = 1.0 if pred["risk_class"] == "high_risk" else 0.0

                        modules_to_create.append({
                            "module_path": item["qualified_name"],
                            "module_type": SoftwareModule.ModuleType.CLASS,
                            "metrics": item["metrics"],
                            "class_name": item["class_name"],
                            "extends": None,
                        })
                    has_full_ckjm = True
                    logger.info(
                        "Successfully extracted 18 CKJM metrics and CatBoost predictions for %d classes in project %s",
                        len(ckjm_results),
                        project.id,
                    )
            except Exception as exc:
                logger.warning("CKJM extraction failed, falling back to AST parser: %s", exc)

        # Fallback or Python pass: Walk source tree if CKJM did not run
        if not has_full_ckjm:
            parsed_classes_by_name = {}  # For NOC resolution

            for root, dirs, files in os.walk(canonical_root):
                rel_dir = os.path.relpath(root, canonical_root)
                parts = [p for p in rel_dir.replace("\\", "/").split("/") if p and p != "."]

                # Filter out non-source/noise directories
                dirs[:] = [d for d in dirs if d.lower() not in EXCLUDED_DIR_NAMES]

                for file_name in files:
                    if file_name.lower() in EXCLUDED_FILE_NAMES:
                        continue

                    file_path = os.path.join(root, file_name)
                    canonical_file = os.path.realpath(file_path)

                    # Path traversal defense
                    if os.path.commonpath([canonical_root, canonical_file]) != canonical_root:
                        continue

                    # File size defense
                    try:
                        if os.path.getsize(canonical_file) > MAX_SINGLE_FILE_BYTES:
                            warnings.append(f"Skipped oversized file '{file_name}' (>5MB)")
                            skipped_count += 1
                            continue
                    except OSError:
                        continue

                    rel_file_path = os.path.relpath(canonical_file, canonical_root).replace("\\", "/")
                    lower_name = file_name.lower()

                    # Java source parsing
                    if lower_name.endswith(".java"):
                        content = read_source_file_safely(canonical_file)
                        try:
                            classes = parse_java_source(content, rel_file_path)
                            for cls in classes:
                                parsed_classes_by_name[cls["name"]] = cls
                                modules_to_create.append({
                                    "module_path": cls["qualified_name"],
                                    "module_type": SoftwareModule.ModuleType.CLASS,
                                    "metrics": cls["metrics"],
                                    "class_name": cls["name"],
                                    "extends": cls["extends"],
                                })
                        except JavaParseError as exc:
                            warnings.append(f"Java parse error in '{rel_file_path}': {str(exc)}")
                            skipped_count += 1
                        except Exception as exc:
                            warnings.append(f"Failed parsing '{rel_file_path}': {str(exc)}")
                            skipped_count += 1

                    # Python source parsing
                    elif lower_name.endswith(".py"):
                        content = read_source_file_safely(canonical_file)
                        try:
                            py_modules = parse_python_source(content, rel_file_path)
                            for mod in py_modules:
                                m_type = (
                                    SoftwareModule.ModuleType.CLASS
                                    if mod["module_type"] == "class"
                                    else SoftwareModule.ModuleType.FILE
                                )
                                modules_to_create.append({
                                    "module_path": mod["qualified_name"],
                                    "module_type": m_type,
                                    "metrics": mod["metrics"],
                                })
                        except PythonParseError as exc:
                            warnings.append(f"Python parse error in '{rel_file_path}': {str(exc)}")
                            skipped_count += 1
                        except Exception as exc:
                            warnings.append(f"Failed parsing '{rel_file_path}': {str(exc)}")
                            skipped_count += 1

            # Second pass: Compute local Number of Children (noc_local) for Java classes
            for mod in modules_to_create:
                if "extends" in mod and "metrics" in mod:
                    parent_name = mod["class_name"]
                    child_count = sum(
                        1 for m in modules_to_create
                        if m.get("extends") and m["extends"] == parent_name
                    )
                    mod["metrics"]["noc_local"] = float(child_count)

        # Atomic persistence of SoftwareModule and SoftwareMetric records
        with transaction.atomic():
            created_modules = []
            for item in modules_to_create:
                mod_obj = SoftwareModule(
                    analysis_run=run,
                    module_path=item["module_path"][:1000],
                    module_type=item["module_type"],
                )
                created_modules.append((mod_obj, item["metrics"]))

            # Bulk save modules
            module_objs = [m[0] for m in created_modules]
            SoftwareModule.objects.bulk_create(module_objs)

            # Bulk save metrics
            metrics_to_create = []
            for mod_obj, metric_dict in created_modules:
                for k, v in metric_dict.items():
                    metrics_to_create.append(
                        SoftwareMetric(
                            module=mod_obj,
                            metric_name=k,
                            metric_value=float(v),
                        )
                    )
            SoftwareMetric.objects.bulk_create(metrics_to_create, batch_size=1000)

            # Successfully complete run
            run.status = AnalysisRun.Status.COMPLETED
            run.completed_at = timezone.now()

            status_note = None
            if has_full_ckjm:
                status_note = "CKJM Bytecode Analysis Active: Module defect risk estimates generated using the 18-feature CatBoost model (threshold: 0.1151)."
            elif project.primary_language == Project.Language.JAVA:
                status_note = "AST Structural Metrics: Analyzed via AST parser. Defect risk predictions require compilable bytecode with all 18 CK metrics."

            all_notes = ([status_note] if status_note else []) + warnings
            run.error_message = "\n".join(all_notes) if all_notes else None
            run.save(update_fields=["status", "completed_at", "error_message"])

    except Exception as exc:
        # Failure recovery: mark this run as FAILED without destroying past completed runs
        run.status = AnalysisRun.Status.FAILED
        run.error_message = f"Scanning failed: {str(exc)}"
        run.completed_at = timezone.now()
        run.save(update_fields=["status", "error_message", "completed_at"])
        raise

    duration = round(time.time() - t0, 3)

    return {
        "project_id": project.id,
        "analysis_run_id": run.id,
        "status": run.status,
        "primary_language": project.primary_language,
        "scanned_modules_count": len(modules_to_create),
        "total_metrics_count": len(metrics_to_create) if "metrics_to_create" in locals() else 0,
        "skipped_files_count": skipped_count,
        "warnings": warnings,
        "duration_seconds": duration,
    }
