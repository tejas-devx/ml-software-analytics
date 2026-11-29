import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
import logging

logger = logging.getLogger(__name__)

BIN_DIR = Path(__file__).resolve().parents[3] / "bin"
CKJM_JAR = BIN_DIR / "ckjm_ext-2.5.jar"
BCEL_JAR = BIN_DIR / "bcel-5.2.jar"


def compile_and_extract_ckjm_metrics(source_dir):
    """Attempt to compile Java source files in source_dir and run CKJM-extended
    to extract the exact 18 object-oriented metrics required by the CatBoost model.

    Returns a list of dicts:
    [
        {
            "class_name": "com.example.Book",
            "module_path": "com/example/Book.java",
            "metrics": {
                "dit": 1.0, "noc": 0.0, "cbo": 1.0, "rfc": 3.0, "lcom": 0.0,
                "ce": 1.0, "npm": 2.0, "lcom3": 0.6667, "loc": 35.0,
                "dam": 1.0, "moa": 1.0, "mfa": 0.0, "cam": 0.6,
                "ic": 0.0, "cbm": 0.0, "amc": 15.0, "max_cc": 3.0, "avg_cc": 2.0,
                "wmc": 2.0, "ca": 0.0, "sloc": 35.0,
            },
            "has_full_ckjm": True,
        },
        ...
    ]
    or None if compilation or execution fails.
    """
    if not CKJM_JAR.exists() or not BCEL_JAR.exists():
        logger.warning("CKJM or BCEL jar not found in %s", BIN_DIR)
        return None

    source_path = Path(source_dir)
    java_files = list(source_path.rglob("*.java"))
    if not java_files:
        return None

    # Check if javac is available
    try:
        sub_test = subprocess.run(["javac", "-version"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False, timeout=5)
        if sub_test.returncode != 0:
            logger.info("javac is not available in system environment.")
            return None
    except (FileNotFoundError, subprocess.TimeoutExpired):
        logger.info("javac executable not found or timed out.")
        return None

    temp_build_dir = tempfile.mkdtemp(prefix="ckjm_build_")
    try:
        # Build javac argument list
        # Find any existing .jar files in source_dir to include in classpath
        extra_jars = [str(j) for j in source_path.rglob("*.jar")]
        classpath_sep = ";" if os.name == "nt" else ":"
        cp_arg = classpath_sep.join([temp_build_dir] + extra_jars)

        # Write file paths to argfile to prevent Windows command line length overflow
        argfile_path = os.path.join(temp_build_dir, "sources.txt")
        with open(argfile_path, "w", encoding="utf-8") as af:
            for jf in java_files:
                clean_p = str(jf.resolve()).replace("\\", "/")
                af.write(f'"{clean_p}"\n')

        javac_cmd = ["javac", "-d", temp_build_dir, "-cp", cp_arg, f"@{argfile_path}"]
        try:
            compile_res = subprocess.run(javac_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=False, timeout=30)
        except subprocess.TimeoutExpired:
            logger.warning("javac compilation timed out.")
            return None

        class_files = list(Path(temp_build_dir).rglob("*.class"))
        if not class_files:
            # Fallback to any pre-compiled class files in source_path
            class_files = list(source_path.rglob("*.class"))
        if not class_files:
            logger.info("Automated javac compilation did not succeed and no .class files found: %s", compile_res.stderr[:300] if compile_res else "No classes")
            return None

        # Run CKJM Extended
        ckjm_cp = classpath_sep.join([str(CKJM_JAR.resolve()), str(BCEL_JAR.resolve()), temp_build_dir] + extra_jars)
        
        # Write class file paths to argfile for ckjm
        class_argfile = os.path.join(temp_build_dir, "classes.txt")
        with open(class_argfile, "w", encoding="utf-8") as cf:
            for c in class_files:
                cf.write(f"{str(c.resolve())}\n")

        # Run ckjm
        # MetricsFilter accepts class files as arguments
        # Split into batches of 100 to avoid OS limits if many classes
        raw_output_lines = []
        batch_size = 80
        for i in range(0, len(class_files), batch_size):
            batch = [str(c.resolve()) for c in class_files[i:i + batch_size]]
            run_cmd = ["java", "-cp", ckjm_cp, "gr.spinellis.ckjm.MetricsFilter"] + batch
            try:
                run_res = subprocess.run(run_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=False, timeout=30)
            except subprocess.TimeoutExpired:
                logger.warning("CKJM execution timed out.")
                return None
            if run_res.returncode == 0 and run_res.stdout:
                raw_output_lines.extend(run_res.stdout.splitlines())
            else:
                logger.warning("CKJM MetricsFilter batch execution failed: %s", run_res.stderr[:200])

        if not raw_output_lines:
            return None

        # Parse CKJM output
        # Output format:
        # <ClassName> <WMC> <DIT> <NOC> <CBO> <RFC> <LCOM> <Ca> <Ce> <NPM> <LCOM3> <LOC> <DAM> <MOA> <MFA> <CAM> <IC> <CBM> <AMC>
        #  ~ <methodSignature>: <methodCC>
        classes_data = {}
        current_class = None

        for line in raw_output_lines:
            line_str = line.strip()
            if not line_str:
                continue

            if line_str.startswith("~"):
                # Method complexity line: e.g. "~ public void foo(): 3"
                if current_class and current_class in classes_data:
                    match = re.search(r":\s*(\d+)\s*$", line_str)
                    if match:
                        classes_data[current_class]["method_ccs"].append(float(match.group(1)))
            else:
                # Class summary line
                parts = line_str.split()
                if len(parts) >= 19:
                    c_name = parts[0]
                    # Filter out synthetic / inner classes if needed (e.g. Class$1)
                    current_class = c_name
                    try:
                        classes_data[c_name] = {
                            "class_name": c_name,
                            "wmc": float(parts[1]),
                            "dit": float(parts[2]),
                            "noc": float(parts[3]),
                            "cbo": float(parts[4]),
                            "rfc": float(parts[5]),
                            "lcom": float(parts[6]),
                            "ca": float(parts[7]),
                            "ce": float(parts[8]),
                            "npm": float(parts[9]),
                            "lcom3": float(parts[10]),
                            "loc": float(parts[11]),
                            "dam": float(parts[12]),
                            "moa": float(parts[13]),
                            "mfa": float(parts[14]),
                            "cam": float(parts[15]),
                            "ic": float(parts[16]),
                            "cbm": float(parts[17]),
                            "amc": float(parts[18]),
                            "method_ccs": [],
                        }
                    except (ValueError, IndexError):
                        continue

        if not classes_data:
            return None

        # Map back to relative file paths
        results = []
        for c_name, c_info in classes_data.items():
            ccs = c_info["method_ccs"]
            max_cc = max(ccs) if ccs else 1.0
            avg_cc = round(sum(ccs) / len(ccs), 2) if ccs else 1.0

            # Match class name to corresponding source file path
            # e.g. com.example.Book -> com/example/Book.java
            expected_rel_path = c_name.replace(".", "/") + ".java"
            matching_file = next(
                (jf for jf in java_files if str(jf.resolve()).replace("\\", "/").endswith(expected_rel_path)),
                None
            )
            if matching_file:
                rel_path = str(matching_file.relative_to(source_path)).replace("\\", "/")
            else:
                rel_path = expected_rel_path

            features = {
                "dit": c_info["dit"],
                "noc": c_info["noc"],
                "cbo": c_info["cbo"],
                "rfc": c_info["rfc"],
                "lcom": c_info["lcom"],
                "ce": c_info["ce"],
                "npm": c_info["npm"],
                "lcom3": c_info["lcom3"],
                "loc": c_info["loc"],
                "dam": c_info["dam"],
                "moa": c_info["moa"],
                "mfa": c_info["mfa"],
                "cam": c_info["cam"],
                "ic": c_info["ic"],
                "cbm": c_info["cbm"],
                "amc": c_info["amc"],
                "max_cc": max_cc,
                "avg_cc": avg_cc,
            }

            # Extended metrics for display/export
            all_metrics = dict(features)
            all_metrics["wmc"] = c_info["wmc"]
            all_metrics["ca"] = c_info["ca"]
            all_metrics["sloc"] = c_info["loc"]
            all_metrics["methods"] = c_info["npm"] # or total methods from ccs
            all_metrics["cbo_approx"] = c_info["cbo"]
            all_metrics["dit_local"] = c_info["dit"]
            all_metrics["noc_local"] = c_info["noc"]

            results.append({
                "class_name": c_name.split(".")[-1],
                "qualified_name": c_name,
                "module_path": rel_path,
                "metrics": all_metrics,
                "features_18": features,
                "has_full_ckjm": True,
            })

        return results

    finally:
        shutil.rmtree(temp_build_dir, ignore_errors=True)
