
import sys
import joblib
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


import pandas as pd
from sklearn.base import clone
from sklearn.metrics import (
    roc_auc_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
)

from catboost import CatBoostClassifier
from sklearn.ensemble import RandomForestClassifier
from xgboost import XGBClassifier

from ml.defect_preprocessing import build_preprocessing_pipeline


ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "datasets"
MODEL_DIR = ROOT / "models"
MODEL_DIR.mkdir(parents=True, exist_ok=True)

FEATURE_COLUMNS = [
    "dit", "noc", "cbo", "rfc", "lcom", "ce", "npm", "lcom3",
    "loc", "dam", "moa", "mfa", "cam", "ic", "cbm", "amc",
    "max_cc", "avg_cc",
]

LOCKED_THRESHOLDS = {
    "catboost": 0.1151,
    "random_forest": 0.2015,
    "xgboost": 0.1743,
}

train_files = [
    "jedit-3.2.csv",
    "jedit-4.0.csv",
    "jedit-4.1.csv",
    "jedit-4.2.csv",
]

train_df = pd.concat(
    [pd.read_csv(DATA_DIR / name) for name in train_files],
    ignore_index=True,
)

test_df = pd.read_csv(DATA_DIR / "jedit-4.3.csv")

X_train = train_df[FEATURE_COLUMNS].copy()
y_train = (train_df["bug"] >= 1).astype(int)

X_test = test_df[FEATURE_COLUMNS].copy()
y_test = (test_df["bug"] >= 1).astype(int)

models = {
    "catboost": CatBoostClassifier(
        random_state=42,
        verbose=0,
    ),
    "random_forest": RandomForestClassifier(
        random_state=42,
    ),
    "xgboost": XGBClassifier(
        random_state=42,
        eval_metric="logloss",
    ),
}

best_params = {
    "catboost": {
        "classifier__l2_leaf_reg": 9,
        "classifier__depth": 4,
    },
    "random_forest": {
        "classifier__n_estimators": 100,
        "classifier__min_samples_leaf": 5,
        "classifier__max_depth": None,
    },
    "xgboost": {
        "classifier__reg_lambda": 1,
        "classifier__reg_alpha": 0.01,
        "classifier__min_child_weight": 3,
        "classifier__max_depth": 2,
    },
}

results = []

for name, classifier in models.items():
    from sklearn.pipeline import Pipeline

    pipeline = Pipeline([
        ("preprocessing", build_preprocessing_pipeline()),
        ("classifier", classifier),
    ])

    pipeline.set_params(**best_params[name])
    pipeline.fit(X_train, y_train)
    model_path = MODEL_DIR / f"{name}.joblib"
    joblib.dump(pipeline, model_path)
    print(f"Saved model: {model_path}")

    probabilities = pipeline.predict_proba(X_test)[:, 1]
    predictions = (
        probabilities >= LOCKED_THRESHOLDS[name]
    ).astype(int)

    tn, fp, fn, tp = confusion_matrix(
        y_test, predictions, labels=[0, 1]
    ).ravel()

    results.append({
        "model": name,
        "threshold": LOCKED_THRESHOLDS[name],
        "ROC-AUC": roc_auc_score(y_test, probabilities),
        "precision": precision_score(
            y_test, predictions, zero_division=0
        ),
        "recall": recall_score(
            y_test, predictions, zero_division=0
        ),
        "F1": f1_score(y_test, predictions, zero_division=0),
        "TN": tn,
        "FP": fp,
        "FN": fn,
        "TP": tp,
    })

    print(f"Finished training: {name}")

print("\nIndependent jEdit 4.3 evaluation")
print(pd.DataFrame(results).round(4).to_string(index=False))
