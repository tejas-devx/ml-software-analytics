import logging
import os
import posixpath
import re
import shutil
import socket
import stat
import tempfile
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path
from django.conf import settings
from rest_framework.exceptions import ValidationError

logger = logging.getLogger(__name__)

MAX_COMPRESSED_SIZE_BYTES = 50 * 1024 * 1024       # 50 MB
MAX_UNCOMPRESSED_SIZE_BYTES = 100 * 1024 * 1024    # 100 MB
MAX_ARCHIVE_FILE_COUNT = 1500                      # 1,500 entries
MAX_COMPRESSION_RATIO = 100                        # 100:1 max ratio

EXCLUDED_DIR_NAMES = {
    ".git", ".svn", ".hg",
    "node_modules",
    ".venv", "venv", "env",
    "__pycache__",
    ".idea", ".vscode",
}

EXCLUDED_FILE_NAMES = {
    ".ds_store", "thumbs.db",
}


def should_exclude_path(parts, file_name):
    """Check if any directory segment is in EXCLUDED_DIR_NAMES or filename is in EXCLUDED_FILE_NAMES."""
    for part in parts:
        if part.lower() in EXCLUDED_DIR_NAMES:
            return True
    if file_name.lower() in EXCLUDED_FILE_NAMES:
        return True
    return False


GITHUB_URL_PATTERN = re.compile(
    r"^https://(?:www\.)?github\.com/([a-zA-Z0-9_.-]+)/([a-zA-Z0-9_.-]+?)(?:\.git)?(?:/(?:tree/([a-zA-Z0-9_./-]+))?)?/?$",
    re.IGNORECASE,
)

BRANCH_PATTERN = re.compile(r"^[a-zA-Z0-9_./-]+$")


def parse_and_validate_github_url(url, branch=None):
    """Validate a public GitHub repository URL strictly and extract owner, repo, and branch.

    Enforces:
    - HTTPS scheme only (no http, ftp, file, or custom schemes).
    - github.com or www.github.com host only (SSRF prevention).
    - No embedded credentials or ports.
    - Owner and repository naming validation (no path traversal, dot segments, or control chars).
    - Branch validation (no path traversal '..', no leading/trailing slashes).
    """
    if not isinstance(url, str) or not url.strip():
        raise ValidationError("Please provide a valid public GitHub repository URL.")

    trimmed_url = url.strip()

    try:
        parsed = urllib.parse.urlparse(trimmed_url)
    except Exception as exc:
        raise ValidationError(f"Invalid repository URL format: {str(exc)}")

    # Reject non-HTTPS schemes
    if parsed.scheme.lower() != "https":
        raise ValidationError("Only secure 'https://' GitHub repository URLs are supported.")

    # Reject URLs with credentials or non-standard ports
    if parsed.username or parsed.password or parsed.port:
        raise ValidationError("Repository URLs containing authentication credentials or custom ports are not permitted.")

    # Reject non-GitHub hosts (SSRF prevention)
    hostname = (parsed.hostname or "").lower()
    if hostname not in ("github.com", "www.github.com"):
        raise ValidationError(
            f"Unsupported repository host '{hostname or 'unknown'}'. Only public GitHub repositories (https://github.com/owner/repo) are supported."
        )

    # Match repository path pattern
    match = GITHUB_URL_PATTERN.match(trimmed_url)
    if not match:
        raise ValidationError(
            "Invalid GitHub repository URL. Expected format: 'https://github.com/owner/repository'."
        )

    owner, repo, tree_branch = match.groups()

    # Reject path traversal / invalid segments in owner and repo
    for segment_name, segment_val in [("owner", owner), ("repository", repo)]:
        if segment_val in (".", "..") or segment_val.startswith(".") or not segment_val:
            raise ValidationError(f"Invalid GitHub {segment_name} name: '{segment_val}'.")

    # Resolve branch: prioritize explicitly passed branch, fallback to URL path branch
    effective_branch = (branch or "").strip() or tree_branch or None

    if effective_branch:
        if ".." in effective_branch or effective_branch.startswith(("/", "-")) or effective_branch.endswith("/") or "//" in effective_branch:
            raise ValidationError(f"Invalid branch name: '{effective_branch}'. Path traversal characters are not permitted.")
        if not BRANCH_PATTERN.match(effective_branch):
            raise ValidationError(f"Invalid branch name '{effective_branch}'. Contains unsupported characters.")

    canonical_url = f"https://github.com/{owner}/{repo}"

    return {
        "owner": owner,
        "repo": repo,
        "branch": effective_branch,
        "canonical_url": canonical_url,
    }


class SafeGitHubRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Custom redirect handler that restricts redirects strictly to verified GitHub domains (SSRF defense)."""

    ALLOWED_REDIRECT_HOSTS = {
        "github.com",
        "www.github.com",
        "codeload.github.com",
    }

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        parsed = urllib.parse.urlparse(newurl)
        if parsed.scheme.lower() != "https":
            raise ValidationError("Insecure redirect scheme detected during repository download.")

        hostname = (parsed.hostname or "").lower()
        if hostname not in self.ALLOWED_REDIRECT_HOSTS:
            raise ValidationError(
                f"Unsafe redirect host '{hostname}' blocked during download (SSRF prevention)."
            )
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def download_github_archive(owner, repo, branch=None, timeout_seconds=25):
    """Safely stream a public GitHub repository ZIP archive into a temporary file.

    Enforces:
    - Strict SSRF redirect defense.
    - Compressed download size limit (50 MB).
    - Network timeouts.
    - Proper User-Agent and headers.
    - Clean failure reporting for private/nonexistent repos (404/403/401).
    """
    if branch:
        # Branch/ref archive download
        encoded_branch = urllib.parse.quote(branch, safe="/_.-")
        archive_url = f"https://github.com/{owner}/{repo}/archive/refs/heads/{encoded_branch}.zip"
    else:
        # Default branch HEAD archive
        archive_url = f"https://github.com/{owner}/{repo}/archive/HEAD.zip"

    opener = urllib.request.build_opener(SafeGitHubRedirectHandler)
    req = urllib.request.Request(
        archive_url,
        headers={
            "User-Agent": "ML-Software-Analytics-Bot/1.0 (+https://github.com)",
            "Accept": "application/zip, application/octet-stream, */*",
        },
    )

    temp_file = tempfile.NamedTemporaryFile(suffix=".zip", delete=False)
    temp_path = temp_file.name
    cumulative_bytes = 0
    snapshot_filename = None

    try:
        with opener.open(req, timeout=timeout_seconds) as response:
            # Extract snapshot identifier from Content-Disposition header if available
            disp = response.headers.get("Content-Disposition", "")
            if "filename=" in disp:
                raw_filename = disp.split("filename=")[-1].strip('"\'; ')
                snapshot_filename = raw_filename

            while True:
                chunk = response.read(65536)
                if not chunk:
                    break
                cumulative_bytes += len(chunk)
                if cumulative_bytes > MAX_COMPRESSED_SIZE_BYTES:
                    raise ValidationError(
                        f"Downloaded GitHub repository archive exceeds the maximum limit of {MAX_COMPRESSED_SIZE_BYTES // (1024 * 1024)}MB."
                    )
                temp_file.write(chunk)

        temp_file.flush()
        temp_file.close()

    except urllib.error.HTTPError as exc:
        temp_file.close()
        if os.path.exists(temp_path):
            try:
                os.remove(temp_path)
            except OSError:
                pass

        if exc.code == 404:
            ref_info = f" on branch '{branch}'" if branch else ""
            raise ValidationError(
                f"GitHub repository '{owner}/{repo}'{ref_info} was not found or is private. "
                "Only public repositories and existing branches are supported."
            )
        elif exc.code in (401, 403):
            raise ValidationError(
                f"Access to GitHub repository '{owner}/{repo}' is restricted or rate-limited. "
                "Please verify that the repository is public and accessible without credentials."
            )
        elif exc.code >= 500:
            raise ValidationError(
                "GitHub service is temporarily unavailable. Please try again in a few moments."
            )
        else:
            raise ValidationError(f"GitHub returned HTTP {exc.code}: {exc.reason}")

    except (urllib.error.URLError, socket.timeout, TimeoutError) as exc:
        temp_file.close()
        if os.path.exists(temp_path):
            try:
                os.remove(temp_path)
            except OSError:
                pass
        raise ValidationError(
            f"Failed to connect to GitHub to download repository: {str(exc)}. Please check network connectivity and repository URL."
        )

    except Exception:
        temp_file.close()
        if os.path.exists(temp_path):
            try:
                os.remove(temp_path)
            except OSError:
                pass
        raise

    return temp_path, snapshot_filename


def validate_and_extract_project_zip(uploaded_file, destination_dir, strip_single_root_dir=False):
    """Validate archive security strictly and safely extract project files.

    Enforces:
    - Compressed file size limit (50 MB)
    - Valid ZIP format detection
    - Non-empty archive check
    - Entry count limit (1,500 entries)
    - Declared uncompressed size limit (100 MB)
    - Path traversal / Zip Slip prevention (relative path sanitization, commonpath check)
    - Symbolic link rejection
    - Metadata compression ratio limit (100:1)
    - Cumulative streaming byte limit (100 MB)
    - Language detection across extracted source code
    - Optional root directory unnesting for GitHub zipball archives (strip_single_root_dir)
    """
    file_size = getattr(uploaded_file, "size", None)
    if file_size is None:
        try:
            curr = uploaded_file.tell()
            uploaded_file.seek(0, os.SEEK_END)
            file_size = uploaded_file.tell()
            uploaded_file.seek(curr)
        except Exception:
            file_size = 0

    if file_size > MAX_COMPRESSED_SIZE_BYTES:
        raise ValidationError(
            f"Uploaded ZIP file exceeds the maximum allowed compressed size of {MAX_COMPRESSED_SIZE_BYTES // (1024 * 1024)}MB."
        )

    if not zipfile.is_zipfile(uploaded_file):
        raise ValidationError("The uploaded file is not a valid ZIP archive.")

    try:
        uploaded_file.seek(0)
        zip_ref = zipfile.ZipFile(uploaded_file, "r")
    except Exception as exc:
        raise ValidationError(f"Failed to open ZIP archive: {str(exc)}")

    with zip_ref:
        entries = zip_ref.infolist()
        if len(entries) == 0:
            raise ValidationError("The ZIP archive is empty.")

        if len(entries) > MAX_ARCHIVE_FILE_COUNT:
            raise ValidationError(
                f"The ZIP archive contains {len(entries)} entries, exceeding the maximum allowed limit of {MAX_ARCHIVE_FILE_COUNT} files."
            )

        # Preliminary size check from ZIP metadata headers
        declared_uncompressed_total = sum(entry.file_size for entry in entries)
        if declared_uncompressed_total > MAX_UNCOMPRESSED_SIZE_BYTES:
            raise ValidationError(
                f"Total uncompressed archive size exceeds the maximum allowed limit of {MAX_UNCOMPRESSED_SIZE_BYTES // (1024 * 1024)}MB."
            )

        # Validate every entry before extracting any file
        for entry in entries:
            # 1. Path traversal & Zip Slip inspection
            raw_name = entry.filename.replace("\\", "/")
            if raw_name.startswith("/") or ":" in raw_name or "\0" in raw_name:
                raise ValidationError(
                    f"Unsafe absolute or drive path detected in archive: '{entry.filename}'"
                )

            normalized = posixpath.normpath(raw_name)
            parts = [p for p in normalized.split("/") if p]
            if ".." in parts:
                raise ValidationError(
                    f"Path traversal (Zip Slip) attempt detected in archive: '{entry.filename}'"
                )

            # 2. Reject symbolic links
            # In ZIP archives on Unix, 0o120000 in upper 16 bits of external_attr denotes a symlink
            is_symlink = ((entry.external_attr >> 16) & 0o170000) == 0o120000
            if is_symlink:
                raise ValidationError(
                    f"Archive contains an unsupported symbolic link: '{entry.filename}'"
                )

            # 3. Compression ratio check
            if entry.compress_size > 0:
                ratio = entry.file_size / entry.compress_size
                if ratio > MAX_COMPRESSION_RATIO and entry.file_size > 1024 * 1024:
                    raise ValidationError(
                        f"Suspicious compression ratio ({ratio:.1f}:1) detected in '{entry.filename}' (possible archive bomb)."
                    )

        # Detect single common root folder if unnesting is requested (common in GitHub zipball archives)
        common_root = None
        if strip_single_root_dir:
            first_parts = set()
            for entry in entries:
                raw_name = entry.filename.replace("\\", "/")
                norm = posixpath.normpath(raw_name)
                pts = [p for p in norm.split("/") if p]
                if pts:
                    first_parts.add(pts[0])
            if len(first_parts) == 1:
                common_root = next(iter(first_parts))

        # Perform safe streaming extraction
        os.makedirs(destination_dir, exist_ok=True)
        canonical_dest = os.path.realpath(destination_dir)

        cumulative_bytes = 0
        total_files = 0
        java_files = 0
        python_files = 0

        for entry in entries:
            raw_name = entry.filename.replace("\\", "/")
            normalized = posixpath.normpath(raw_name)
            parts = [p for p in normalized.split("/") if p]

            # Unnest common top-level directory if detected
            if common_root and parts and parts[0] == common_root:
                parts = parts[1:]
                if not parts:
                    continue

            file_name = parts[-1] if parts else ""

            # Skip excluded development/vcs/system noise
            if should_exclude_path(parts, file_name):
                continue

            target_path = os.path.realpath(os.path.join(canonical_dest, *parts))

            # Defense-in-depth: Ensure resolved target path is strictly within canonical_dest
            if os.path.commonpath([canonical_dest, target_path]) != canonical_dest:
                raise ValidationError(
                    f"Path escape prevented during extraction for: '{entry.filename}'"
                )

            if entry.is_dir():
                os.makedirs(target_path, exist_ok=True)
                continue

            os.makedirs(os.path.dirname(target_path), exist_ok=True)

            # Streamingly extract in chunks and enforce actual cumulative byte limits
            try:
                with zip_ref.open(entry) as src, open(target_path, "wb") as dst:
                    while True:
                        chunk = src.read(65536)
                        if not chunk:
                            break
                        cumulative_bytes += len(chunk)
                        if cumulative_bytes > MAX_UNCOMPRESSED_SIZE_BYTES:
                            raise ValidationError(
                                f"Extracted archive size exceeded limit of {MAX_UNCOMPRESSED_SIZE_BYTES // (1024 * 1024)}MB."
                            )
                        dst.write(chunk)
            except ValidationError:
                raise
            except Exception as exc:
                raise ValidationError(f"Failed to extract file '{entry.filename}': {str(exc)}")

            total_files += 1
            lower_name = file_name.lower()
            if lower_name.endswith(".java"):
                java_files += 1
            elif lower_name.endswith(".py"):
                python_files += 1

        if total_files == 0:
            raise ValidationError(
                "The archive contains no valid project files after filtering system artifacts."
            )

        # Language Detection
        source_files = java_files + python_files
        primary_language = None

        if java_files > 0 and python_files == 0:
            primary_language = "java"
        elif python_files > 0 and java_files == 0:
            primary_language = "python"
        elif java_files > python_files:
            primary_language = "java"
        elif python_files > java_files:
            primary_language = "python"
        elif java_files > 0 and java_files == python_files:
            primary_language = "java"  # Tie-breaker

        return {
            "primary_language": primary_language,
            "total_files": total_files,
            "source_files": source_files,
            "java_files": java_files,
            "python_files": python_files,
            "total_size_bytes": cumulative_bytes,
        }


def safe_delete_project_dir(project_id):
    """Safely remove a project's storage directory, ensuring it is strictly inside PROJECT_STORAGE_DIR."""
    storage_root = os.path.realpath(str(settings.PROJECT_STORAGE_DIR))
    target_dir = os.path.realpath(os.path.join(storage_root, str(project_id)))

    # Ensure target_dir is strictly a child of storage_root and not storage_root itself
    if os.path.commonpath([storage_root, target_dir]) == storage_root and target_dir != storage_root:
        if os.path.exists(target_dir):
            def handle_remove_readonly(func, path, exc_info):
                # Clear read-only attribute on Windows if deletion fails
                try:
                    os.chmod(path, stat.S_IWRITE)
                    func(path)
                except Exception:
                    pass

            shutil.rmtree(target_dir, onerror=handle_remove_readonly)


