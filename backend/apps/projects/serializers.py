import os
from pathlib import Path
from django.conf import settings
from rest_framework import serializers

from .models import AnalysisRun, Project


class AnalysisRunSerializer(serializers.ModelSerializer):
    modules_count = serializers.SerializerMethodField()

    class Meta:
        model = AnalysisRun
        fields = [
            "id",
            "status",
            "detected_language",
            "started_at",
            "completed_at",
            "error_message",
            "created_at",
            "modules_count",
        ]

    def get_modules_count(self, obj):
        return obj.software_modules.count()

    def to_representation(self, instance):
        data = super().to_representation(instance)
        # Normalize dummy PENDING runs on projects with unsupported languages
        if instance.status == AnalysisRun.Status.PENDING:
            lang = getattr(instance.project, "primary_language", None)
            if lang not in (Project.Language.JAVA, Project.Language.PYTHON):
                data["status"] = "unsupported"
        return data



class ProjectSerializer(serializers.ModelSerializer):
    analysis_runs = AnalysisRunSerializer(many=True, read_only=True)
    latest_run = serializers.SerializerMethodField()
    stats = serializers.SerializerMethodField()
    compatibility = serializers.SerializerMethodField()

    class Meta:
        model = Project
        fields = [
            "id",
            "name",
            "source_type",
            "source_reference",
            "primary_language",
            "created_at",
            "latest_run",
            "analysis_runs",
            "stats",
            "compatibility",
        ]

    def get_latest_run(self, obj):
        latest = obj.analysis_runs.order_by("-created_at").first()
        if latest:
            return AnalysisRunSerializer(latest).data
        return None

    def get_stats(self, obj):
        source_dir = Path(settings.PROJECT_STORAGE_DIR) / str(obj.id) / "source"
        if not source_dir.exists():
            return {
                "total_files": 0,
                "source_files": 0,
                "java_files": 0,
                "python_files": 0,
                "total_size_bytes": 0,
            }

        total_files = 0
        java_files = 0
        python_files = 0
        total_size = 0

        for root, _, files in os.walk(source_dir):
            for file_name in files:
                file_path = Path(root) / file_name
                try:
                    file_size = file_path.stat().st_size
                except OSError:
                    file_size = 0

                total_files += 1
                total_size += file_size
                lower_name = file_name.lower()
                if lower_name.endswith(".java"):
                    java_files += 1
                elif lower_name.endswith(".py"):
                    python_files += 1

        return {
            "total_files": total_files,
            "source_files": java_files + python_files,
            "java_files": java_files,
            "python_files": python_files,
            "total_size_bytes": total_size,
        }

    def get_compatibility(self, obj):
        lang = obj.primary_language
        if lang == Project.Language.JAVA:
            return {
                "status": "java_metrics_only",
                "defect_prediction_enabled": False,
                "message": (
                    "Java source detected. Supported for software metric extraction. "
                    "Defect risk prediction on raw source code is disabled until tooling "
                    "compatibility is validated."
                ),
            }
        elif lang == Project.Language.PYTHON:
            return {
                "status": "python_metrics_only",
                "defect_prediction_enabled": False,
                "message": (
                    "Python source detected. Supported for software engineering metrics only. "
                    "The Java defect prediction model will not be applied to Python code."
                ),
            }
        else:
            return {
                "status": "unsupported_language",
                "defect_prediction_enabled": False,
                "message": "No supported Java or Python source files were detected in this project.",
            }
