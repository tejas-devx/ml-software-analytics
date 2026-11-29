from django.contrib.auth.models import User
from django.db import IntegrityError, transaction
from django.test import TestCase

from apps.projects.models import AnalysisRun, Project


class ProjectRelationshipTests(TestCase):
    def test_project_to_analysis_run_relationship(self):
        project = Project.objects.create(
            name='Test Project',
            source_type=Project.SourceType.GITHUB,
            source_reference='https://github.com/example/test-repo',
        )
        run = AnalysisRun.objects.create(project=project)

        self.assertEqual(project.analysis_runs.count(), 1)
        self.assertEqual(project.analysis_runs.first(), run)
        self.assertEqual(run.project, project)


class ProjectConstraintTests(TestCase):
    def test_github_source_reference_unique_per_owner(self):
        owner = User.objects.create_user(username='tejas')
        Project.objects.create(
            owner=owner,
            name='Repo A',
            source_type=Project.SourceType.GITHUB,
            source_reference='https://github.com/example/repo',
        )
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Project.objects.create(
                    owner=owner,
                    name='Repo A duplicate',
                    source_type=Project.SourceType.GITHUB,
                    source_reference='https://github.com/example/repo',
                )

    def test_zip_source_reference_is_not_constrained(self):
        owner = User.objects.create_user(username='tejas2')
        Project.objects.create(
            owner=owner,
            name='Zip Upload 1',
            source_type=Project.SourceType.ZIP,
            source_reference='project.zip',
        )
        # Must NOT raise — the unique constraint only applies to source_type='github'
        Project.objects.create(
            owner=owner,
            name='Zip Upload 2',
            source_type=Project.SourceType.ZIP,
            source_reference='project.zip',
        )
        self.assertEqual(
            Project.objects.filter(source_reference='project.zip').count(), 2
        )


import io
import os
import shutil
import zipfile
from pathlib import Path
from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework import status
from rest_framework.test import APITestCase