def get_dashboard_summary_data():
    """Aggregate high-level analytics across all managed projects and their latest completed scans.

    Guarantees:
    1. Project, module, and LOC totals are calculated using ONLY the latest successful scan
       for each project, preventing double-counting of historical runs.
    2. High-complexity classes are extracted from actual persisted source metrics (max_cc, python_max_cc)
       and clearly labeled as structural branching complexity, not proof of defects.
    3. Java and Python metrics are kept distinct where their definitions differ.
    4. Handles empty databases, projects never scanned, failed scans, and empty modules gracefully.
    5. defect_analysis_summary is reported as None when batch CSV predictions are unpersisted.
    """
    from apps.projects.models import Project, AnalysisRun
    from apps.metrics.models import SoftwareModule

    all_projects = Project.objects.all().order_by("-created_at")
    total_projects = all_projects.count()

    java_projects_count = 0
    python_projects_count = 0
    other_projects_count = 0

    for p in all_projects:
        if p.primary_language == Project.Language.JAVA:
            java_projects_count += 1
        elif p.primary_language == Project.Language.PYTHON:
            python_projects_count += 1
        else:
            other_projects_count += 1

    latest_completed_run_ids = []
    scanned_projects_count = 0
    recent_projects_list = []

    for p in all_projects:
        latest_any_run = p.analysis_runs.order_by("-created_at").first()
        latest_comp_run = (
            p.analysis_runs.filter(status=AnalysisRun.Status.COMPLETED)
            .order_by("-completed_at", "-id")
            .first()
        )

        status_str = "unscanned"
        modules_count = 0
        last_scanned_at = None

        if latest_any_run:
            if p.primary_language not in (Project.Language.JAVA, Project.Language.PYTHON) and latest_any_run.status == AnalysisRun.Status.PENDING:
                status_str = "unsupported"
            else:
                status_str = latest_any_run.status
            if latest_any_run.status == AnalysisRun.Status.COMPLETED:
                modules_count = latest_any_run.software_modules.count()
                last_scanned_at = (
                    latest_any_run.completed_at.isoformat()
                    if latest_any_run.completed_at
                    else None
                )
        elif p.primary_language not in (Project.Language.JAVA, Project.Language.PYTHON):
            status_str = "unsupported"

        if latest_comp_run:
            latest_completed_run_ids.append(latest_comp_run.id)
            scanned_projects_count += 1

        recent_projects_list.append({
            "id": p.id,
            "name": p.name,
            "primary_language": p.primary_language,
            "created_at": p.created_at.isoformat() if p.created_at else None,
            "scan_status": status_str,
            "modules_count": modules_count,
            "last_scanned_at": last_scanned_at,
        })

    total_modules = 0
    java_classes_count = 0
    python_modules_count = 0
    total_loc = 0
    java_loc = 0
    python_loc = 0
    all_complexity_values = []
    high_complexity_classes = []

    if latest_completed_run_ids:
        active_modules = (
            SoftwareModule.objects.filter(analysis_run_id__in=latest_completed_run_ids)
            .select_related("analysis_run__project")
            .prefetch_related("metrics")
        )
        total_modules = active_modules.count()

        for mod in active_modules:
            proj = mod.analysis_run.project
            lang = proj.primary_language
            metrics_dict = {m.metric_name: m.metric_value for m in mod.metrics.all()}

            if lang == Project.Language.JAVA:
                java_classes_count += 1
                mod_loc = int(metrics_dict.get("loc", 0))
                java_loc += mod_loc
                total_loc += mod_loc

                cc = metrics_dict.get("max_cc")
                if cc is not None:
                    all_complexity_values.append(cc)
                    high_complexity_classes.append({
                        "module_id": mod.id,
                        "module_path": mod.module_path,
                        "module_type": mod.module_type,
                        "project_id": proj.id,
                        "project_name": proj.name,
                        "primary_language": "java",
                        "complexity_metric": "max_cc",
                        "complexity_value": float(cc),
                        "loc": mod_loc,
                    })
            elif lang == Project.Language.PYTHON:
                python_modules_count += 1
                mod_loc = int(metrics_dict.get("python_loc", 0))
                python_loc += mod_loc
                total_loc += mod_loc

                cc = metrics_dict.get("python_max_cc")
                if cc is not None:
                    all_complexity_values.append(cc)
                    high_complexity_classes.append({
                        "module_id": mod.id,
                        "module_path": mod.module_path,
                        "module_type": mod.module_type,
                        "project_id": proj.id,
                        "project_name": proj.name,
                        "primary_language": "python",
                        "complexity_metric": "python_max_cc",
                        "complexity_value": float(cc),
                        "loc": mod_loc,
                    })
            else:
                mod_loc = int(metrics_dict.get("loc", metrics_dict.get("python_loc", 0)))
                total_loc += mod_loc
                cc = metrics_dict.get("max_cc", metrics_dict.get("python_max_cc"))
                if cc is not None:
                    all_complexity_values.append(cc)

    high_complexity_classes.sort(key=lambda x: x["complexity_value"], reverse=True)
    top_high_complexity = high_complexity_classes[:10]

    peak_cc = max(all_complexity_values) if all_complexity_values else 0.0
    avg_cc = (
        round(sum(all_complexity_values) / len(all_complexity_values), 2)
        if all_complexity_values
        else 0.0
    )

    recent_runs_qs = (
        AnalysisRun.objects.select_related("project")
        .order_by("-created_at")[:10]
    )
    recent_scans_list = []
    for run in recent_runs_qs:
        recent_scans_list.append({
            "id": run.id,
            "project_id": run.project.id,
            "project_name": run.project.name,
            "status": run.status,
            "detected_language": run.detected_language,
            "started_at": run.started_at.isoformat() if run.started_at else None,
            "completed_at": run.completed_at.isoformat() if run.completed_at else None,
            "modules_count": run.software_modules.count(),
            "error_message": run.error_message,
        })

    return {
        "portfolio": {
            "total_projects": total_projects,
            "scanned_projects": scanned_projects_count,
            "unscanned_projects": total_projects - scanned_projects_count,
            "language_distribution": {
                "java": java_projects_count,
                "python": python_projects_count,
                "other": other_projects_count,
            },
        },
        "metrics_summary": {
            "total_modules": total_modules,
            "java_classes_count": java_classes_count,
            "python_modules_count": python_modules_count,
            "total_loc": total_loc,
            "java_loc": java_loc,
            "python_loc": python_loc,
            "peak_cyclomatic_complexity": peak_cc,
            "avg_cyclomatic_complexity": avg_cc,
        },
        "high_complexity_classes": top_high_complexity,
        "recent_projects": recent_projects_list[:5],
        "recent_scans": recent_scans_list,
        "defect_analysis_summary": None,
    }


