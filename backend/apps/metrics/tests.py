from django.db import IntegrityError, transaction
from django.test import TestCase

from apps.metrics.models import SoftwareMetric, SoftwareModule
from apps.projects.models import AnalysisRun, Project
from rest_framework.test import APITestCase
from rest_framework import status

import pandas as pd
from pathlib import Path

from ml.prediction_service import (
    FEATURE_COLUMNS,
    predict_defect,
)

class MetricsRelationshipTests(TestCase):
    def setUp(self):
        self.project = Project.objects.create(
            name='Test Project',
            source_type=Project.SourceType.GITHUB,
            source_reference='https://github.com/example/metrics-test',
        )
        self.run = AnalysisRun.objects.create(project=self.project)

    def test_analysis_run_to_software_module_relationship(self):
        module = SoftwareModule.objects.create(
            analysis_run=self.run,
            module_path='com/example/Foo.java',
            module_type=SoftwareModule.ModuleType.CLASS,
        )
        self.assertEqual(self.run.software_modules.count(), 1)
        self.assertEqual(self.run.software_modules.first(), module)
        self.assertEqual(module.analysis_run, self.run)

    def test_software_module_to_software_metric_relationship(self):
        module = SoftwareModule.objects.create(
            analysis_run=self.run,
            module_path='com/example/Bar.java',
            module_type=SoftwareModule.ModuleType.CLASS,
        )
        metric = SoftwareMetric.objects.create(
            module=module, metric_name='loc', metric_value=142.0
        )
        self.assertEqual(module.metrics.count(), 1)
        self.assertEqual(module.metrics.first(), metric)
        self.assertEqual(metric.module, module)


class MetricsConstraintTests(TestCase):
    def setUp(self):
        self.project = Project.objects.create(
            name='Test Project',
            source_type=Project.SourceType.GITHUB,
            source_reference='https://github.com/example/constraints-test',
        )
        self.run = AnalysisRun.objects.create(project=self.project)

    def test_module_path_unique_within_analysis_run(self):
        SoftwareModule.objects.create(
            analysis_run=self.run,
            module_path='com/example/Dup.java',
            module_type=SoftwareModule.ModuleType.CLASS,
        )
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                SoftwareModule.objects.create(
                    analysis_run=self.run,
                    module_path='com/example/Dup.java',
                    module_type=SoftwareModule.ModuleType.CLASS,
                )

    def test_metric_name_unique_within_module(self):
        module = SoftwareModule.objects.create(
            analysis_run=self.run,
            module_path='com/example/Baz.java',
            module_type=SoftwareModule.ModuleType.CLASS,
        )
        SoftwareMetric.objects.create(
            module=module, metric_name='loc', metric_value=100.0
        )
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                SoftwareMetric.objects.create(
                    module=module, metric_name='loc', metric_value=200.0
                )


