"""
Preprocessing and Feature Engineering Pipeline for Student Risk Prediction
"""

import pandas as pd
import numpy as np
from typing import Tuple, List, Dict, Any
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

FEATURE_COLUMNS = [
    "overall_attendance_pct",
    "recent_absence_streak",
    "late_arrivals_count",
    "subject_min_attendance",
    "subject_attendance_std",
    "internal_exam_score",
    "assignment_completion_rate",
    "trend_slope",
]

TARGET_COLUMN = "risk_level"

LABEL_MAPPING = {
    "LOW": 0,
    "MEDIUM": 1,
    "HIGH": 2,
    "CRITICAL": 3,
}

INVERSE_LABEL_MAPPING = {v: k for k, v in LABEL_MAPPING.items()}


def load_and_preprocess_dataset(
    csv_path: str, test_size: float = 0.20, random_state: int = 42
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series]:
    """
    Loads synthetic dataset, maps categorical target to numeric classes,
    and returns stratified train/test splits.
    """
    df = pd.read_csv(csv_path)

    # Validate required columns
    missing = [col for col in FEATURE_COLUMNS + [TARGET_COLUMN] if col not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns in dataset: {missing}")

    X = df[FEATURE_COLUMNS].copy()
    y = df[TARGET_COLUMN].map(LABEL_MAPPING)

    if y.isnull().any():
        raise ValueError("Unknown target labels encountered in dataset.")

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=test_size, random_state=random_state, stratify=y
    )

    return X_train, X_test, y_train, y_test


def extract_features_from_dict(student_data: Dict[str, Any]) -> np.ndarray:
    """
    Extracts ordered feature array matching the training schema from a single dictionary.
    """
    row = []
    for col in FEATURE_COLUMNS:
        val = student_data.get(col, 0.0)
        row.append(float(val))
    return np.array(row).reshape(1, -1)