METRIC_DEFINITIONS = {
    "java": {
        "loc": "Total physical lines of code in the class.",
        "sloc": "Source lines of code, excluding blank lines and comments.",
        "methods": "Total count of declared methods and constructors.",
        "npm": "Number of public methods (public interface size).",
        "max_cc": "Peak McCabe Cyclomatic Complexity among methods in the class.",
        "avg_cc": "Average McCabe Cyclomatic Complexity across class methods.",
        "amc": "Average Method Complexity / size (SLOC per method).",
        "cbo_approx": "Coupling Between Objects (AST approximation based on imports and field types).",
        "dam": "Data Access Metric (ratio of private/protected fields to total fields).",
        "moa": "Measure of Aggregation (count of user-defined data types used as fields).",
        "dit_local": "Depth of Inheritance Tree (local AST hierarchy level).",
        "noc_local": "Number of Children (local AST subclass count within project).",
    },
    "python": {
        "python_loc": "Total physical lines of code in module or class.",
        "python_sloc": "Source lines of code, excluding docstrings and comments.",
        "python_methods": "Declared methods count in the class.",
        "python_fields": "Instance attributes initialized in __init__.",
        "python_max_cc": "Peak McCabe Cyclomatic Complexity within routine AST.",
        "python_avg_cc": "Average McCabe Cyclomatic Complexity across routines.",
        "python_imports": "Total imported modules and symbols.",
        "python_classes": "Declared classes count within the file.",
        "python_functions": "Top-level functions count within the file.",
    },
}

