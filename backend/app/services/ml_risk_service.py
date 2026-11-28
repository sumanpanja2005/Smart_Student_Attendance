import os
import json
import logging
from typing import Dict, Any, List, Optional
import numpy as np

logger = logging.getLogger("uvicorn.error")

_model_bundle = None
_metrics_data = None


class MLRiskService:
    @classmethod
    def _get_model_paths(cls) -> tuple[str, str]:
        # Walk up from backend/app/services to project root
        base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
        model_path = os.path.join(base_dir, "ml", "models", "student_risk_model.joblib")
        metrics_path = os.path.join(base_dir, "ml", "models", "model_metrics.json")
        return model_path, metrics_path

    @classmethod
    def load_model(cls) -> Optional[dict]:
        global _model_bundle, _metrics_data
        if _model_bundle is not None:
            return _model_bundle

        model_path, metrics_path = cls._get_model_paths()
        if not os.path.exists(model_path):
            logger.warning(f"ML Risk Model artifact not found at: {model_path}")
            return None

        try:
            import joblib
            _model_bundle = joblib.load(model_path)
            logger.info(f"Loaded ML Risk Model successfully from: {model_path}")
        except Exception as e:
            logger.error(f"Failed to load ML Risk Model artifact: {e}")
            return None

        if os.path.exists(metrics_path):
            try:
                with open(metrics_path, "r", encoding="utf-8") as f:
                    _metrics_data = json.load(f)
            except Exception as e:
                logger.warning(f"Could not load ML metrics file: {e}")

        return _model_bundle

    @classmethod
    def get_status(cls) -> dict:
        bundle = cls.load_model()
        if bundle is None:
            return {
                "status": "unavailable",
                "message": "Model artifact has not been trained or loaded.",
            }

        return {
            "status": "ready",
            "model_name": bundle.get("model_name", "Unknown"),
            "model_type": str(type(bundle["pipeline"].named_steps["classifier"]).__name__),
            "feature_count": len(bundle.get("feature_columns", [])),
            "features": bundle.get("feature_columns", []),
            "metrics": bundle.get("metrics", {}),
        }

    @classmethod
    def get_metrics(cls) -> dict:
        global _metrics_data
        if _metrics_data is None:
            _, metrics_path = cls._get_model_paths()
            if os.path.exists(metrics_path):
                with open(metrics_path, "r", encoding="utf-8") as f:
                    _metrics_data = json.load(f)
        return _metrics_data or {}

    @classmethod
    def generate_risk_factors(cls, data: dict) -> List[str]:
        factors = []
        overall = float(data.get("overall_attendance_pct", 100.0))
        recent_absences = int(data.get("recent_absence_streak", 0))
        late_count = int(data.get("late_arrivals_count", 0))
        subject_min = float(data.get("subject_min_attendance", 100.0))
        internal_score = float(data.get("internal_exam_score", 100.0))
        completion_rate = float(data.get("assignment_completion_rate", 100.0))
        trend = float(data.get("trend_slope", 0.0))

        if overall < 65.0:
            factors.append(f"Critical attendance deficit: Overall attendance is only {overall:.1f}% (below 65%).")
        elif overall < 75.0:
            factors.append(f"Attendance warning: Overall attendance is {overall:.1f}% (below required 75%).")

        if recent_absences >= 3:
            factors.append(f"High recent absenteeism: {recent_absences} absences in the last 5 sessions.")
        elif recent_absences >= 2:
            factors.append(f"Emerging absence streak: {recent_absences} absences recorded recently.")

        if late_count >= 3:
            factors.append(f"Chronic tardiness: {late_count} late arrivals recorded.")

        if subject_min < 65.0:
            factors.append(f"Severe single-subject vulnerability: Minimum course attendance is {subject_min:.1f}%.")

        if internal_score < 50.0:
            factors.append(f"Academic distress: Internal assessment average is failing at {internal_score:.1f}%.")
        elif internal_score < 65.0:
            factors.append(f"Borderline academic performance: Internal assessment average is {internal_score:.1f}%.")

        if completion_rate < 60.0:
            factors.append(f"Low engagement: Assignment completion rate is only {completion_rate:.1f}%.")

        if trend < -0.2:
            factors.append("Declining trajectory: Negative attendance momentum observed over recent weeks.")

        if not factors:
            factors.append("Healthy performance: Attendance and academic indicators are within good standing.")

        return factors

    @classmethod
    def predict_risk(cls, student_data: dict) -> dict:
        bundle = cls.load_model()
        if bundle is None:
            raise RuntimeError("ML Risk Model is not loaded. Train the model first.")

        pipeline = bundle["pipeline"]
        feature_cols = bundle["feature_columns"]
        inverse_labels = bundle["inverse_label_mapping"]
        risk_weights = bundle.get("risk_weights", [15.0, 45.0, 72.0, 93.0])

        # Prepare feature dataframe with column names
        import pandas as pd
        row_dict = {col: float(student_data.get(col, 0.0)) for col in feature_cols}
        X = pd.DataFrame([row_dict], columns=feature_cols)

        # Inferences
        pred_class_idx = int(pipeline.predict(X)[0])
        pred_probs = pipeline.predict_proba(X)[0]

        predicted_label = inverse_labels.get(pred_class_idx, "UNKNOWN")
        confidence = float(np.max(pred_probs))

        probabilities = {
            inverse_labels.get(i, str(i)): round(float(prob), 4)
            for i, prob in enumerate(pred_probs)
        }

        # Expected risk score from probability weights
        expected_score = float(np.dot(pred_probs, risk_weights))
        expected_score = min(100.0, max(0.0, round(expected_score, 1)))

        risk_factors = cls.generate_risk_factors(student_data)

        return {
            "student_id": student_data.get("student_id"),
            "predicted_risk_level": predicted_label,
            "risk_score": expected_score,
            "confidence": round(confidence, 4),
            "probabilities": probabilities,
            "risk_factors": risk_factors,
        }

    @classmethod
    def predict_batch(cls, students: List[dict]) -> List[dict]:
        return [cls.predict_risk(s) for s in students]
