"""Load the trained software defect model and predict defects."""

from functools import lru_cache
from pathlib import Path

import joblib
import pandas as pd


MODEL_PATH = Path(__file__).resolve().parent / "models" / "catboost.joblib"

FEATURE_COLUMNS = [
    "dit", "noc", "cbo", "rfc", "lcom", "ce", "npm", "lcom3",
    "loc", "dam", "moa", "mfa", "cam", "ic", "cbm", "amc",
    "max_cc", "avg_cc",
]

DECISION_THRESHOLD = 0.1151


class InvalidMetricsError(ValueError):
    """Raised when the caller provides invalid software metrics."""

    def __init__(self, message, is_source_metrics=False, missing_columns=None):
        super().__init__(message)
        self.is_source_metrics = is_source_metrics
        self.missing_columns = missing_columns or []


@lru_cache(maxsize=1)
def load_model():
    """Load the model once and reuse it."""
    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            f"Trained model not found: {MODEL_PATH}"
        )

    return joblib.load(MODEL_PATH)


def predict_defect(metrics):
    """Validate metrics and return a defect prediction."""

    if not isinstance(metrics, dict):
        raise InvalidMetricsError("Metrics must be provided as a JSON object.")

    missing = [name for name in FEATURE_COLUMNS if name not in metrics]
    if missing:
        raise InvalidMetricsError(f"Missing required metrics: {missing}")

    values = {}

    for name in FEATURE_COLUMNS:
        value = metrics[name]

        if isinstance(value, bool):
            raise InvalidMetricsError(f"{name} must be a numeric value.")

        try:
            number = float(value)
        except (TypeError, ValueError, OverflowError):
            raise InvalidMetricsError(f"{name} must be a numeric value.")

        if not pd.notna(number) or number in (float("inf"), float("-inf")):
            raise InvalidMetricsError(f"{name} must be finite.")

        if number < 0:
            raise InvalidMetricsError(f"{name} cannot be negative.")

        values[name] = number

    input_df = pd.DataFrame([values], columns=FEATURE_COLUMNS)
    model = load_model()

    score = float(model.predict_proba(input_df)[0, 1])
    flagged = score >= DECISION_THRESHOLD

    return {
        "risk_score": round(score, 6),
        "threshold": DECISION_THRESHOLD,
        "risk_class": "high_risk" if flagged else "low_risk",
        "model": "catboost",
    }


SOURCE_METRICS_SIGNATURE_COLUMNS = {
    "module_path",
    "primary_language",
    "cbo_approx",
    "dit_local",
    "noc_local",
    "python_loc",
    "python_sloc",
    "python_methods",
    "python_fields",
    "python_max_cc",
    "python_avg_cc",
    "python_imports",
    "python_classes",
    "python_functions",
    "max_cc",
    "avg_cc",
    "loc",
    "sloc",
}

STRUCTURAL_DECISION_THRESHOLD = 0.40


def is_structural_metrics_dataset(data_df):
    """Detect if a dataframe is an exported source-code structural metrics dataset."""
    cols = set(data_df.columns)
    has_signature = bool(cols & SOURCE_METRICS_SIGNATURE_COLUMNS)
    has_metrics = any(
        c in cols
        for c in [
            "max_cc", "avg_cc", "loc", "sloc",
            "python_max_cc", "python_avg_cc", "python_loc", "python_sloc",
        ]
    )
    return has_signature and has_metrics


def compute_structural_risk_score(metrics_dict, is_python=False):
    """Compute a deterministic structural risk score [0.0, 1.0] from available code metrics.
    Based on standard software engineering complexity guidelines (McCabe 1976 / NIST SP 500-235):
    - McCabe cyclomatic complexity: CC >= 5 indicates elevated branching, CC >= 10 indicates high complexity.
    - Coupling: CBO > 8 indicates high coupling.
    - Size: LOC > 250 indicates elevated module size.
    """
    if is_python:
        max_cc = float(metrics_dict.get("python_max_cc", 0) or 0)
        avg_cc = float(metrics_dict.get("python_avg_cc", 0) or 0)
        loc = float(metrics_dict.get("python_loc", metrics_dict.get("python_sloc", 0)) or 0)
        cbo = float(metrics_dict.get("python_imports", 0) or 0)
    else:
        max_cc = float(metrics_dict.get("max_cc", 0) or 0)
        avg_cc = float(metrics_dict.get("avg_cc", 0) or 0)
        loc = float(metrics_dict.get("loc", metrics_dict.get("sloc", 0)) or 0)
        cbo = float(metrics_dict.get("cbo_approx", metrics_dict.get("cbo", 0)) or 0)

    cc_factor = min(1.0, max_cc / 10.0)
    avg_cc_factor = min(1.0, avg_cc / 5.0)
    cbo_factor = min(1.0, cbo / 8.0)
    loc_factor = min(1.0, loc / 250.0)

    score = (
        0.45 * cc_factor +
        0.25 * avg_cc_factor +
        0.20 * cbo_factor +
        0.10 * loc_factor
    )
    score_val = float(min(1.0, max(0.0, round(score, 4))))
    is_high = score_val >= STRUCTURAL_DECISION_THRESHOLD
    return score_val, is_high