SCIENTIFIC_LIMITATIONS = {
    "ast_tooling_disclaimer": (
        "Structural metrics are statically extracted using AST parsing (javalang for Java, "
        "Python standard library ast). These metrics provide architectural insights and "
        "complexity screening. They are not direct equivalents of bytecode-level CKJM benchmark metrics."
    ),
    "model_decoupling_notice": (
        "ML defect risk models trained on benchmark datasets (e.g., NASA/PROMISE/JEdit CKJM) "
        "are not applied to raw source AST metrics due to tooling and distribution disparities. "
        "Defect prediction remains available strictly for compatible CSV feature datasets."
    ),
    "complexity_interpretation": (
        "High McCabe Cyclomatic Complexity indicates architectural maintenance challenge and "
        "increased testing effort, but does not prove defect existence in the absence of verified history."
    ),
}


def get_project_report_data(project):
    """Generate structured audit report data for a project based on its latest
    successful scan run, while preserving historical scan and failure information.
    """
    from apps.projects.models import AnalysisRun, Project
    from apps.metrics.models import SoftwareModule

    latest_any_run = project.analysis_runs.order_by("-created_at").first()
    latest_comp_run = (
        project.analysis_runs.filter(status=AnalysisRun.Status.COMPLETED)
        .order_by("-completed_at", "-id")
        .first()
    )

    is_scanned = latest_comp_run is not None
    current_status = latest_any_run.status if latest_any_run else "unscanned"

    base_data = {
        "project_id": project.id,
        "project_name": project.name,
        "primary_language": project.primary_language,
        "created_at": project.created_at.isoformat() if project.created_at else None,
        "source_reference": project.source_reference,
        "scan_status": current_status,
        "latest_run_id": latest_any_run.id if latest_any_run else None,
        "is_scanned": is_scanned,
        "last_scanned_at": (
            latest_comp_run.completed_at.isoformat()
            if latest_comp_run and latest_comp_run.completed_at
            else None
        ),
        "scientific_limitations": SCIENTIFIC_LIMITATIONS,
        "metric_definitions": (
            METRIC_DEFINITIONS.get(project.primary_language, {})
            if project.primary_language
            else {}
        ),
    }

    if not is_scanned:
        base_data.update({
            "modules_count": 0,
            "summary": {
                "total_modules": 0,
                "total_loc": 0,
                "avg_cc": 0.0,
                "peak_cc": 0.0,
            },
            "structural_summary": {},
            "high_complexity_modules": [],
            "all_modules": [],
            "executive_summary": (
                f"Project '{project.name}' has not completed an AST static code scan yet. "
                "Initiate a codebase analysis scan from the project workspace to extract structural complexity metrics and maintainability indicators."
            ),
            "recommendations": [
                "Run a static code scan to extract AST complexity and size metrics.",
                "Verify project directory structure and supported source files (Java or Python).",
            ],
            "defect_screening": {
                "performed": False,
                "status": "not_performed",
                "message": "Defect-risk screening was not performed for this report.",
                "explanation": (
                    "Structural analysis is complete. Some modules may deserve additional review based on their measured complexity. "
                    "ML defect-risk screening was not performed because the extracted source metrics have not been validated as compatible with the trained model. "
                    "This does not mean the project has defects or is defect-free."
                ),
                "compatible_workflow": "/analysis",
            },
            "warnings": (
                [w for w in (latest_any_run.error_message or "").split("\n") if w.strip()]
                if latest_any_run
                else []
            ),
            "notice": (
                "This project has not been scanned yet. Initiate a scan to view metrics."
                if current_status != AnalysisRun.Status.FAILED
                else f"The latest scan failed: {latest_any_run.error_message or 'Unknown error'}. No metrics are available."
            ),
        })
        return base_data

    # Retrieve all software modules for the latest completed run
    modules = (
        latest_comp_run.software_modules.prefetch_related("metrics")
        .all()
    )
    total_modules = modules.count()

    all_modules_list = []
    complexity_list = []
    loc_list = []
    cc_list = []

    java_methods_list = []
    java_cbo_list = []
    java_dit_list = []
    java_sloc_list = []

    py_classes_count = 0
    py_files_count = 0

    risk_scores = []
    high_risk_modules = []

    lang = project.primary_language

    for mod in modules:
        metrics_dict = {m.metric_name: m.metric_value for m in mod.metrics.all()}

        if lang == Project.Language.JAVA:
            mod_loc = int(metrics_dict.get("loc", 0))
            cc = metrics_dict.get("max_cc", 1.0)
            cc_metric_name = "max_cc"
            java_methods_list.append(metrics_dict.get("methods", 0))
            java_cbo_list.append(metrics_dict.get("cbo_approx", 0))
            java_dit_list.append(metrics_dict.get("dit_local", 0))
            java_sloc_list.append(metrics_dict.get("sloc", 0))
        elif lang == Project.Language.PYTHON:
            mod_loc = int(metrics_dict.get("python_loc", 0))
            cc = metrics_dict.get("python_max_cc", 1.0)
            cc_metric_name = "python_max_cc"
            if mod.module_type == SoftwareModule.ModuleType.CLASS:
                py_classes_count += 1
            else:
                py_files_count += 1
        else:
            mod_loc = int(metrics_dict.get("loc", metrics_dict.get("python_loc", 0)))
            cc = metrics_dict.get("max_cc", metrics_dict.get("python_max_cc", 1.0))
            cc_metric_name = "cc"

        loc_list.append(mod_loc)
        if cc is not None:
            cc_list.append(float(cc))

        mod_data = {
            "id": mod.id,
            "module_path": mod.module_path,
            "module_type": mod.module_type,
            "loc": mod_loc,
            "complexity_metric": cc_metric_name,
            "complexity_value": float(cc) if cc is not None else 0.0,
            "metrics": metrics_dict,
        }

        risk_score = metrics_dict.get("risk_score")
        if risk_score is not None:
            r_val = float(risk_score)
            r_class = metrics_dict.get("risk_class", 0.0)
            is_high = (r_class >= 1.0) or (r_val >= 0.1151)
            mod_data["risk_score"] = round(r_val, 4)
            mod_data["risk_class"] = "high_risk" if is_high else "low_risk"
            risk_scores.append(r_val)
            if is_high:
                high_risk_modules.append(mod_data)

        all_modules_list.append(mod_data)
        complexity_list.append(mod_data)

    total_loc = sum(loc_list)
    avg_cc = round(sum(cc_list) / len(cc_list), 2) if cc_list else 0.0
    peak_cc = max(cc_list) if cc_list else 0.0

    complexity_list.sort(key=lambda x: x["complexity_value"], reverse=True)
    high_complexity_modules = complexity_list[:10]

    structural_summary = {}
    if lang == Project.Language.JAVA:
        structural_summary = {
            "total_classes": total_modules,
            "total_methods": int(sum(java_methods_list)),
            "total_sloc": int(sum(java_sloc_list)),
            "avg_methods_per_class": (
                round(sum(java_methods_list) / len(java_methods_list), 2)
                if java_methods_list
                else 0.0
            ),
            "avg_cbo": (
                round(sum(java_cbo_list) / len(java_cbo_list), 2)
                if java_cbo_list
                else 0.0
            ),
            "max_cbo": max(java_cbo_list) if java_cbo_list else 0.0,
            "avg_dit": (
                round(sum(java_dit_list) / len(java_dit_list), 2)
                if java_dit_list
                else 0.0
            ),
            "max_dit": max(java_dit_list) if java_dit_list else 0.0,
        }
    elif lang == Project.Language.PYTHON:
        structural_summary = {
            "total_classes": py_classes_count,
            "total_files": py_files_count,
            "total_modules": total_modules,
        }

    warnings = [w for w in (latest_comp_run.error_message or "").split("\n") if w.strip()]

    rescan_failed_notice = None
    if (
        latest_any_run
        and latest_any_run.id != latest_comp_run.id
        and latest_any_run.status == AnalysisRun.Status.FAILED
    ):
        ts = (
            latest_any_run.completed_at.strftime("%Y-%m-%d %H:%M")
            if latest_any_run.completed_at
            else "recent"
        )
        rescan_failed_notice = (
            f"Note: A subsequent rescan on {ts} failed ({latest_any_run.error_message or 'Unknown error'}). "
            f"Preserving metrics from the last successful scan."
        )

    # Construct plain-English Executive Summary based on actual measurements
    complexity_desc = "manageable branching complexity"
    if avg_cc > 8 or peak_cc > 25:
        complexity_desc = "elevated cyclomatic branching in critical hot-spots"
    elif avg_cc > 5 or peak_cc > 15:
        complexity_desc = "moderate branching complexity"

    lang_title = "Java" if lang == Project.Language.JAVA else "Python" if lang == Project.Language.PYTHON else "codebase"
    top_mod_name = high_complexity_modules[0]["module_path"] if high_complexity_modules else None
    top_mod_cc = high_complexity_modules[0]["complexity_value"] if high_complexity_modules else 0.0

    exec_summary = (
        f"The {project.name} {lang_title} codebase encompasses {total_modules} analyzed modules and "
        f"{total_loc:,} physical lines of code. Measured average McCabe Cyclomatic Complexity is {avg_cc}, "
        f"indicating {complexity_desc} across routines."
    )
    if top_mod_name:
        exec_summary += (
            f" The highest individual cyclomatic complexity observed was {top_mod_cc} in module '{top_mod_name}'."
        )

    # Actionable Recommendations derived directly from measurements
    recommendations = []
    if peak_cc >= 15 and top_mod_name:
        recommendations.append(
            f"Prioritize refactoring and modular decomposition for '{top_mod_name}' (peak CC: {top_mod_cc}) to isolate nested decision logic."
        )
    if avg_cc > 6:
        recommendations.append(
            f"Target routines exceeding the project average complexity of {avg_cc} with comprehensive automated unit and boundary tests."
        )
    if lang == Project.Language.JAVA and structural_summary.get("max_cbo", 0) > 12:
        max_cbo = structural_summary.get("max_cbo")
        recommendations.append(
            f"Review classes with elevated coupling (peak CBO approx: {max_cbo}) to apply interface segregation and dependency inversion."
        )
    if not recommendations:
        recommendations.append(
            "Maintain current modular architecture while ensuring consistent test coverage for new and modified modules."
        )

    if risk_scores:
        high_risk_count = len(high_risk_modules)
        low_risk_count = len(risk_scores) - high_risk_count
        defect_screening = {
            "performed": True,
            "status": "completed",
            "message": "Module-level defect-risk estimates generated via CatBoost model (threshold: 0.1151).",
            "explanation": (
                "Exact 18 object-oriented metrics were extracted from compiled Java bytecode via CKJM-extended "
                "and evaluated using the pre-trained CatBoost model (locked decision threshold: 0.1151). "
                "These predictions are experimental and intended to prioritize manual code review."
            ),
            "is_experimental": True,
            "threshold": 0.1151,
            "total_screened": len(risk_scores),
            "high_risk_count": high_risk_count,
            "low_risk_count": low_risk_count,
            "high_risk_percentage": round((high_risk_count / len(risk_scores)) * 100, 1),
            "avg_risk_score": round(sum(risk_scores) / len(risk_scores), 4),
            "max_risk_score": round(max(risk_scores), 4),
            "high_risk_modules": sorted(high_risk_modules, key=lambda m: m["risk_score"], reverse=True)[:10],
            "compatible_workflow": "/analysis",
        }
        if high_risk_count > 0:
            recommendations.insert(
                0,
                f"Prioritize code review and test hardening on the {high_risk_count} module(s) flagged with elevated defect risk (risk score >= 0.1151)."
            )
    else:
        defect_screening = {
            "performed": False,
            "status": "not_performed",
            "message": "Defect-risk screening was not performed for this report.",
            "explanation": (
                "Structural analysis is complete. Some modules may deserve additional review based on their measured complexity. "
                "ML defect-risk screening was not performed because the extracted source metrics have not been validated as compatible with the trained model. "
                "This does not mean the project has defects or is defect-free."
            ),
            "compatible_workflow": "/analysis",
        }
        recommendations.append(
            "For defect-risk assessment, run calibrated CSV screening on verified CK metric datasets rather than applying the ML model to unvalidated AST metrics."
        )

    base_data.update({
        "modules_count": total_modules,
        "summary": {
            "total_modules": total_modules,
            "total_loc": total_loc,
            "avg_cc": avg_cc,
            "peak_cc": peak_cc,
        },
        "structural_summary": structural_summary,
        "high_complexity_modules": high_complexity_modules,
        "all_modules": all_modules_list,
        "warnings": warnings,
        "rescan_failed_notice": rescan_failed_notice,
        "executive_summary": exec_summary,
        "recommendations": recommendations,
        "defect_screening": defect_screening,
    })

    return base_data


