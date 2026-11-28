import logging
from typing import Dict, Any, List
from fastapi import APIRouter, Depends, HTTPException, status
from app.api.deps import get_current_user, require_role
from app.schemas.ml import (
    StudentRiskFeatures,
    StudentRiskPrediction,
    BatchRiskPredictRequest,
    BatchRiskPredictResponse,
    MLModelStatusResponse,
)
from app.services.ml_risk_service import MLRiskService

logger = logging.getLogger("uvicorn.error")

router = APIRouter(prefix="/ml", tags=["ML Predictive Risk Engine"])


@router.get(
    "/status",
    response_model=MLModelStatusResponse,
    summary="Get status and metadata of the predictive ML model",
)
def get_ml_status():
    """Returns the operational status, algorithm name, and metrics of the loaded model."""
    status_dict = MLRiskService.get_status()
    return status_dict


@router.get(
    "/metrics",
    summary="Get detailed evaluation metrics of the trained ML model",
)
def get_ml_metrics(
    current_user: dict = Depends(get_current_user),
):
    """Returns test accuracy, F1-scores, confusion matrix, and feature importances."""
    metrics = MLRiskService.get_metrics()
    if not metrics:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Model metrics are not available. Ensure model training has completed.",
        )
    return metrics


@router.post(
    "/predict-risk",
    response_model=StudentRiskPrediction,
    summary="Predict early-warning risk level and score for a single student profile",
)
def predict_student_risk(
    payload: StudentRiskFeatures,
    current_user: dict = Depends(get_current_user),
):
    """
    Evaluates attendance percentage, absence streak, tardiness, grades, and engagement
    to produce a calibrated risk level (LOW/MEDIUM/HIGH/CRITICAL) and continuous risk score.
    """
    try:
        data = payload.model_dump()
        result = MLRiskService.predict_risk(data)
        return result
    except RuntimeError as re:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(re))
    except Exception as e:
        logger.error(f"Inference error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Inference failed: {str(e)}",
        )


@router.post(
    "/batch-predict-risk",
    response_model=BatchRiskPredictResponse,
    summary="Batch predict risk levels for multiple student profiles",
)
def batch_predict_student_risk(
    payload: BatchRiskPredictRequest,
    current_user: dict = Depends(get_current_user),
):
    """Evaluates multiple student profiles simultaneously."""
    try:
        items = [s.model_dump() for s in payload.students]
        results = MLRiskService.predict_batch(items)
        return {
            "total_evaluated": len(results),
            "predictions": results,
        }
    except RuntimeError as re:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(re))
    except Exception as e:
        logger.error(f"Batch inference error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Batch inference failed: {str(e)}",
        )