def evaluate_structural_metrics_batch(data_df):
    """Evaluate structural code metrics deterministically using software engineering
    rules based on McCabe cyclomatic complexity, coupling, and module size.
    Returns standard summary and module-level risk results.
    """
    if not isinstance(data_df, pd.DataFrame):
        raise InvalidMetricsError("Batch data must be provided as a DataFrame.")

    if data_df.empty:
        raise InvalidMetricsError("Dataset contains no records.")

    # Detect class/module identifier column
    name_col = None
    for candidate in ["name.1", "class", "classname", "name", "module_path", "module"]:
        matches = [c for c in data_df.columns if c.lower() == candidate.lower()]
        if matches:
            name_col = matches[0]
            break

    # Optional bug count column
    bug_col = None
    for candidate in ["bug", "bugs", "defects"]:
        matches = [c for c in data_df.columns if c.lower() == candidate.lower()]
        if matches:
            bug_col = matches[0]
            break

    metadata_cols = {
        "id", "name", "name.1", "module_path", "module_type",
        "primary_language", "class", "classname", "module",
        "risk_class", "risk_score", "threshold", "model",
        "actual_bugs", "bug", "bugs",
    }
    metric_cols = [c for c in data_df.columns if c.lower() not in metadata_cols]

    is_python = any(c.startswith("python_") for c in data_df.columns) or (
        "primary_language" in data_df.columns and (data_df["primary_language"].astype(str).str.lower() == "python").any()
    )

    results = []
    high_risk_count = 0
    risk_scores = []

    for idx in range(len(data_df)):
        row = data_df.iloc[idx]
        mod_name = str(row[name_col]) if name_col is not None and pd.notna(row[name_col]) else f"Module {idx + 1}"

        row_metrics = {}
        for c in metric_cols:
            val = row[c]
            try:
                num = float(val)
            except (ValueError, TypeError):
                continue

            if pd.notna(num):
                if num < 0:
                    raise InvalidMetricsError(f"Row {idx + 1}: '{c}' cannot be negative.")
                row_metrics[c] = num

        # Convenient aliases for table views
        if "cbo_approx" in row_metrics and "cbo" not in row_metrics:
            row_metrics["cbo"] = row_metrics["cbo_approx"]
        if "python_loc" in row_metrics and "loc" not in row_metrics:
            row_metrics["loc"] = row_metrics["python_loc"]
        if "python_max_cc" in row_metrics and "max_cc" not in row_metrics:
            row_metrics["max_cc"] = row_metrics["python_max_cc"]
        if "python_avg_cc" in row_metrics and "avg_cc" not in row_metrics:
            row_metrics["avg_cc"] = row_metrics["python_avg_cc"]
        if "python_imports" in row_metrics and "cbo" not in row_metrics:
            row_metrics["cbo"] = row_metrics["python_imports"]

        score_val, is_high = compute_structural_risk_score(row_metrics, is_python=is_python)
        if is_high:
            high_risk_count += 1
        risk_scores.append(score_val)

        row_dict = {
            "id": idx + 1,
            "name": mod_name,
            "risk_score": score_val,
            "risk_class": "high_risk" if is_high else "low_risk",
            "metrics": row_metrics,
        }
        if bug_col is not None and pd.notna(row[bug_col]):
            try:
                row_dict["actual_bugs"] = int(row[bug_col])
            except (ValueError, TypeError):
                pass
        results.append(row_dict)

    total_count = len(results)
    low_risk_count = total_count - high_risk_count
    high_risk_pct = round((high_risk_count / total_count) * 100, 2) if total_count > 0 else 0.0
    avg_score = round(sum(risk_scores) / total_count, 6) if total_count > 0 else 0.0

    return {
        "summary": {
            "total_modules": total_count,
            "high_risk_count": high_risk_count,
            "low_risk_count": low_risk_count,
            "high_risk_percentage": high_risk_pct,
            "avg_risk_score": avg_score,
            "threshold": STRUCTURAL_DECISION_THRESHOLD,
            "model": "structural_rule_based",
            "model_label": "Structural Risk Assessment (Rule-based)",
            "evaluation_type": "structural_rules",
            "description": (
                "Deterministic structural risk evaluation based on McCabe cyclomatic complexity, "
                "coupling, and module size rules."
            ),
        },
        "modules": results,
    }