def sanitize_filename(name, fallback="project"):
    """Sanitize project or dataset name for use in Content-Disposition / download filenames.
    Preserves alphanumeric characters, dashes, and underscores.
    Replaces spaces and unsupported characters with underscores.
    Collapses multiple underscores and strips leading/trailing underscores.
    """
    if not name or not isinstance(name, str):
        return fallback
    # Replace spaces, dots, and common delimiters with underscores
    cleaned = re.sub(r'[\s/\\:*?"<>|.]+', '_', name.strip())
    # Keep only alphanumeric, underscores, and hyphens
    cleaned = re.sub(r'[^a-zA-Z0-9_\-]', '', cleaned)
    # Collapse multiple consecutive underscores
    cleaned = re.sub(r'_+', '_', cleaned).strip('_')
    return cleaned if cleaned else fallback


def generate_project_metrics_csv(project):
    """Generate standard RFC-4180 CSV content for all software modules in the project's
    latest completed analysis run. Returns (csv_text, filename).
    """
    import csv
    import io
    from apps.projects.models import AnalysisRun
    from apps.metrics.models import SoftwareMetric

    latest_run = (
        project.analysis_runs.filter(status=AnalysisRun.Status.COMPLETED)
        .order_by("-completed_at", "-id")
        .first()
    )
    if not latest_run:
        raise ValidationError(f"Project '{project.name}' has no completed analysis scan to export.")

    safe_base = sanitize_filename(project.name, fallback=f"project_{project.id}")
    filename = f"{safe_base}_metrics.csv"

    modules = (
        latest_run.software_modules.prefetch_related("metrics")
        .all()
        .order_by("module_path")
    )

    lang = project.primary_language

    if lang == "java":
        metric_cols = [
            "loc", "sloc", "methods", "npm", "max_cc", "avg_cc",
            "amc", "cbo_approx", "dam", "moa", "dit_local", "noc_local"
        ]
    elif lang == "python":
        metric_cols = [
            "python_loc", "python_sloc", "python_methods", "python_fields",
            "python_max_cc", "python_avg_cc", "python_imports",
            "python_classes", "python_functions"
        ]
    else:
        metric_cols = sorted(
            list(
                set(
                    SoftwareMetric.objects.filter(module__analysis_run=latest_run)
                    .values_list("metric_name", flat=True)
                )
            )
        )

    headers = ["name", "module_path", "module_type", "primary_language"] + metric_cols

    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\r\n")
    writer.writerow(headers)

    for mod in modules:
        metrics_dict = {m.metric_name: m.metric_value for m in mod.metrics.all()}
        clean_path = (mod.module_path or "").replace("\\", "/")
        basename = clean_path.split("/")[-1] if clean_path else ""
        if basename.lower().endswith(".java"):
            class_or_file_name = basename[:-5]
        elif basename.lower().endswith(".py"):
            class_or_file_name = basename[:-3]
        elif "." in basename:
            class_or_file_name = basename.split(".")[-1]
        else:
            class_or_file_name = basename
        row = [
            class_or_file_name,
            mod.module_path,
            mod.module_type,
            lang or "",
        ]
        for col in metric_cols:
            val = metrics_dict.get(col)
            row.append(val if val is not None else "")
        writer.writerow(row)

    return buffer.getvalue(), filename