class PredictionAPITests(APITestCase):
    url = "/api/metrics/predict/"

    valid_metrics = {
        "dit": 1,
        "noc": 0,
        "cbo": 3,
        "rfc": 5,
        "lcom": 10,
        "ce": 2,
        "npm": 4,
        "lcom3": 1,
        "loc": 50,
        "dam": 1,
        "moa": 0,
        "mfa": 0,
        "cam": 0.5,
        "ic": 1,
        "cbm": 0,
        "amc": 10,
        "max_cc": 3,
        "avg_cc": 1.5,
    }


    def test_valid_metrics_return_prediction(self):
        response = self.client.post(
            self.url, self.valid_metrics, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn(
            response.data["risk_class"],
            ["high_risk", "low_risk"],
        )
        self.assertIn("risk_score", response.data)
        self.assertIn("threshold", response.data)
        self.assertEqual(response.data["model"], "catboost")

    def test_missing_metric_returns_bad_request(self):
        metrics = self.valid_metrics.copy()
        metrics.pop("loc")

        response = self.client.post(
            self.url, metrics, format="json"
        )

        self.assertEqual(
            response.status_code, status.HTTP_400_BAD_REQUEST
        )
        self.assertIn("error", response.data)

    def test_negative_metric_returns_bad_request(self):
        metrics = self.valid_metrics.copy()
        metrics["loc"] = -10

        response = self.client.post(
            self.url, metrics, format="json"
        )

        self.assertEqual(
            response.status_code, status.HTTP_400_BAD_REQUEST
        )
        self.assertIn("error", response.data)
    def test_saved_model_reproduces_jedit_43_results(self):
        project_root = Path(__file__).resolve().parents[3]
        dataset_path = (
            project_root / "ml" / "datasets" / "jedit-4.3.csv"
        )

        test_df = pd.read_csv(dataset_path)
        actual = (test_df["bug"] >= 1).astype(int).tolist()
        predicted = []

        for _, row in test_df.iterrows():
            result = predict_defect(
                row[FEATURE_COLUMNS].to_dict()
            )
            predicted.append(
                1 if result["risk_class"] == "high_risk" else 0
            )

        tn = sum(a == 0 and p == 0 for a, p in zip(actual, predicted))
        fp = sum(a == 0 and p == 1 for a, p in zip(actual, predicted))
        fn = sum(a == 1 and p == 0 for a, p in zip(actual, predicted))
        tp = sum(a == 1 and p == 1 for a, p in zip(actual, predicted))

        self.assertEqual(len(test_df), 492)
        self.assertEqual((tn, fp, fn, tp), (268, 213, 4, 7))


class BatchPredictionAPITests(APITestCase):
    url = "/api/metrics/predict-batch/"

    def setUp(self):
        self.sample_module = {
            "name": "com.example.TestClass",
            "dit": 1,
            "noc": 0,
            "cbo": 3,
            "rfc": 5,
            "lcom": 10,
            "ce": 2,
            "npm": 4,
            "lcom3": 1,
            "loc": 50,
            "dam": 1,
            "moa": 0,
            "mfa": 0,
            "cam": 0.5,
            "ic": 1,
            "cbm": 0,
            "amc": 10,
            "max_cc": 3,
            "avg_cc": 1.5,
        }

    def test_batch_prediction_with_valid_json_modules(self):
        payload = {"modules": [self.sample_module]}
        response = self.client.post(self.url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("summary", response.data)
        self.assertIn("modules", response.data)
        self.assertEqual(response.data["summary"]["total_modules"], 1)
        self.assertEqual(response.data["modules"][0]["name"], "com.example.TestClass")
        self.assertIn(response.data["modules"][0]["risk_class"], ["high_risk", "low_risk"])

    def test_batch_prediction_with_valid_csv_file(self):
        from django.core.files.uploadedfile import SimpleUploadedFile

        csv_content = (
            "name,dit,noc,cbo,rfc,lcom,ce,npm,lcom3,loc,dam,moa,mfa,cam,ic,cbm,amc,max_cc,avg_cc\n"
            "com.example.Foo,1,0,3,5,10,2,4,1,50,1,0,0,0.5,1,0,10,3,1.5\n"
            "com.example.Bar,2,1,12,35,40,8,10,1.2,350,0.8,2,0.5,0.3,2,1,25,8,3.2\n"
        )
        csv_file = SimpleUploadedFile("sample.csv", csv_content.encode("utf-8"), content_type="text/csv")
        response = self.client.post(self.url, {"file": csv_file}, format="multipart")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["summary"]["total_modules"], 2)
        self.assertEqual(response.data["summary"]["filename"], "sample.csv")
        self.assertEqual(len(response.data["modules"]), 2)
        self.assertEqual(response.data["modules"][0]["name"], "com.example.Foo")
        self.assertEqual(response.data["modules"][1]["name"], "com.example.Bar")

    def test_batch_prediction_missing_columns_returns_400(self):
        from django.core.files.uploadedfile import SimpleUploadedFile

        csv_content = (
            "name,dit,noc,cbo\n"
            "com.example.Foo,1,0,3\n"
        )
        csv_file = SimpleUploadedFile("bad.csv", csv_content.encode("utf-8"), content_type="text/csv")
        response = self.client.post(self.url, {"file": csv_file}, format="multipart")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("Missing required metrics", response.data["error"])

    def test_batch_prediction_negative_values_returns_400(self):
        from django.core.files.uploadedfile import SimpleUploadedFile

        csv_content = (
            "name,dit,noc,cbo,rfc,lcom,ce,npm,lcom3,loc,dam,moa,mfa,cam,ic,cbm,amc,max_cc,avg_cc\n"
            "com.example.Foo,1,0,-5,5,10,2,4,1,50,1,0,0,0.5,1,0,10,3,1.5\n"
        )
        csv_file = SimpleUploadedFile("negative.csv", csv_content.encode("utf-8"), content_type="text/csv")
        response = self.client.post(self.url, {"file": csv_file}, format="multipart")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("cannot be negative", response.data["error"])

    def test_batch_prediction_empty_payload_returns_400(self):
        response = self.client.post(self.url, {}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_batch_prediction_source_metrics_export_evaluates_structural_risk(self):
        from django.core.files.uploadedfile import SimpleUploadedFile

        csv_content = (
            "name,module_path,module_type,primary_language,loc,sloc,methods,npm,max_cc,avg_cc,amc,cbo_approx,dam,moa,dit_local,noc_local\n"
            "Address,com.bittercode.model.Address,class,java,53.0,53.0,14.0,14.0,1.0,1.0,3.79,1.0,1.0,0.0,0.0,0.0\n"
            "Book,com.bittercode.model.Book,class,java,49.0,49.0,12.0,12.0,1.0,1.0,4.08,1.0,1.0,0.0,0.0,0.0\n"
        )
        csv_file = SimpleUploadedFile("onlinebookstore_metrics.csv", csv_content.encode("utf-8"), content_type="text/csv")
        response = self.client.post(self.url, {"file": csv_file}, format="multipart")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["summary"]["model"], "structural_rule_based")
        self.assertEqual(response.data["summary"]["threshold"], 0.40)
        self.assertEqual(response.data["summary"]["total_modules"], 2)
        self.assertEqual(len(response.data["modules"]), 2)

    def test_batch_prediction_reproduces_jedit_43_vectorized(self):
        from django.core.files.uploadedfile import SimpleUploadedFile

        project_root = Path(__file__).resolve().parents[3]
        dataset_path = project_root / "ml" / "datasets" / "jedit-4.3.csv"

        with open(dataset_path, "rb") as f:
            csv_file = SimpleUploadedFile("jedit-4.3.csv", f.read(), content_type="text/csv")

        response = self.client.post(self.url, {"file": csv_file}, format="multipart")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["summary"]["total_modules"], 492)
        self.assertEqual(response.data["summary"]["high_risk_count"], 220)
        self.assertEqual(response.data["summary"]["low_risk_count"], 272)


