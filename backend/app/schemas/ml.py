from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field


class StudentRiskFeatures(BaseModel):
    student_id: Optional[str] = Field(default=None, description="Identifier for the student (e.g. STU-1001)")
    overall_attendance_pct: float = Field(..., ge=0.0, le=100.0, description="Overall attendance percentage")
    recent_absence_streak: int = Field(default=0, ge=0, le=10, description="Absences in recent 5 sessions")
    late_arrivals_count: int = Field(default=0, ge=0, description="Number of late arrivals recorded")
    subject_min_attendance: float = Field(..., ge=0.0, le=100.0, description="Minimum attendance in any individual subject")
    subject_attendance_std: float = Field(default=0.0, ge=0.0, description="Std dev of attendance across subjects")
    internal_exam_score: float = Field(default=75.0, ge=0.0, le=100.0, description="Average score in internal assessments (0-100)")
    assignment_completion_rate: float = Field(default=80.0, ge=0.0, le=100.0, description="Percentage of assignments submitted on time")
    trend_slope: float = Field(default=0.0, description="Direction of attendance trend (-1.0 to 1.0)")


class StudentRiskPrediction(BaseModel):
    student_id: Optional[str] = None
    predicted_risk_level: str = Field(..., description="Risk tier: LOW, MEDIUM, HIGH, or CRITICAL")
    risk_score: float = Field(..., ge=0.0, le=100.0, description="Expected continuous risk index (0-100)")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Model prediction confidence")
    probabilities: Dict[str, float] = Field(..., description="Class probability distribution")
    risk_factors: List[str] = Field(default_factory=list, description="Explainable primary risk contributors")


class BatchRiskPredictRequest(BaseModel):
    students: List[StudentRiskFeatures]


class BatchRiskPredictResponse(BaseModel):
    total_evaluated: int
    predictions: List[StudentRiskPrediction]


class MLModelStatusResponse(BaseModel):
    status: str
    model_name: Optional[str] = None
    model_type: Optional[str] = None
    feature_count: Optional[int] = None
    features: Optional[List[str]] = None
    metrics: Optional[Dict[str, Any]] = None