def generate_project_ml_features_csv(project):
    """Generate standard RFC-4180 CSV containing the exact 18 object-oriented CKJM metrics
    and CatBoost defect predictions for modules in the project's latest completed analysis run.
    Raises ValidationError if the project does not have the complete 18-feature dataset.
    Returns (csv_text, filename).
    """
    import csv
    import io
    from apps.projects.models import AnalysisRun

    latest_run = (
        project.analysis_runs.filter(status=AnalysisRun.Status.COMPLETED)
        .order_by("-completed_at", "-id")
        .first()
    )
    if not latest_run:
        raise ValidationError(f"Project '{project.name}' has no completed analysis scan to export.")

    modules = (
        latest_run.software_modules.prefetch_related("metrics")
        .all()
        .order_by("module_path")
    )

    # Check if full 18 features exist
    model_features = [
        "dit", "noc", "cbo", "rfc", "lcom", "ce", "npm", "lcom3", "loc",
        "dam", "moa", "mfa", "cam", "ic", "cbm", "amc", "max_cc", "avg_cc"
    ]

    has_18 = False
    for m in modules:
        m_dict = {metric.metric_name: metric.metric_value for metric in m.metrics.all()}
        if all(f in m_dict for f in model_features):
            has_18 = True
            break

    if not has_18:
        raise ValidationError(
            f"Project '{project.name}' does not have the complete 18-feature CKJM metrics required for ML defect screening. "
            f"Only compiled Java bytecode projects provide all 18 features (including mfa, cam, ic, cbm)."
        )

    safe_base = sanitize_filename(project.name, fallback=f"project_{project.id}")
    filename = f"{safe_base}_ml_screened.csv"

    headers = ["name", "module_path"] + model_features + ["risk_score", "predicted_class"]

    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\r\n")
    writer.writerow(headers)

    for mod in modules:
        metrics_dict = {m.metric_name: m.metric_value for m in mod.metrics.all()}
        if not all(f in metrics_dict for f in model_features):
            continue

        clean_path = (mod.module_path or "").replace("\\", "/")
        basename = clean_path.split("/")[-1] if clean_path else ""
        if basename.lower().endswith(".java"):
            class_or_file_name = basename[:-5]
        elif "." in basename:
            class_or_file_name = basename.split(".")[-1]
        else:
            class_or_file_name = basename

        risk_score = metrics_dict.get("risk_score")
        risk_class_val = metrics_dict.get("risk_class")
        pred_class = ""
        if risk_class_val is not None:
            pred_class = "high_risk" if risk_class_val >= 1.0 else "low_risk"
        elif risk_score is not None:
            pred_class = "high_risk" if risk_score >= 0.1151 else "low_risk"

        row = [
            class_or_file_name,
            mod.module_path,
        ]
        for feat in model_features:
            val = metrics_dict.get(feat, 0.0)
            row.append(val)
        row.append(round(risk_score, 6) if risk_score is not None else "")
        row.append(pred_class)
        writer.writerow(row)

    return buffer.getvalue(), filename