import shutil
import tempfile
from unittest.mock import patch
from django.conf import settings
from apps.metrics.parsers.java_parser import parse_java_source, JavaParseError
from apps.metrics.parsers.python_parser import parse_python_source, PythonParseError
from apps.metrics.services import scan_project_codebase


class JavaParserTests(TestCase):
    sample_code = """package com.example;

import java.util.List;
import java.io.File;

public class Calculator extends BaseCalc {
    private int count;
    private File targetFile;
    public double result;

    public Calculator() {
        this.count = 0;
    }

    public int compute(int a, int b) {
        if (a > 0 && b > 0) {
            return a + b;
        } else if (a == 0) {
            return b;
        }
        return 0;
    }

    private void helper() {
        while (count < 10) {
            count++;
        }
    }
}
"""

    def test_parse_java_metrics_correctness(self):
        classes = parse_java_source(self.sample_code, "com/example/Calculator.java")
        self.assertEqual(len(classes), 1)
        cls = classes[0]
        self.assertEqual(cls["name"], "Calculator")
        self.assertEqual(cls["qualified_name"], "com.example.Calculator")
        self.assertEqual(cls["extends"], "BaseCalc")

        m = cls["metrics"]
        self.assertEqual(m["methods"], 3.0)
        self.assertEqual(m["npm"], 2.0)
        self.assertEqual(m["dam"], 0.6667)  # 2 private fields / 3 total fields (rounded to 4 decimal places)
        self.assertEqual(m["moa"], 1.0)   # targetFile has class type File
        self.assertEqual(m["dit_local"], 1.0) # extends BaseCalc (1 level in AST)
        self.assertEqual(m["max_cc"], 4.0)
        self.assertEqual(m["avg_cc"], 2.33)
        self.assertTrue(m["loc"] > 0)
        self.assertTrue(m["sloc"] > 0)
        self.assertTrue(m["amc"] > 0)
        self.assertIn("cbo_approx", m)

    def test_java_syntax_error_raises_parse_error(self):
        malformed = "public class BadClass { void foo( { unclosed syntax"
        with self.assertRaises(JavaParseError):
            parse_java_source(malformed, "BadClass.java")


