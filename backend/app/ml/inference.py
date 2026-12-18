"""Live ML inference and Explainable AI (XAI) contribution engine."""

from __future__ import annotations

from typing import Any, Dict, List

import numpy as np
import pandas as pd

from app.ml.datasets import FEATURE_COLUMNS, FEATURE_LABELS, SUPPORT_TIERS
from app.ml.models_benchmark import load_or_train_bundle
from app.pipeline.processor import MindSpaceDataPipeline

_pipeline = MindSpaceDataPipeline()


def predict_structured_wellbeing(feature_map: Dict[str, float]) -> Dict[str, Any]:
    """Run calibrated ML classification, regression, and per-domain XAI contributions."""
    bundle = load_or_train_bundle()
    clf = bundle["calibrated_classifier"]
    reg = bundle["selected_regressor"]
    global_imp = {row["feature"]: row["importance"] for row in bundle["global_feature_importance"]}

    ordered = {col: float(feature_map.get(col, 0.0)) for col in FEATURE_COLUMNS}
    X_df = pd.DataFrame([ordered], columns=FEATURE_COLUMNS)

    probs = clf.predict_proba(X_df)[0]
    pred_idx = int(np.argmax(probs))
    pred_tier = SUPPORT_TIERS[pred_idx]
    continuous_est = float(np.clip(reg.predict(X_df)[0], 0.0, 45.0))

    # Explainable domain drivers: combine normalized item load with learned global model importance
    contributions: List[Dict[str, Any]] = []
    for col in FEATURE_COLUMNS:
        val = ordered[col]
        norm_val = val if col.endswith("_norm") else val / 3.0
        imp = global_imp.get(col, 0.05)
        driver_score = round(float(norm_val * imp * 100), 2)
        if norm_val >= 0.33:
            contributions.append(
                {
                    "feature": col,
                    "label": FEATURE_LABELS.get(col, col),
                    "reported_load": round(float(norm_val), 2),
                    "importance_weight": round(float(imp), 4),
                    "contribution_index": driver_score,
                }
            )
    contributions.sort(key=lambda c: c["contribution_index"], reverse=True)

    return {
        "model_name": bundle["selected_classifier_name"],
        "regressor_name": bundle["selected_regressor_name"],
        "predicted_support_tier": pred_tier,
        "continuous_distress_index": round(continuous_est, 2),
        "probabilities": {tier: round(float(p), 4) for tier, p in zip(SUPPORT_TIERS, probs)},
        "xai_top_drivers": contributions[:5],
        "is_diagnostic": False,
        "disclaimer": (
            "This automated reflection supports wellbeing routing and personalized self-help only. "
            "It is not a clinical diagnosis."
        ),
    }


def analyze_text_signals(text: str) -> Dict[str, Any]:
    """Analyze conversational text using the NLP pipeline + TF-IDF stress classifier + VADER."""
    report = _pipeline.process_chat_text(text)
    if not report.valid:
        return {
            "sentiment_label": "neutral",
            "sentiment_score": 0.0,
            "nlp_theme": "general_support",
            "probabilities": {},
            "pipeline_stages": report.stages_executed,
        }

    bundle = load_or_train_bundle()
    tfidf_pipe = bundle["tfidf_pipeline"]
    cleaned = report.cleaned_text or ""
    probs = tfidf_pipe.predict_proba([cleaned])[0]
    classes = list(tfidf_pipe.classes_)
    pred_theme = classes[int(np.argmax(probs))]

    compound = report.features.get("vader_compound", 0.0)
    if compound >= 0.2:
        sentiment_label = "positive"
    elif compound <= -0.2:
        sentiment_label = "negative"
    else:
        sentiment_label = "neutral"

    return {
        "sentiment_label": sentiment_label,
        "sentiment_score": round(float(compound), 4),
        "nlp_theme": str(pred_theme),
        "probabilities": {str(c): round(float(p), 4) for c, p in zip(classes, probs)},
        "pipeline_stages": report.stages_executed,
        "is_diagnostic": False,
    }
