"""Machine Learning comparison, validation metrics, and inference REST APIs."""

from __future__ import annotations

from typing import Dict

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.core.security import get_current_user, require_roles
from app.ml.inference import analyze_text_signals, predict_structured_wellbeing
from app.ml.models_benchmark import load_or_train_bundle, train_and_benchmark_all
from app.models.user import User

router = APIRouter(prefix="/ml", tags=["Machine Learning Engine"])


class StructuredPredictRequest(BaseModel):
    features: Dict[str, float] = Field(default_factory=dict)


class TextPredictRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=2000)


@router.get("/benchmark")
def get_ml_benchmark(current_user: User = Depends(get_current_user)):
    """Return actual measured stratified CV/validation/test comparison across all ML/NLP models."""
    bundle = load_or_train_bundle()
    return bundle["metadata"]


@router.post("/train")
def retrain_models(current_user: User = Depends(require_roles(["org_admin"]))):
    """Trigger reproducible stratified retraining on the synthetic benchmark dataset."""
    return train_and_benchmark_all(random_state=42)


@router.post("/predict/structured")
def predict_structured(
    payload: StructuredPredictRequest,
    current_user: User = Depends(get_current_user),
):
    """Predict operational support routing tier, continuous estimate, and XAI drivers."""
    return predict_structured_wellbeing(payload.features)


@router.post("/predict/text")
def predict_text(
    payload: TextPredictRequest,
    current_user: User = Depends(get_current_user),
):
    """Run NLP sentiment + TF-IDF theme signals on text (non-diagnostic)."""
    return analyze_text_signals(payload.text)