class PythonParserTests(TestCase):
    sample_code = """import os
import sys

class Account:
    def __init__(self, owner, balance=0):
        self.owner = owner
        self.balance = balance

    def deposit(self, amount):
        if amount > 0:
            self.balance += amount
            return True
        return False

    def withdraw(self, amount):
        if amount > 0 and self.balance >= amount:
            self.balance -= amount
            return True
        return False

def calculate_interest(balance, rate):
    if rate > 0:
        return balance * rate
    return 0
"""

    def test_parse_python_metrics_correctness(self):
        modules = parse_python_source(self.sample_code, "finance/account.py")
        self.assertEqual(len(modules), 2)  # 1 module file + 1 class

        # File-level module
        file_mod = next(m for m in modules if m["module_type"] == "file")
        self.assertEqual(file_mod["qualified_name"], "finance/account.py")
        fm = file_mod["metrics"]
        self.assertEqual(fm["python_classes"], 1.0)
        self.assertEqual(fm["python_functions"], 1.0)
        self.assertEqual(fm["python_imports"], 2.0)

        # Class module
        class_mod = next(m for m in modules if m["module_type"] == "class")
        self.assertEqual(class_mod["qualified_name"], "finance/account.py:Account")
        cm = class_mod["metrics"]
        self.assertEqual(cm["python_methods"], 3.0)
        self.assertEqual(cm["python_fields"], 2.0)
        self.assertEqual(cm["python_max_cc"], 3.0)
        self.assertEqual(cm["python_avg_cc"], 2.0)

    def test_python_syntax_error_raises_parse_error(self):
        malformed = "def broken_code(:\n    return False"
        with self.assertRaises(PythonParseError):
            parse_python_source(malformed, "broken.py")


class ScanServiceAndIsolationTests(TestCase):
    def setUp(self):
        self.test_dir = tempfile.mkdtemp()
        self.project_patch = patch.object(settings, "PROJECT_STORAGE_DIR", self.test_dir)
        self.project_patch.start()

        self.project = Project.objects.create(
            name="Test Java Repo",
            source_type=Project.SourceType.ZIP,
            source_reference="repo.zip",
            primary_language=Project.Language.JAVA,
        )

        # Create source directory with valid Java files
        self.source_dir = Path(self.test_dir) / str(self.project.id) / "source"
        self.source_dir.mkdir(parents=True)

        (self.source_dir / "Base.java").write_text(
            "package com.example;\npublic class Base {}\n",
            encoding="utf-8",
        )
        (self.source_dir / "Child.java").write_text(
            "package com.example;\npublic class Child extends Base {\n public void run() {}\n}\n",
            encoding="utf-8",
        )

    def tearDown(self):
        self.project_patch.stop()
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_scan_creates_modules_and_computes_noc(self):
        result = scan_project_codebase(self.project)
        self.assertEqual(result["status"], AnalysisRun.Status.COMPLETED)
        self.assertEqual(result["scanned_modules_count"], 2)
        self.assertEqual(result["skipped_files_count"], 0)

        # Base should have noc_local == 1.0 (since Child extends Base)
        base_mod = SoftwareModule.objects.get(
            analysis_run__project=self.project, module_path="com.example.Base"
        )
        base_noc = base_mod.metrics.get(metric_name="noc_local").metric_value
        self.assertEqual(base_noc, 1.0)

    def test_syntax_error_per_file_resilience(self):
        # Add a malformed file
        (self.source_dir / "Broken.java").write_text(
            "public class Broken { syntax error !!!",
            encoding="utf-8",
        )

        result = scan_project_codebase(self.project)
        self.assertEqual(result["status"], AnalysisRun.Status.COMPLETED)
        self.assertEqual(result["scanned_modules_count"], 2)
        self.assertEqual(result["skipped_files_count"], 1)
        self.assertTrue(len(result["warnings"]) > 0)

    def test_rescan_safety_failed_rescan_preserves_previous_run(self):
        # 1. First scan succeeds
        first_result = scan_project_codebase(self.project)
        first_run_id = first_result["analysis_run_id"]
        self.assertEqual(first_result["status"], AnalysisRun.Status.COMPLETED)
        initial_modules_count = SoftwareModule.objects.filter(analysis_run_id=first_run_id).count()
        self.assertEqual(initial_modules_count, 2)

        # 2. Simulate second scan failing during persistence
        with patch("apps.metrics.services.SoftwareModule.objects.bulk_create", side_effect=RuntimeError("Disk failure")):
            with self.assertRaises(RuntimeError):
                scan_project_codebase(self.project)

        # 3. Assert previous run and its modules are NOT destroyed
        first_run = AnalysisRun.objects.get(id=first_run_id)
        self.assertEqual(first_run.status, AnalysisRun.Status.COMPLETED)
        self.assertEqual(SoftwareModule.objects.filter(analysis_run_id=first_run_id).count(), 2)

        # The failed run exists and is marked FAILED
        failed_run = self.project.analysis_runs.filter(status=AnalysisRun.Status.FAILED).first()
        self.assertIsNotNone(failed_run)
        self.assertIn("Disk failure", failed_run.error_message)