def build_zip_file(file_map):
    """Utility to build an in-memory ZIP archive from a dict of {path: content}."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        for file_path, content in file_map.items():
            zf.writestr(file_path, content)
    buffer.seek(0)
    return buffer.getvalue()


class ProjectUploadSecurityAndLifecycleTests(APITestCase):
    upload_url = "/api/projects/upload/"
    list_url = "/api/projects/"

    def tearDown(self):
        # Clean up any test artifacts created in PROJECT_STORAGE_DIR
        storage_dir = Path(settings.PROJECT_STORAGE_DIR)
        if storage_dir.exists():
            for child in storage_dir.iterdir():
                if child.is_dir():
                    shutil.rmtree(child, ignore_errors=True)

    def test_upload_valid_java_zip(self):
        files = {
            "src/com/example/Main.java": "public class Main { public static void main(String[] args) {} }",
            "src/com/example/Util.java": "public class Util { public int add(int a, int b) { return a + b; } }",
            "README.md": "# Sample Java Project",
        }
        zip_bytes = build_zip_file(files)
        uploaded = SimpleUploadedFile("sample_java.zip", zip_bytes, content_type="application/zip")

        response = self.client.post(self.upload_url, {"file": uploaded, "name": "My Java App"}, format="multipart")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["name"], "My Java App")
        self.assertEqual(response.data["primary_language"], "java")
        self.assertEqual(response.data["stats"]["java_files"], 2)
        self.assertEqual(response.data["stats"]["python_files"], 0)
        self.assertEqual(response.data["stats"]["source_files"], 2)
        self.assertEqual(response.data["latest_run"]["status"], "completed")
        self.assertEqual(response.data["latest_run"]["modules_count"], 2)
        self.assertEqual(response.data["latest_run"]["detected_language"], "java")
        self.assertFalse(response.data["compatibility"]["defect_prediction_enabled"])

        # Check files were extracted to storage
        project_id = response.data["id"]
        extracted_dir = Path(settings.PROJECT_STORAGE_DIR) / str(project_id) / "source"
        self.assertTrue(extracted_dir.exists())
        self.assertTrue((extracted_dir / "src" / "com" / "example" / "Main.java").exists())

    def test_upload_valid_python_zip(self):
        files = {
            "app/main.py": "def main(): pass",
            "app/utils.py": "def helper(): return 42",
            "requirements.txt": "requests==2.28.0",
        }
        zip_bytes = build_zip_file(files)
        uploaded = SimpleUploadedFile("sample_python.zip", zip_bytes, content_type="application/zip")

        response = self.client.post(self.upload_url, {"file": uploaded}, format="multipart")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["name"], "sample_python")
        self.assertEqual(response.data["primary_language"], "python")
        self.assertEqual(response.data["stats"]["python_files"], 2)
        self.assertEqual(response.data["stats"]["java_files"], 0)
        self.assertEqual(response.data["latest_run"]["status"], "completed")
        self.assertEqual(response.data["latest_run"]["modules_count"], 2)
        self.assertFalse(response.data["compatibility"]["defect_prediction_enabled"])

    def test_upload_mixed_language_majority_rule(self):
        files = {
            "src/A.java": "class A {}",
            "src/B.java": "class B {}",
            "scripts/build.py": "print('build')",
        }
        zip_bytes = build_zip_file(files)
        uploaded = SimpleUploadedFile("mixed.zip", zip_bytes, content_type="application/zip")

        response = self.client.post(self.upload_url, {"file": uploaded}, format="multipart")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["primary_language"], "java")
        self.assertEqual(response.data["stats"]["source_files"], 3)

    def test_upload_non_zip_file_rejected(self):
        txt_file = SimpleUploadedFile("not_a_zip.txt", b"plain text content", content_type="text/plain")
        response = self.client.post(self.upload_url, {"file": txt_file}, format="multipart")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("not a valid ZIP archive", response.data["error"])

    def test_upload_corrupt_zip_rejected(self):
        corrupt_file = SimpleUploadedFile("corrupt.zip", b"PK\x03\x04corruptedbadbytes12345", content_type="application/zip")
        response = self.client.post(self.upload_url, {"file": corrupt_file}, format="multipart")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_upload_empty_zip_rejected(self):
        zip_bytes = build_zip_file({})
        uploaded = SimpleUploadedFile("empty.zip", zip_bytes, content_type="application/zip")
        response = self.client.post(self.upload_url, {"file": uploaded}, format="multipart")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("empty", response.data["error"])

    def test_zip_slip_path_traversal_blocked(self):
        # Construct malicious ZIP entry attempting directory traversal
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w") as zf:
            zf.writestr("../../etc/evil.txt", "malicious payload")
        buffer.seek(0)

        uploaded = SimpleUploadedFile("zip_slip.zip", buffer.getvalue(), content_type="application/zip")
        response = self.client.post(self.upload_url, {"file": uploaded}, format="multipart")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("Path traversal", response.data["error"])
        # Ensure no Project was persisted
        self.assertEqual(Project.objects.count(), 0)

    def test_zip_symlink_rejected(self):
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w") as zf:
            info = zipfile.ZipInfo("symlink_entry")
            # Set Unix file mode for symlink: S_IFLNK (0o120000)
            info.external_attr = 0o120777 << 16
            zf.writestr(info, "/etc/passwd")
        buffer.seek(0)

        uploaded = SimpleUploadedFile("symlink.zip", buffer.getvalue(), content_type="application/zip")
        response = self.client.post(self.upload_url, {"file": uploaded}, format="multipart")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("symbolic link", response.data["error"])

    def test_archive_bomb_file_count_blocked(self):
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w") as zf:
            for i in range(1505):
                zf.writestr(f"file_{i}.txt", "x")
        buffer.seek(0)

        uploaded = SimpleUploadedFile("too_many.zip", buffer.getvalue(), content_type="application/zip")
        response = self.client.post(self.upload_url, {"file": uploaded}, format="multipart")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("exceeding the maximum allowed limit", response.data["error"])

    def test_project_list_api(self):
        p1 = Project.objects.create(name="Project 1", source_type="zip", source_reference="ref1")
        p2 = Project.objects.create(name="Project 2", source_type="zip", source_reference="ref2")

        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 2)
        # Ordered by -created_at
        self.assertEqual(response.data[0]["id"], p2.id)
        self.assertEqual(response.data[1]["id"], p1.id)

    def test_project_detail_api(self):
        project = Project.objects.create(name="Detail Target", source_type="zip", source_reference="ref")
        response = self.client.get(f"/api/projects/{project.id}/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["name"], "Detail Target")

    def test_project_delete_api_removes_files_and_record(self):
        files = {"com/Foo.java": "class Foo {}"}
        zip_bytes = build_zip_file(files)
        uploaded = SimpleUploadedFile("to_delete.zip", zip_bytes, content_type="application/zip")

        create_res = self.client.post(self.upload_url, {"file": uploaded}, format="multipart")
        project_id = create_res.data["id"]

        storage_path = Path(settings.PROJECT_STORAGE_DIR) / str(project_id)
        self.assertTrue(storage_path.exists())

        # Perform deletion
        del_res = self.client.delete(f"/api/projects/{project_id}/")
        self.assertEqual(del_res.status_code, status.HTTP_200_OK)
        self.assertFalse(Project.objects.filter(id=project_id).exists())
        self.assertFalse(storage_path.exists())

    def test_project_delete_does_not_affect_sibling_project(self):
        f1 = build_zip_file({"com/A.java": "class A {}"})
        f2 = build_zip_file({"com/B.java": "class B {}"})

        res1 = self.client.post(self.upload_url, {"file": SimpleUploadedFile("p1.zip", f1, "application/zip")}, format="multipart")
        res2 = self.client.post(self.upload_url, {"file": SimpleUploadedFile("p2.zip", f2, "application/zip")}, format="multipart")

        id1 = res1.data["id"]
        id2 = res2.data["id"]

        path1 = Path(settings.PROJECT_STORAGE_DIR) / str(id1)
        path2 = Path(settings.PROJECT_STORAGE_DIR) / str(id2)
        self.assertTrue(path1.exists())
        self.assertTrue(path2.exists())

        # Delete Project 1
        self.client.delete(f"/api/projects/{id1}/")
        self.assertFalse(path1.exists())
        # Sibling Project 2 must remain completely intact
        self.assertTrue(path2.exists())
        self.assertTrue(Project.objects.filter(id=id2).exists())


from apps.metrics.models import SoftwareModule, SoftwareMetric
from django.utils import timezone


class DashboardSummaryAPITests(APITestCase):
    url = "/api/projects/dashboard-summary/"

    def test_dashboard_summary_empty_database(self):
        res = self.client.get(self.url)
        self.assertEqual(res.status_code, status.HTTP_200_OK)

        data = res.data
        self.assertEqual(data["portfolio"]["total_projects"], 0)
        self.assertEqual(data["portfolio"]["scanned_projects"], 0)
        self.assertEqual(data["portfolio"]["unscanned_projects"], 0)
        self.assertEqual(data["portfolio"]["language_distribution"]["java"], 0)
        self.assertEqual(data["portfolio"]["language_distribution"]["python"], 0)

        self.assertEqual(data["metrics_summary"]["total_modules"], 0)
        self.assertEqual(data["metrics_summary"]["total_loc"], 0)
        self.assertEqual(data["metrics_summary"]["peak_cyclomatic_complexity"], 0.0)
        self.assertEqual(data["metrics_summary"]["avg_cyclomatic_complexity"], 0.0)

        self.assertEqual(data["high_complexity_classes"], [])
        self.assertEqual(data["recent_projects"], [])
        self.assertEqual(data["recent_scans"], [])
        self.assertIsNone(data["defect_analysis_summary"])

    def test_dashboard_summary_unscanned_project(self):
        Project.objects.create(
            name="Unscanned Repo",
            source_type=Project.SourceType.ZIP,
            source_reference="repo.zip",
            primary_language=Project.Language.JAVA,
        )

        res = self.client.get(self.url)
        self.assertEqual(res.status_code, status.HTTP_200_OK)

        data = res.data
        self.assertEqual(data["portfolio"]["total_projects"], 1)
        self.assertEqual(data["portfolio"]["scanned_projects"], 0)
        self.assertEqual(data["portfolio"]["unscanned_projects"], 1)
        self.assertEqual(data["portfolio"]["language_distribution"]["java"], 1)

        self.assertEqual(data["metrics_summary"]["total_modules"], 0)
        self.assertEqual(len(data["recent_projects"]), 1)
        self.assertEqual(data["recent_projects"][0]["scan_status"], "unscanned")

    def test_dashboard_summary_failed_scan_only(self):
        p = Project.objects.create(
            name="Failing Repo",
            source_type=Project.SourceType.ZIP,
            source_reference="fail.zip",
            primary_language=Project.Language.JAVA,
        )
        AnalysisRun.objects.create(
            project=p,
            status=AnalysisRun.Status.FAILED,
            started_at=timezone.now(),
            completed_at=timezone.now(),
            error_message="Syntax tree recursion error",
        )

        res = self.client.get(self.url)
        self.assertEqual(res.status_code, status.HTTP_200_OK)

        data = res.data
        self.assertEqual(data["portfolio"]["total_projects"], 1)
        self.assertEqual(data["portfolio"]["scanned_projects"], 0)
        self.assertEqual(data["portfolio"]["unscanned_projects"], 1)
        self.assertEqual(data["metrics_summary"]["total_modules"], 0)
        self.assertEqual(len(data["recent_scans"]), 1)
        self.assertEqual(data["recent_scans"][0]["status"], "failed")

    def test_dashboard_summary_scanned_java_project_and_high_complexity(self):
        p = Project.objects.create(
            name="Java Order Service",
            source_type=Project.SourceType.ZIP,
            source_reference="orders.zip",
            primary_language=Project.Language.JAVA,
        )
        run = AnalysisRun.objects.create(
            project=p,
            status=AnalysisRun.Status.COMPLETED,
            detected_language=AnalysisRun.Language.JAVA,
            started_at=timezone.now(),
            completed_at=timezone.now(),
        )

        mod1 = SoftwareModule.objects.create(
            analysis_run=run,
            module_path="com.orders.OrderService",
            module_type=SoftwareModule.ModuleType.CLASS,
        )
        SoftwareMetric.objects.create(module=mod1, metric_name="loc", metric_value=120.0)
        SoftwareMetric.objects.create(module=mod1, metric_name="max_cc", metric_value=8.0)

        mod2 = SoftwareModule.objects.create(
            analysis_run=run,
            module_path="com.orders.OrderValidator",
            module_type=SoftwareModule.ModuleType.CLASS,
        )
        SoftwareMetric.objects.create(module=mod2, metric_name="loc", metric_value=40.0)
        SoftwareMetric.objects.create(module=mod2, metric_name="max_cc", metric_value=3.0)

        res = self.client.get(self.url)
        self.assertEqual(res.status_code, status.HTTP_200_OK)

        data = res.data
        self.assertEqual(data["portfolio"]["total_projects"], 1)
        self.assertEqual(data["portfolio"]["scanned_projects"], 1)
        self.assertEqual(data["portfolio"]["unscanned_projects"], 0)

        self.assertEqual(data["metrics_summary"]["total_modules"], 2)
        self.assertEqual(data["metrics_summary"]["java_classes_count"], 2)
        self.assertEqual(data["metrics_summary"]["total_loc"], 160)
        self.assertEqual(data["metrics_summary"]["java_loc"], 160)
        self.assertEqual(data["metrics_summary"]["peak_cyclomatic_complexity"], 8.0)
        self.assertEqual(data["metrics_summary"]["avg_cyclomatic_complexity"], 5.5)

        self.assertEqual(len(data["high_complexity_classes"]), 2)
        top_cls = data["high_complexity_classes"][0]
        self.assertEqual(top_cls["module_path"], "com.orders.OrderService")
        self.assertEqual(top_cls["complexity_metric"], "max_cc")
        self.assertEqual(top_cls["complexity_value"], 8.0)
        self.assertEqual(top_cls["loc"], 120)

    def test_dashboard_summary_rescan_does_not_double_count(self):
        p = Project.objects.create(
            name="Rescanned Repo",
            source_type=Project.SourceType.ZIP,
            source_reference="repo.zip",
            primary_language=Project.Language.JAVA,
        )

        # Run 1 (older completed run: 2 modules, 100 LOC)
        t1 = timezone.now() - timezone.timedelta(hours=2)
        run1 = AnalysisRun.objects.create(
            project=p,
            status=AnalysisRun.Status.COMPLETED,
            detected_language=AnalysisRun.Language.JAVA,
            started_at=t1,
            completed_at=t1,
        )
        m_old = SoftwareModule.objects.create(
            analysis_run=run1,
            module_path="com.example.Old1",
            module_type=SoftwareModule.ModuleType.CLASS,
        )
        SoftwareMetric.objects.create(module=m_old, metric_name="loc", metric_value=100.0)

        # Run 2 (latest completed run: 1 module, 50 LOC)
        t2 = timezone.now()
        run2 = AnalysisRun.objects.create(
            project=p,
            status=AnalysisRun.Status.COMPLETED,
            detected_language=AnalysisRun.Language.JAVA,
            started_at=t2,
            completed_at=t2,
        )
        m_new = SoftwareModule.objects.create(
            analysis_run=run2,
            module_path="com.example.New1",
            module_type=SoftwareModule.ModuleType.CLASS,
        )
        SoftwareMetric.objects.create(module=m_new, metric_name="loc", metric_value=50.0)

        res = self.client.get(self.url)
        self.assertEqual(res.status_code, status.HTTP_200_OK)

        data = res.data
        # Must strictly use ONLY the latest completed run (run2)
        self.assertEqual(data["portfolio"]["scanned_projects"], 1)
        self.assertEqual(data["metrics_summary"]["total_modules"], 1)
        self.assertEqual(data["metrics_summary"]["total_loc"], 50)

    def test_dashboard_summary_multi_language_metrics_distinct(self):
        # 1. Java Project
        p_java = Project.objects.create(
            name="Java System",
            source_type=Project.SourceType.ZIP,
            source_reference="java.zip",
            primary_language=Project.Language.JAVA,
        )
        run_j = AnalysisRun.objects.create(
            project=p_java,
            status=AnalysisRun.Status.COMPLETED,
            detected_language=AnalysisRun.Language.JAVA,
            started_at=timezone.now(),
            completed_at=timezone.now(),
        )
        m_j = SoftwareModule.objects.create(
            analysis_run=run_j,
            module_path="com.app.Server",
            module_type=SoftwareModule.ModuleType.CLASS,
        )
        SoftwareMetric.objects.create(module=m_j, metric_name="loc", metric_value=200.0)
        SoftwareMetric.objects.create(module=m_j, metric_name="max_cc", metric_value=12.0)

        # 2. Python Project
        p_py = Project.objects.create(
            name="Python Pipeline",
            source_type=Project.SourceType.ZIP,
            source_reference="py.zip",
            primary_language=Project.Language.PYTHON,
        )
        run_py = AnalysisRun.objects.create(
            project=p_py,
            status=AnalysisRun.Status.COMPLETED,
            detected_language=AnalysisRun.Language.PYTHON,
            started_at=timezone.now(),
            completed_at=timezone.now(),
        )
        m_py = SoftwareModule.objects.create(
            analysis_run=run_py,
            module_path="pipeline/worker.py",
            module_type=SoftwareModule.ModuleType.FILE,
        )
        SoftwareMetric.objects.create(module=m_py, metric_name="python_loc", metric_value=85.0)
        SoftwareMetric.objects.create(module=m_py, metric_name="python_max_cc", metric_value=6.0)

        res = self.client.get(self.url)
        self.assertEqual(res.status_code, status.HTTP_200_OK)

        data = res.data
        self.assertEqual(data["portfolio"]["total_projects"], 2)
        self.assertEqual(data["portfolio"]["scanned_projects"], 2)
        self.assertEqual(data["portfolio"]["language_distribution"]["java"], 1)
        self.assertEqual(data["portfolio"]["language_distribution"]["python"], 1)

        # Distinct metric breakdowns
        self.assertEqual(data["metrics_summary"]["java_classes_count"], 1)
        self.assertEqual(data["metrics_summary"]["python_modules_count"], 1)
        self.assertEqual(data["metrics_summary"]["java_loc"], 200)
        self.assertEqual(data["metrics_summary"]["python_loc"], 85)
        self.assertEqual(data["metrics_summary"]["total_loc"], 285)

        # High complexity ordering across languages
        self.assertEqual(len(data["high_complexity_classes"]), 2)
        self.assertEqual(data["high_complexity_classes"][0]["module_path"], "com.app.Server")
        self.assertEqual(data["high_complexity_classes"][0]["complexity_metric"], "max_cc")
        self.assertEqual(data["high_complexity_classes"][0]["complexity_value"], 12.0)

        self.assertEqual(data["high_complexity_classes"][1]["module_path"], "pipeline/worker.py")
        self.assertEqual(data["high_complexity_classes"][1]["complexity_metric"], "python_max_cc")
        self.assertEqual(data["high_complexity_classes"][1]["complexity_value"], 6.0)


class ProjectReportAndAutoScanTests(APITestCase):
    upload_url = "/api/projects/upload/"

    def tearDown(self):
        storage_dir = Path(settings.PROJECT_STORAGE_DIR)
        if storage_dir.exists():
            for child in storage_dir.iterdir():
                if child.is_dir():
                    shutil.rmtree(child, ignore_errors=True)

    def test_upload_auto_scan_no_duplicate_runs(self):
        files = {
            "src/com/demo/Worker.java": "package com.demo; public class Worker { public void run() {} }",
        }
        zip_bytes = build_zip_file(files)
        uploaded = SimpleUploadedFile("worker.zip", zip_bytes, content_type="application/zip")

        response = self.client.post(self.upload_url, {"file": uploaded, "name": "Worker Project"}, format="multipart")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        project = Project.objects.get(id=response.data["id"])

        # Exactly 1 run created (no redundant PENDING + COMPLETED runs)
        self.assertEqual(project.analysis_runs.count(), 1)
        run = project.analysis_runs.first()
        self.assertEqual(run.status, AnalysisRun.Status.COMPLETED)
        self.assertEqual(run.software_modules.count(), 1)

    def test_concurrent_scan_blocked(self):
        from rest_framework.exceptions import ValidationError
        from apps.metrics.services import scan_project_codebase

        project = Project.objects.create(
            name="Concurrent Guard Test",
            source_type=Project.SourceType.ZIP,
            source_reference="test",
            primary_language=Project.Language.JAVA,
        )
        # Create an in-progress RUNNING run
        AnalysisRun.objects.create(
            project=project,
            status=AnalysisRun.Status.RUNNING,
            detected_language="java",
            started_at=timezone.now(),
        )

        with self.assertRaises(ValidationError) as ctx:
            scan_project_codebase(project)
        self.assertIn("already in progress", str(ctx.exception))

    def test_failed_rescan_preserves_last_successful_run(self):
        from apps.projects.services import get_project_report_data

        project = Project.objects.create(
            name="Rescan Preservation Test",
            source_type=Project.SourceType.ZIP,
            source_reference="test",
            primary_language=Project.Language.JAVA,
        )
        # Successful historical run
        run_good = AnalysisRun.objects.create(
            project=project,
            status=AnalysisRun.Status.COMPLETED,
            detected_language=AnalysisRun.Language.JAVA,
            started_at=timezone.now(),
            completed_at=timezone.now(),
        )
        mod = SoftwareModule.objects.create(
            analysis_run=run_good,
            module_path="com.sample.Calculator",
            module_type=SoftwareModule.ModuleType.CLASS,
        )
        SoftwareMetric.objects.create(module=mod, metric_name="loc", metric_value=50.0)
        SoftwareMetric.objects.create(module=mod, metric_name="max_cc", metric_value=4.0)

        # Later failed rescan
        AnalysisRun.objects.create(
            project=project,
            status=AnalysisRun.Status.FAILED,
            detected_language=AnalysisRun.Language.JAVA,
            started_at=timezone.now(),
            completed_at=timezone.now(),
            error_message="Simulated syntax error during rescan",
        )

        report = get_project_report_data(project)
        self.assertTrue(report["is_scanned"])
        self.assertEqual(report["scan_status"], "failed")
        self.assertIsNotNone(report["rescan_failed_notice"])
        self.assertIn("Preserving metrics from the last successful scan", report["rescan_failed_notice"])
        self.assertEqual(report["summary"]["total_modules"], 1)
        self.assertEqual(report["summary"]["total_loc"], 50)
        self.assertEqual(report["summary"]["peak_cc"], 4.0)

    def test_project_report_api_success(self):
        project = Project.objects.create(
            name="Report Target",
            source_type=Project.SourceType.ZIP,
            source_reference="test",
            primary_language=Project.Language.JAVA,
        )
        run = AnalysisRun.objects.create(
            project=project,
            status=AnalysisRun.Status.COMPLETED,
            detected_language=AnalysisRun.Language.JAVA,
            started_at=timezone.now(),
            completed_at=timezone.now(),
        )
        mod = SoftwareModule.objects.create(
            analysis_run=run,
            module_path="com.example.ReportClass",
            module_type=SoftwareModule.ModuleType.CLASS,
        )
        SoftwareMetric.objects.create(module=mod, metric_name="loc", metric_value=120.0)
        SoftwareMetric.objects.create(module=mod, metric_name="sloc", metric_value=95.0)
        SoftwareMetric.objects.create(module=mod, metric_name="methods", metric_value=8.0)
        SoftwareMetric.objects.create(module=mod, metric_name="max_cc", metric_value=7.0)
        SoftwareMetric.objects.create(module=mod, metric_name="cbo_approx", metric_value=3.0)
        SoftwareMetric.objects.create(module=mod, metric_name="dit_local", metric_value=1.0)

        res = self.client.get(f"/api/projects/{project.id}/report/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)

        data = res.data
        self.assertEqual(data["project_id"], project.id)
        self.assertEqual(data["project_name"], "Report Target")
        self.assertEqual(data["primary_language"], "java")
        self.assertTrue(data["is_scanned"])
        self.assertEqual(data["modules_count"], 1)
        self.assertEqual(data["summary"]["total_loc"], 120)
        self.assertEqual(data["summary"]["peak_cc"], 7.0)
        self.assertEqual(data["structural_summary"]["total_classes"], 1)
        self.assertEqual(data["structural_summary"]["total_methods"], 8)
        self.assertEqual(len(data["high_complexity_modules"]), 1)
        self.assertEqual(data["high_complexity_modules"][0]["module_path"], "com.example.ReportClass")
        self.assertIn("ast_tooling_disclaimer", data["scientific_limitations"])
        self.assertIn("loc", data["metric_definitions"])

    def test_project_report_api_unscanned(self):
        project = Project.objects.create(
            name="Unscanned Report Target",
            source_type=Project.SourceType.ZIP,
            source_reference="test",
            primary_language=Project.Language.JAVA,
        )

        res = self.client.get(f"/api/projects/{project.id}/report/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertFalse(res.data["is_scanned"])
        self.assertEqual(res.data["modules_count"], 0)
        self.assertEqual(res.data["summary"]["total_modules"], 0)
        self.assertIn("not been scanned yet", res.data["notice"])

    def test_project_report_api_404(self):
        res = self.client.get("/api/projects/99999/report/")
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)

    def test_project_report_redesign_fields(self):
        project = Project.objects.create(
            name="Executive Summary Project",
            source_type=Project.SourceType.ZIP,
            source_reference="test",
            primary_language=Project.Language.JAVA,
        )
        run = AnalysisRun.objects.create(
            project=project,
            status=AnalysisRun.Status.COMPLETED,
            detected_language=Project.Language.JAVA,
            completed_at=timezone.now(),
        )
        mod = SoftwareModule.objects.create(
            analysis_run=run,
            module_path="org.example.AppService",
            module_type=SoftwareModule.ModuleType.CLASS,
        )
        SoftwareMetric.objects.create(module=mod, metric_name="loc", metric_value=250.0)
        SoftwareMetric.objects.create(module=mod, metric_name="max_cc", metric_value=18.0)
        SoftwareMetric.objects.create(module=mod, metric_name="cbo_approx", metric_value=14.0)

        res = self.client.get(f"/api/projects/{project.id}/report/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        data = res.data

        # Check new executive summary and recommendations
        self.assertIn("executive_summary", data)
        self.assertIn("Executive Summary Project", data["executive_summary"])
        self.assertIn("recommendations", data)
        self.assertTrue(len(data["recommendations"]) >= 1)

        # Check defect screening disclaimer section
        self.assertIn("defect_screening", data)
        self.assertFalse(data["defect_screening"]["performed"])
        self.assertEqual(data["defect_screening"]["status"], "not_performed")
        self.assertEqual(data["defect_screening"]["message"], "Defect-risk screening was not performed for this report.")
        self.assertIn("compatible_workflow", data["defect_screening"])


import tempfile
from unittest.mock import patch
from rest_framework.exceptions import ValidationError
from apps.projects.services import parse_and_validate_github_url


class GitHubImportAndSecurityTests(APITestCase):
    import_url = "/api/projects/import-github/"

    def tearDown(self):
        storage_dir = Path(settings.PROJECT_STORAGE_DIR)
        if storage_dir.exists():
            for child in storage_dir.iterdir():
                if child.is_dir():
                    shutil.rmtree(child, ignore_errors=True)

    def test_parse_and_validate_github_url_valid(self):
        # Standard repository
        r1 = parse_and_validate_github_url("https://github.com/pallets/flask")
        self.assertEqual(r1["owner"], "pallets")
        self.assertEqual(r1["repo"], "flask")
        self.assertIsNone(r1["branch"])
        self.assertEqual(r1["canonical_url"], "https://github.com/pallets/flask")

        # With .git suffix
        r2 = parse_and_validate_github_url("https://github.com/pallets/flask.git")
        self.assertEqual(r2["repo"], "flask")

        # With www subdomain
        r3 = parse_and_validate_github_url("https://www.github.com/pallets/flask/")
        self.assertEqual(r3["owner"], "pallets")

        # With branch in tree URL
        r4 = parse_and_validate_github_url("https://github.com/pallets/flask/tree/main")
        self.assertEqual(r4["branch"], "main")

        # Explicit branch parameter overrides or sets branch
        r5 = parse_and_validate_github_url("https://github.com/pallets/flask", branch="release-3.0")
        self.assertEqual(r5["branch"], "release-3.0")

    def test_parse_and_validate_github_url_security_rejections(self):
        # Empty or non-string
        with self.assertRaises(ValidationError):
            parse_and_validate_github_url("")
        with self.assertRaises(ValidationError):
            parse_and_validate_github_url("   ")

        # Insecure scheme (http)
        with self.assertRaises(ValidationError):
            parse_and_validate_github_url("http://github.com/owner/repo")

        # Non-GitHub host (SSRF prevention)
        with self.assertRaises(ValidationError):
            parse_and_validate_github_url("https://gitlab.com/owner/repo")
        with self.assertRaises(ValidationError):
            parse_and_validate_github_url("https://evil.com/owner/repo")
        with self.assertRaises(ValidationError):
            parse_and_validate_github_url("https://169.254.169.254/owner/repo")
        with self.assertRaises(ValidationError):
            parse_and_validate_github_url("https://localhost/owner/repo")

        # Embedded credentials
        with self.assertRaises(ValidationError):
            parse_and_validate_github_url("https://user:pass@github.com/owner/repo")

        # Path traversal in owner or repo
        with self.assertRaises(ValidationError):
            parse_and_validate_github_url("https://github.com/../repo")
        with self.assertRaises(ValidationError):
            parse_and_validate_github_url("https://github.com/owner/..")

        # Path traversal in branch
        with self.assertRaises(ValidationError):
            parse_and_validate_github_url("https://github.com/owner/repo", branch="../../etc/passwd")

    @patch("apps.projects.views.download_github_archive")
    def test_import_github_project_success(self, mock_download):
        # Build mock Java zip archive
        files = {
            "myrepo-main/src/com/example/Service.java": "public class Service { public void run() {} }",
            "myrepo-main/README.md": "# My GitHub Repo",
        }
        zip_bytes = build_zip_file(files)
        temp_zip = tempfile.NamedTemporaryFile(suffix=".zip", delete=False)
        temp_zip.write(zip_bytes)
        temp_zip.close()

        mock_download.return_value = (temp_zip.name, "myrepo-main.zip")

        payload = {
            "url": "https://github.com/example-owner/myrepo",
            "branch": "main",
            "name": "Custom Repo Name",
        }
        res = self.client.post(self.import_url, payload, format="json")
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data["name"], "Custom Repo Name")
        self.assertEqual(res.data["source_type"], "github")
        self.assertIn("https://github.com/example-owner/myrepo", res.data["source_reference"])
        self.assertEqual(res.data["primary_language"], "java")
        self.assertEqual(res.data["latest_run"]["status"], "completed")
        self.assertEqual(res.data["latest_run"]["modules_count"], 1)
        self.assertFalse(res.data["compatibility"]["defect_prediction_enabled"])

    def test_import_github_project_invalid_url(self):
        res = self.client.post(self.import_url, {"url": "https://notgithub.com/owner/repo"}, format="json")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("error", res.data)

    def test_import_github_project_missing_url(self):
        res = self.client.post(self.import_url, {}, format="json")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("error", res.data)

    @patch("apps.projects.views.download_github_archive")
    def test_import_github_project_stringified_json_payload(self, mock_download):
        """Ensure string-encoded JSON payloads (e.g. from double serialization) do not crash the view."""
        files = {
            "myrepo-main/src/com/example/Service.java": "public class Service { public void run() {} }",
        }
        zip_bytes = build_zip_file(files)
        temp_zip = tempfile.NamedTemporaryFile(suffix=".zip", delete=False)
        temp_zip.write(zip_bytes)
        temp_zip.close()
        mock_download.return_value = (temp_zip.name, "myrepo-main.zip")

        import json
        payload_str = json.dumps({
            "url": "https://github.com/example-owner/myrepo",
            "branch": "main",
        })
        res = self.client.post(self.import_url, payload_str, content_type="application/json")
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data["source_type"], "github")

    def test_import_github_project_malformed_string_payload(self):
        """Ensure invalid/malformed string payloads return 400 Bad Request instead of 500 error."""
        res = self.client.post(self.import_url, "not-valid-json", content_type="application/json")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertTrue("error" in res.data or "detail" in res.data)

    def test_import_github_project_non_dict_json_payload(self):
        """Ensure non-dictionary JSON payloads return 400 Bad Request with an error message."""
        import json
        res = self.client.post(self.import_url, json.dumps("string-not-dict"), content_type="application/json")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("error", res.data)

    @patch("apps.projects.views.download_github_archive")
    def test_import_github_project_unsupported_language_not_pending(self, mock_download):
        """Ensure imported repos without Java or Python do NOT create a permanent PENDING run."""
        files = {
            "myrepo-main/README.md": "# Markdown Only",
            "myrepo-main/data.json": '{"hello": "world"}',
        }
        zip_bytes = build_zip_file(files)
        temp_zip = tempfile.NamedTemporaryFile(suffix=".zip", delete=False)
        temp_zip.write(zip_bytes)
        temp_zip.close()
        mock_download.return_value = (temp_zip.name, "myrepo-main.zip")

        payload = {"url": "https://github.com/example-owner/myrepo"}
        res = self.client.post(self.import_url, payload, format="json")
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertIsNone(res.data["primary_language"])
        # Should NOT have an ongoing PENDING status
        self.assertEqual(
            AnalysisRun.objects.filter(project_id=res.data["id"], status=AnalysisRun.Status.PENDING).count(),
            0,
        )

    def test_scan_unsupported_project_raises_validation_error(self):
        """Ensure calling scan on a non-Java/non-Python project returns a clear error."""
        from apps.metrics.services import scan_project_codebase

        proj = Project.objects.create(
            name="Text Project",
            source_type=Project.SourceType.GITHUB,
            source_reference="https://github.com/example/text-repo",
            primary_language=None,
        )
        with self.assertRaises(ValidationError) as ctx:
            scan_project_codebase(proj)
        self.assertIn("no supported Java or Python source files", str(ctx.exception))


class ProjectExportCsvTests(APITestCase):
    def test_export_unscanned_project_returns_400(self):
        proj = Project.objects.create(name="Unscanned Project", source_type="zip")
        res = self.client.get(f"/api/projects/{proj.id}/export-csv/")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("error", res.data)

    def test_export_nonexistent_project_returns_404(self):
        res = self.client.get("/api/projects/99999/export-csv/")
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)

    def test_export_project_metrics_csv_success(self):
        import pandas as pd
        from django.utils import timezone
        from apps.metrics.models import SoftwareModule, SoftwareMetric

        proj = Project.objects.create(
            name="JEdit Core Analytics",
            source_type="zip",
            primary_language="java",
        )
        run = AnalysisRun.objects.create(
            project=proj,
            status=AnalysisRun.Status.COMPLETED,
            detected_language="java",
            completed_at=timezone.now(),
        )
        mod1 = SoftwareModule.objects.create(
            analysis_run=run,
            module_path="org/gjt/sp/jedit/EditPane.java",
            module_type="class",
        )
        SoftwareMetric.objects.create(module=mod1, metric_name="loc", metric_value=250.0)
        SoftwareMetric.objects.create(module=mod1, metric_name="max_cc", metric_value=8.0)

        res = self.client.get(f"/api/projects/{proj.id}/export-csv/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertTrue(res["Content-Type"].startswith("text/csv"))

        # Verify Content-Disposition header has meaningful filename ending in .csv
        disp = res["Content-Disposition"]
        self.assertIn("attachment", disp)
        self.assertIn("JEdit_Core_Analytics_metrics.csv", disp)

        # Verify CSV content is valid and parseable by pandas
        content_str = res.content.decode("utf-8")
        df = pd.read_csv(io.StringIO(content_str))
        self.assertEqual(len(df), 1)
        self.assertIn("name", df.columns)
        self.assertIn("module_path", df.columns)
        self.assertIn("loc", df.columns)
        self.assertIn("max_cc", df.columns)
        self.assertEqual(df.iloc[0]["name"], "EditPane")  # Must be class name, not 'java'
        self.assertEqual(df.iloc[0]["module_path"], "org/gjt/sp/jedit/EditPane.java")
        self.assertEqual(df.iloc[0]["loc"], 250.0)

    def test_export_project_metrics_csv_python_and_dotted_module_names(self):
        import pandas as pd
        from django.utils import timezone
        from apps.metrics.models import SoftwareModule, SoftwareMetric

        proj = Project.objects.create(
            name="Python Analytics",
            source_type="zip",
            primary_language="python",
        )
        run = AnalysisRun.objects.create(
            project=proj,
            status=AnalysisRun.Status.COMPLETED,
            detected_language="python",
            completed_at=timezone.now(),
        )
        mod1 = SoftwareModule.objects.create(
            analysis_run=run,
            module_path="backend/services/utils.py",
            module_type="file",
        )
        SoftwareMetric.objects.create(module=mod1, metric_name="python_loc", metric_value=75.0)

        res = self.client.get(f"/api/projects/{proj.id}/export-csv/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        df = pd.read_csv(io.StringIO(res.content.decode("utf-8")))
        self.assertEqual(df.iloc[0]["name"], "utils")  # Must be 'utils', not 'py'
        self.assertEqual(df.iloc[0]["python_loc"], 75.0)

    def test_export_project_metrics_csv_with_special_characters_and_spaces(self):
        import pandas as pd
        from django.utils import timezone
        from apps.metrics.models import SoftwareModule, SoftwareMetric

        proj = Project.objects.create(
            name="Special @ Software / Repo (2026!)",
            source_type="zip",
            primary_language="java",
        )
        run = AnalysisRun.objects.create(
            project=proj,
            status=AnalysisRun.Status.COMPLETED,
            detected_language="java",
            completed_at=timezone.now(),
        )
        mod = SoftwareModule.objects.create(
            analysis_run=run,
            module_path="org/special/Code.java",
            module_type="class",
        )
        SoftwareMetric.objects.create(module=mod, metric_name="loc", metric_value=120.0)

        res = self.client.get(f"/api/projects/{proj.id}/export-csv/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertTrue(res["Content-Type"].startswith("text/csv"))

        # Verify Content-Disposition sanitized filename
        disp = res["Content-Disposition"]
        self.assertIn('attachment; filename="Special_Software_Repo_2026_metrics.csv"', disp)
        self.assertEqual(res["Access-Control-Expose-Headers"], "Content-Disposition")

        # Parse with standard CSV reader
        content_str = res.content.decode("utf-8")
        df = pd.read_csv(io.StringIO(content_str))
        self.assertEqual(len(df), 1)
        self.assertEqual(list(df.columns)[:4], ["name", "module_path", "module_type", "primary_language"])
        self.assertEqual(df.iloc[0]["loc"], 120.0)

    def test_project_report_defect_screening_explanation(self):
        from django.utils import timezone

        proj = Project.objects.create(
            name="Report Expl Project",
            source_type="zip",
            primary_language="java",
        )
        AnalysisRun.objects.create(
            project=proj,
            status=AnalysisRun.Status.COMPLETED,
            detected_language="java",
            completed_at=timezone.now(),
        )

        res = self.client.get(f"/api/projects/{proj.id}/report/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        ds = res.data.get("defect_screening", {})
        self.assertFalse(ds.get("performed"))
        self.assertEqual(ds.get("message"), "Defect-risk screening was not performed for this report.")
        self.assertIn("Structural analysis is complete", ds.get("explanation", ""))
        self.assertIn("ML defect-risk screening was not performed", ds.get("explanation", ""))
        self.assertIn("This does not mean the project has defects or is defect-free.", ds.get("explanation", ""))

