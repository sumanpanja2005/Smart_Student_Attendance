"""
Comprehensive Unit & Integration Tests for ML Predictive Risk Engine
"""

import sys
import os
import unittest

# Ensure backend directory is in path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.services.ml_risk_service import MLRiskService
from app.schemas.ml import StudentRiskFeatures, StudentRiskPrediction


class TestMLRiskEngine(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle = MLRiskService.load_model()

    def test_01_model_loaded_successfully(self):
        self.assertIsNotNone(self.bundle, "Model bundle should load successfully")
        status = MLRiskService.get_status()
        self.assertEqual(status["status"], "ready")
        self.assertEqual(status["model_name"], "RandomForest")
        self.assertGreaterEqual(status["feature_count"], 8)
        print("\n  [PASS] test_01_model_loaded_successfully: Model is READY with RandomForest")

    def test_02_metrics_verification(self):
        metrics = MLRiskService.get_metrics()
        self.assertIn("test_accuracy", metrics)
        self.assertGreaterEqual(metrics["test_accuracy"], 0.95)
        self.assertGreaterEqual(metrics["test_f1_macro"], 0.95)
        self.assertIn("feature_importances", metrics)
        print(f"  [PASS] test_02_metrics_verification: Accuracy = {metrics['test_accuracy']*100:.1f}%, F1 = {metrics['test_f1_macro']:.4f}")

    def test_03_predict_low_risk_student(self):
        student = {
            "student_id": "STU-LOW-1",
            "overall_attendance_pct": 95.0,
            "recent_absence_streak": 0,
            "late_arrivals_count": 0,
            "subject_min_attendance": 90.0,
            "subject_attendance_std": 2.5,
            "internal_exam_score": 92.0,
            "assignment_completion_rate": 98.0,
            "trend_slope": 0.15,
        }
        res = MLRiskService.predict_risk(student)
        self.assertEqual(res["predicted_risk_level"], "LOW")
        self.assertLess(res["risk_score"], 35.0)
        self.assertGreaterEqual(res["confidence"], 0.80)
        self.assertIn("LOW", res["probabilities"])
        print(f"  [PASS] test_03_predict_low_risk_student: Level={res['predicted_risk_level']}, Score={res['risk_score']}")

    def test_04_predict_medium_risk_student(self):
        student = {
            "student_id": "STU-MED-1",
            "overall_attendance_pct": 78.0,
            "recent_absence_streak": 1,
            "late_arrivals_count": 2,
            "subject_min_attendance": 68.0,
            "subject_attendance_std": 7.0,
            "internal_exam_score": 65.0,
            "assignment_completion_rate": 72.0,
            "trend_slope": -0.10,
        }
        res = MLRiskService.predict_risk(student)
        self.assertEqual(res["predicted_risk_level"], "MEDIUM")
        self.assertGreaterEqual(res["risk_score"], 30.0)
        self.assertLess(res["risk_score"], 65.0)
        print(f"  [PASS] test_04_predict_medium_risk_student: Level={res['predicted_risk_level']}, Score={res['risk_score']}")

    def test_05_predict_high_risk_student(self):
        student = {
            "student_id": "STU-HIGH-1",
            "overall_attendance_pct": 62.0,
            "recent_absence_streak": 2,
            "late_arrivals_count": 4,
            "subject_min_attendance": 48.0,
            "subject_attendance_std": 11.0,
            "internal_exam_score": 45.0,
            "assignment_completion_rate": 55.0,
            "trend_slope": -0.45,
        }
        res = MLRiskService.predict_risk(student)
        self.assertEqual(res["predicted_risk_level"], "HIGH")
        self.assertGreaterEqual(res["risk_score"], 60.0)
        self.assertTrue(len(res["risk_factors"]) > 0)
        print(f"  [PASS] test_05_predict_high_risk_student: Level={res['predicted_risk_level']}, Score={res['risk_score']}, Factors={len(res['risk_factors'])}")

    def test_06_predict_critical_risk_student(self):
        student = {
            "student_id": "STU-CRIT-1",
            "overall_attendance_pct": 38.0,
            "recent_absence_streak": 4,
            "late_arrivals_count": 6,
            "subject_min_attendance": 22.0,
            "subject_attendance_std": 14.0,
            "internal_exam_score": 28.0,
            "assignment_completion_rate": 30.0,
            "trend_slope": -0.80,
        }
        res = MLRiskService.predict_risk(student)
        self.assertEqual(res["predicted_risk_level"], "CRITICAL")
        self.assertGreaterEqual(res["risk_score"], 80.0)
        print(f"  [PASS] test_06_predict_critical_risk_student: Level={res['predicted_risk_level']}, Score={res['risk_score']}")

    def test_07_batch_prediction(self):
        batch = [
            {
                "student_id": f"STU-BATCH-{i}",
                "overall_attendance_pct": 92.0 if i % 2 == 0 else 42.0,
                "recent_absence_streak": 0 if i % 2 == 0 else 4,
                "late_arrivals_count": 0 if i % 2 == 0 else 5,
                "subject_min_attendance": 88.0 if i % 2 == 0 else 30.0,
                "subject_attendance_std": 3.0,
                "internal_exam_score": 85.0 if i % 2 == 0 else 35.0,
                "assignment_completion_rate": 90.0 if i % 2 == 0 else 40.0,
                "trend_slope": 0.1 if i % 2 == 0 else -0.5,
            }
            for i in range(10)
        ]
        results = MLRiskService.predict_batch(batch)
        self.assertEqual(len(results), 10)
        for i, res in enumerate(results):
            expected_level = "LOW" if i % 2 == 0 else "CRITICAL"
            self.assertEqual(res["predicted_risk_level"], expected_level)
        print(f"  [PASS] test_07_batch_prediction: Evaluated 10 student profiles successfully")


if __name__ == "__main__":
    unittest.main()