def predict_defect_batch(data_df):
    """Validate a pandas DataFrame containing the 18 required features,
    and return vectorized defect predictions with summary statistics.
    When a structural metrics export is provided instead, evaluates it
    using deterministic structural code risk rules.
    """
    if not isinstance(data_df, pd.DataFrame):
        raise InvalidMetricsError("Batch data must be provided as a DataFrame.")

    if data_df.empty:
        raise InvalidMetricsError("Dataset contains no records.")

    # Check for missing feature columns
    missing = [name for name in FEATURE_COLUMNS if name not in data_df.columns]
    if missing:
        if is_structural_metrics_dataset(data_df):
            return evaluate_structural_metrics_batch(data_df)

        raise InvalidMetricsError(
            f"Missing required metrics: {missing}. Upload either a standard 18-feature CKJM/PROMISE dataset "
            f"for CatBoost defect screening, or a scanned repository metrics CSV for structural risk analysis.",
            is_source_metrics=False,
            missing_columns=missing,
        )

    # Validate numeric types and finite, non-negative values
    feature_df = data_df[FEATURE_COLUMNS].copy()
    for col in FEATURE_COLUMNS:
        converted = pd.to_numeric(feature_df[col], errors="coerce")
        if converted.isna().any():
            invalid_idx = int(converted.isna().idxmax())
            raise InvalidMetricsError(
                f"Row {invalid_idx + 1}: '{col}' must be a finite numeric value."
            )
        if (converted < 0).any():
            invalid_idx = int((converted < 0).idxmax())
            raise InvalidMetricsError(
                f"Row {invalid_idx + 1}: '{col}' cannot be negative."
            )
        feature_df[col] = converted

    model = load_model()
    probabilities = model.predict_proba(feature_df)[:, 1]

    # Detect class identifier column
    name_col = None
    for candidate in ["name.1", "class", "classname", "module", "name"]:
        matches = [c for c in data_df.columns if c.lower() == candidate.lower()]
        if matches:
            name_col = matches[0]
            break

    # Optional bug count column
    bug_col = None
    for candidate in ["bug", "bugs", "defects"]:
        matches = [c for c in data_df.columns if c.lower() == candidate.lower()]
        if matches:
            bug_col = matches[0]
            break

    results = []
    high_risk_count = 0

    for idx, score in enumerate(probabilities):
        score_val = float(round(score, 6))
        is_high = score_val >= DECISION_THRESHOLD
        if is_high:
            high_risk_count += 1

        mod_name = str(data_df.iloc[idx][name_col]) if name_col is not None else f"Module {idx + 1}"
        row_dict = {
            "id": idx + 1,
            "name": mod_name,
            "risk_score": score_val,
            "risk_class": "high_risk" if is_high else "low_risk",
            "metrics": {col: float(feature_df.iloc[idx][col]) for col in FEATURE_COLUMNS},
        }
        if bug_col is not None:
            try:
                row_dict["actual_bugs"] = int(data_df.iloc[idx][bug_col])
            except (ValueError, TypeError):
                pass
        results.append(row_dict)

    total_count = len(results)
    low_risk_count = total_count - high_risk_count
    high_risk_pct = round((high_risk_count / total_count) * 100, 2) if total_count > 0 else 0.0
    avg_score = round(float(probabilities.mean()), 6) if total_count > 0 else 0.0

    return {
        "summary": {
            "total_modules": total_count,
            "high_risk_count": high_risk_count,
            "low_risk_count": low_risk_count,
            "high_risk_percentage": high_risk_pct,
            "avg_risk_score": avg_score,
            "threshold": DECISION_THRESHOLD,
            "model": "catboost",
        },
        "modules": results,
    }