class ProjectScanAPITests(APITestCase):
    def setUp(self):
        self.test_dir = tempfile.mkdtemp()
        self.project_patch = patch.object(settings, "PROJECT_STORAGE_DIR", self.test_dir)
        self.project_patch.start()

        self.project = Project.objects.create(
            name="API Test Project",
            source_type=Project.SourceType.ZIP,
            source_reference="project.zip",
            primary_language=Project.Language.JAVA,
        )

        self.source_dir = Path(self.test_dir) / str(self.project.id) / "source"
        self.source_dir.mkdir(parents=True)

        for i in range(1, 4):
            code = f"""package com.test;
public class Class{i} {{
    public void method{i}() {{
        if (true) {{ int x = {i}; }}
    }}
}}
"""
            (self.source_dir / f"Class{i}.java").write_text(code, encoding="utf-8")

    def tearDown(self):
        self.project_patch.stop()
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_unscanned_project_modules_endpoint_returns_unscanned_status(self):
        url = f"/api/projects/{self.project.id}/modules/"
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["status"], "unscanned")
        self.assertEqual(response.data["count"], 0)

    def test_scan_project_endpoint_and_modules_retrieval(self):
        scan_url = f"/api/projects/{self.project.id}/scan/"
        scan_res = self.client.post(scan_url)
        self.assertEqual(scan_res.status_code, status.HTTP_200_OK)
        self.assertEqual(scan_res.data["scanned_modules_count"], 3)
        self.assertEqual(scan_res.data["status"], "completed")

        # GET modules
        modules_url = f"/api/projects/{self.project.id}/modules/"
        mod_res = self.client.get(modules_url)
        self.assertEqual(mod_res.status_code, status.HTTP_200_OK)
        self.assertEqual(mod_res.data["count"], 3)
        self.assertIn("summary", mod_res.data)
        self.assertEqual(mod_res.data["summary"]["total_modules"], 3)
        self.assertTrue(mod_res.data["summary"]["has_defect_predictions"])
        self.assertIn("Experimental Defect Risk Prediction", mod_res.data["compatibility_notice"])

        # Defect risk prediction fields MUST be present on extracted CKJM bytecode modules
        for mod in mod_res.data["results"]:
            self.assertIsNotNone(mod["risk_score"])
            self.assertIn(mod["risk_class"], ["high_risk", "low_risk"])

    def test_export_project_ml_features_csv(self):
        # Scan first
        self.client.post(f"/api/projects/{self.project.id}/scan/")

        # Export ML CSV
        res = self.client.get(f"/api/projects/{self.project.id}/export-ml-csv/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertTrue(res["Content-Type"].startswith("text/csv"))
        disp = res["Content-Disposition"]
        self.assertIn("attachment", disp)
        self.assertIn("_ml_screened.csv", disp)

        import io
        df = pd.read_csv(io.StringIO(res.content.decode("utf-8")))
        self.assertEqual(len(df), 3)
        self.assertIn("name", df.columns)
        self.assertIn("module_path", df.columns)
        self.assertIn("risk_score", df.columns)
        self.assertIn("predicted_class", df.columns)
        for col in FEATURE_COLUMNS:
            self.assertIn(col, df.columns)

    def test_fallback_to_ast_on_uncompilable_java_code(self):
        # Create uncompilable Java project
        broken_proj = Project.objects.create(
            name="Broken Java Project",
            source_type=Project.SourceType.ZIP,
            source_reference="broken.zip",
            primary_language=Project.Language.JAVA,
        )
        broken_src = Path(self.test_dir) / str(broken_proj.id) / "source"
        broken_src.mkdir(parents=True)
        # Class with unresolvable external framework import and missing types
        broken_code = """package com.broken;
import org.some.nonexistent.Framework;
public class BrokenClass extends Framework {
    public void brokenMethod() {
        NonExistentType x = new NonExistentType();
    }
}
"""
        (broken_src / "BrokenClass.java").write_text(broken_code, encoding="utf-8")

        # Scan should succeed via AST parser fallback without crashing
        scan_res = self.client.post(f"/api/projects/{broken_proj.id}/scan/")
        self.assertEqual(scan_res.status_code, status.HTTP_200_OK)
        self.assertEqual(scan_res.data["scanned_modules_count"], 1)

        # GET modules should have AST structural metrics, NO fabricated risk scores
        mod_res = self.client.get(f"/api/projects/{broken_proj.id}/modules/")
        self.assertEqual(mod_res.status_code, status.HTTP_200_OK)
        self.assertFalse(mod_res.data["summary"]["has_defect_predictions"])
        self.assertIn("AST Structural Metrics", mod_res.data["compatibility_notice"])
        mod = mod_res.data["results"][0]
        self.assertIsNone(mod.get("risk_score"))

        # ML CSV export must return 400 rather than fabricating data
        ml_res = self.client.get(f"/api/projects/{broken_proj.id}/export-ml-csv/")
        self.assertEqual(ml_res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("does not have the complete 18-feature", ml_res.data["error"])

    def test_modules_search_and_pagination(self):
        # Scan first
        self.client.post(f"/api/projects/{self.project.id}/scan/")

        # Test search
        res = self.client.get(f"/api/projects/{self.project.id}/modules/?search=Class1")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["count"], 1)
        self.assertEqual(res.data["results"][0]["module_path"], "com.test.Class1")

        # Test pagination (page_size = 1)
        res_page1 = self.client.get(f"/api/projects/{self.project.id}/modules/?page=1&page_size=1")
        self.assertEqual(res_page1.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res_page1.data["results"]), 1)
        self.assertEqual(res_page1.data["total_pages"], 3)
        self.assertEqual(res_page1.data["page"], 1)

    def test_scan_nonexistent_project_returns_404(self):
        response = self.client.post("/api/projects/99999/scan/")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class ScreenedCsvExportTests(APITestCase):
    def test_export_screened_csv_and_reupload(self):
        import io
        from django.conf import settings
        from django.core.files.uploadedfile import SimpleUploadedFile

        dataset_path = Path(settings.BASE_DIR).parent / "ml" / "datasets" / "jedit-4.1.csv"
        self.assertTrue(dataset_path.exists())

        with open(dataset_path, "rb") as f:
            uploaded = SimpleUploadedFile("jedit-4.1.csv", f.read(), content_type="text/csv")

        # 1. Export screened CSV from backend endpoint
        res = self.client.post("/api/metrics/export-screened-csv/", {"file": uploaded})
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertTrue(res["Content-Type"].startswith("text/csv"))

        # Verify Content-Disposition has distinct filename ending in _screened.csv
        disp = res["Content-Disposition"]
        self.assertIn("attachment", disp)
        self.assertIn("jedit-4_1_screened.csv", disp)

        # 2. Verify CSV content is valid and contains required feature columns
        csv_text = res.content.decode("utf-8")
        df = pd.read_csv(io.StringIO(csv_text))
        self.assertGreater(len(df), 0)
        self.assertIn("name", df.columns)
        self.assertIn("risk_class", df.columns)
        self.assertIn("risk_score", df.columns)
        for col in FEATURE_COLUMNS:
            self.assertIn(col, df.columns)

        # 3. Verify that uploading this screened CSV back into the compatible CSV screening workflow succeeds
        reupload_file = SimpleUploadedFile("jedit-4_1_screened.csv", res.content, content_type="text/csv")
        reupload_res = self.client.post("/api/metrics/predict-batch/", {"file": reupload_file})
        self.assertEqual(reupload_res.status_code, status.HTTP_200_OK)
        self.assertIn("summary", reupload_res.data)
        self.assertEqual(reupload_res.data["summary"]["threshold"], 0.1151)
        self.assertEqual(reupload_res.data["summary"]["model"], "catboost")
        self.assertEqual(reupload_res.data["summary"]["total_modules"], len(df))

    def test_reupload_unrelated_csv_into_screening_is_safely_rejected(self):
        from django.core.files.uploadedfile import SimpleUploadedFile

        # Non-metrics CSV lacks both CK and structural metrics
        unrelated_csv = "id,product_name,category,price\n1,Widget,Hardware,19.99\n"
        uploaded = SimpleUploadedFile("products.csv", unrelated_csv.encode("utf-8"), content_type="text/csv")

        res = self.client.post("/api/metrics/predict-batch/", {"file": uploaded})
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("Missing required metrics", res.data.get("error", ""))

