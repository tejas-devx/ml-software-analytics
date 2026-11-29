
"""Shared preprocessing for the software defect prediction model."""

import numpy as np
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import RobustScaler, FunctionTransformer

FEATURE_COLUMNS = [
    "dit", "noc", "cbo", "rfc", "lcom", "ce", "npm", "lcom3",
    "loc", "dam", "moa", "mfa", "cam", "ic", "cbm", "amc",
    "max_cc", "avg_cc",
]

LOG_TRANSFORM_COLUMNS = [
    "lcom", "loc", "noc", "max_cc", "amc", "npm", "cbo",
    "avg_cc", "rfc", "moa", "cbm", "ce", "ic", "dit",
]


def select_features(X):
    return X[FEATURE_COLUMNS].copy()


def log1p_selected_columns(X):
    X = X.copy()
    X[LOG_TRANSFORM_COLUMNS] = np.log1p(X[LOG_TRANSFORM_COLUMNS])
    return X


def build_preprocessing_pipeline():
    pipeline = Pipeline([
        ("select_features", FunctionTransformer(select_features)),
        ("impute", SimpleImputer(strategy="median")),
        ("log_transform", FunctionTransformer(log1p_selected_columns)),
        ("scale", RobustScaler()),
    ])
    pipeline.set_output(transform="pandas")
    return pipeline
