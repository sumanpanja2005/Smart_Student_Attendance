"""
Student Risk Classifier Training and Evaluation Pipeline
Trains candidate algorithms, benchmarks performance, and exports model artifacts.
"""

import os
import json
import joblib
import numpy as np
import pandas as pd
from typing import Dict, Any

from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.metrics import classification_report, confusion_matrix, accuracy_score, f1_score, roc_auc_score

import sys
# Add workspace to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from ml.preprocessing.pipeline import (
    FEATURE_COLUMNS,
    TARGET_COLUMN,
    LABEL_MAPPING,
    INVERSE_LABEL_MAPPING,
    load_and_preprocess_dataset,
)


def train_and_evaluate_models(dataset_path: str, output_model_dir: str):
    print(f"--> Loading dataset from {dataset_path}...")
    X_train, X_test, y_train, y_test = load_and_preprocess_dataset(dataset_path)
    print(f"--> Training set: {X_train.shape[0]} samples | Testing set: {X_test.shape[0]} samples")

    # Candidate models to evaluate
    candidates = {
        "RandomForest": Pipeline([
            ("scaler", StandardScaler()),
            ("classifier", RandomForestClassifier(n_estimators=120, max_depth=10, min_samples_split=4, random_state=42, n_jobs=-1))
        ]),
        "HistGradientBoosting": Pipeline([
            ("scaler", StandardScaler()),
            ("classifier", HistGradientBoostingClassifier(learning_rate=0.07, max_iter=150, min_samples_leaf=20, random_state=42))
        ]),
        "LogisticRegression": Pipeline([
            ("scaler", StandardScaler()),
            ("classifier", LogisticRegression(max_iter=1000, random_state=42))
        ])
    }

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    cv_results = {}
    best_model_name = None
    best_f1_cv = -1.0

    print("\n========== 5-FOLD CROSS VALIDATION ==========")
    for name, pipeline in candidates.items():
        scores = cross_val_score(pipeline, X_train, y_train, cv=cv, scoring="f1_macro", n_jobs=-1)
        mean_f1 = float(np.mean(scores))
        std_f1 = float(np.std(scores))
        cv_results[name] = {"f1_macro_mean": mean_f1, "f1_macro_std": std_f1}
        print(f"  [{name}] 5-Fold F1-Macro: {mean_f1:.4f} (+/- {std_f1:.4f})")
        
        if mean_f1 > best_f1_cv:
            best_f1_cv = mean_f1
            best_model_name = name

    print(f"\n--> Best candidate selected: {best_model_name} (F1-Macro: {best_f1_cv:.4f})")
    best_pipeline = candidates[best_model_name]

    # Fit best model on the entire training set
    print(f"--> Fitting {best_model_name} on entire training partition...")
    best_pipeline.fit(X_train, y_train)

    # Evaluate on held-out test partition
    y_pred = best_pipeline.predict(X_test)
    y_prob = best_pipeline.predict_proba(X_test)

    test_accuracy = float(accuracy_score(y_test, y_pred))
    test_f1_macro = float(f1_score(y_test, y_pred, average="macro"))
    test_f1_weighted = float(f1_score(y_test, y_pred, average="weighted"))
    
    # Multi-class ROC-AUC (One-vs-Rest)
    roc_auc_ovr = float(roc_auc_score(y_test, y_prob, multi_class="ovr", average="macro"))

    target_names = [INVERSE_LABEL_MAPPING[i] for i in range(4)]
    cls_report = classification_report(y_test, y_pred, target_names=target_names, output_dict=True)
    conf_matrix = confusion_matrix(y_test, y_pred).tolist()

    print("\n========== FINAL TEST SET EVALUATION ==========")
    print(f"  Test Accuracy:     {test_accuracy * 100:.2f}%")
    print(f"  Test F1-Macro:     {test_f1_macro:.4f}")
    print(f"  Test F1-Weighted:   {test_f1_weighted:.4f}")
    print(f"  Test ROC-AUC (OvR): {roc_auc_ovr:.4f}")
    print("\nClassification Report:")
    print(classification_report(y_test, y_pred, target_names=target_names))

    # Feature Importance (if applicable)
    feature_importances = {}
    classifier_step = best_pipeline.named_steps["classifier"]
    if hasattr(classifier_step, "feature_importances_"):
        for col, imp in zip(FEATURE_COLUMNS, classifier_step.feature_importances_):
            feature_importances[col] = round(float(imp), 4)
        print("\nFeature Importances:")
        for col, imp in sorted(feature_importances.items(), key=lambda x: x[1], reverse=True):
            print(f"  - {col}: {imp * 100:.2f}%")

    os.makedirs(output_model_dir, exist_ok=True)

    # Serialize complete bundle
    model_artifact_path = os.path.join(output_model_dir, "student_risk_model.joblib")
    bundle = {
        "model_name": best_model_name,
        "pipeline": best_pipeline,
        "feature_columns": FEATURE_COLUMNS,
        "label_mapping": LABEL_MAPPING,
        "inverse_label_mapping": INVERSE_LABEL_MAPPING,
        "risk_weights": [15.0, 45.0, 72.0, 93.0], # Expected score multipliers per class
        "metrics": {
            "accuracy": test_accuracy,
            "f1_macro": test_f1_macro,
            "f1_weighted": test_f1_weighted,
            "roc_auc_ovr": roc_auc_ovr,
        }
    }
    joblib.dump(bundle, model_artifact_path)
    print(f"\n--> Model bundle serialized successfully to: {model_artifact_path}")

    # Save metrics JSON
    metrics_path = os.path.join(output_model_dir, "model_metrics.json")
    metrics_data = {
        "model_name": best_model_name,
        "cross_validation_results": cv_results,
        "test_accuracy": test_accuracy,
        "test_f1_macro": test_f1_macro,
        "test_f1_weighted": test_f1_weighted,
        "roc_auc_ovr": roc_auc_ovr,
        "confusion_matrix": conf_matrix,
        "classification_report": cls_report,
        "feature_importances": feature_importances,
    }
    with open(metrics_path, "w", encoding="utf-8") as f:
        json.dump(metrics_data, f, indent=2)
    print(f"--> Detailed performance metrics saved to: {metrics_path}")


if __name__ == "__main__":
    ml_root = os.path.dirname(os.path.abspath(__file__))
    csv_file = os.path.join(ml_root, "datasets", "student_risk_dataset.csv")
    models_dir = os.path.join(ml_root, "models")
    train_and_evaluate_models(csv_file, models_dir)
