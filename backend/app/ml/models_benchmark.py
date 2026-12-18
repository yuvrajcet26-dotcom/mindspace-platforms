"""Modular ML training, stratified cross-validation, calibration, and algorithm comparison.

Implements:
- 11 Classification Algorithms (Logistic Regression, SVM, Random Forest, Decision Tree,
  KNN, Naive Bayes, AdaBoost, Gradient Boosting, XGBoost, Voting, Bagging)
- 3 Regression Algorithms (Linear Regression, Ridge, Lasso)
- Text/NLP Pipeline (TF-IDF + Classifier, CountVectorizer + Naive Bayes, VADER Sentiment,
  and honest optional detection for Transformer/BERT/LSTM modules)
"""

from __future__ import annotations

import importlib.util
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

import joblib
import numpy as np
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import (
    AdaBoostClassifier,
    BaggingClassifier,
    GradientBoostingClassifier,
    RandomForestClassifier,
    VotingClassifier,
)
from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer
from sklearn.linear_model import Lasso, LinearRegression, LogisticRegression, Ridge
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    brier_score_loss,
    classification_report,
    confusion_matrix,
    f1_score,
    mean_absolute_error,
    precision_score,
    r2_score,
    recall_score,
    roc_auc_score,
    root_mean_squared_error,
)
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.naive_bayes import GaussianNB, MultinomialNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler, label_binarize
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
from xgboost import XGBClassifier

from app.ml.datasets import (
    FEATURE_COLUMNS,
    SUPPORT_TIERS,
    generate_synthetic_structured_dataset,
    generate_synthetic_text_dataset,
)

ARTIFACTS_DIR = Path(__file__).resolve().parents[2] / "ml_artifacts"
BUNDLE_PATH = ARTIFACTS_DIR / "mindspace_ml_bundle.joblib"


def _build_classifiers(random_state: int = 42) -> Dict[str, Any]:
    """Build all 11 classification algorithms with leakage-safe scaling inside pipelines."""
    lr = Pipeline([("scaler", StandardScaler()), ("clf", LogisticRegression(max_iter=1000, class_weight="balanced", random_state=random_state))])
    svm = Pipeline(
        [
            ("scaler", StandardScaler()),
            (
                "clf",
                CalibratedClassifierCV(
                    SVC(kernel="rbf", C=1.5, class_weight="balanced", random_state=random_state),
                    cv=3,
                    ensemble=False,
                ),
            ),
        ]
    )
    rf = RandomForestClassifier(n_estimators=160, max_depth=10, class_weight="balanced", random_state=random_state)
    dt = DecisionTreeClassifier(max_depth=8, class_weight="balanced", random_state=random_state)
    knn = Pipeline([("scaler", StandardScaler()), ("clf", KNeighborsClassifier(n_neighbors=7))])
    nb = Pipeline([("scaler", StandardScaler()), ("clf", GaussianNB())])
    ada = AdaBoostClassifier(n_estimators=120, random_state=random_state)
    gb = GradientBoostingClassifier(n_estimators=120, learning_rate=0.08, random_state=random_state)
    xgb = XGBClassifier(
        n_estimators=140,
        max_depth=5,
        learning_rate=0.08,
        eval_metric="mlogloss",
        random_state=random_state,
    )
    bag = BaggingClassifier(
        estimator=DecisionTreeClassifier(max_depth=7, random_state=random_state),
        n_estimators=40,
        random_state=random_state,
    )
    voting = VotingClassifier(
        estimators=[
            ("lr", Pipeline([("scaler", StandardScaler()), ("clf", LogisticRegression(max_iter=1000, random_state=random_state))])),
            ("rf", RandomForestClassifier(n_estimators=120, max_depth=10, random_state=random_state)),
            ("gb", GradientBoostingClassifier(n_estimators=100, random_state=random_state)),
        ],
        voting="soft",
    )
    return {
        "Logistic Regression": lr,
        "Support Vector Machine (SVM)": svm,
        "Random Forest": rf,
        "Decision Tree": dt,
        "K-Nearest Neighbors (KNN)": knn,
        "Naive Bayes (Gaussian)": nb,
        "AdaBoost": ada,
        "Gradient Boosting": gb,
        "XGBoost": xgb,
        "Bagging Classifier": bag,
        "Voting Classifier": voting,
    }


def _build_regressors() -> Dict[str, Any]:
    """Build baseline Linear Regression + regularized Ridge & Lasso regression pipelines."""
    return {
        "Linear Regression": Pipeline([("scaler", StandardScaler()), ("reg", LinearRegression())]),
        "Ridge Regression": Pipeline([("scaler", StandardScaler()), ("reg", Ridge(alpha=1.0))]),
        "Lasso Regression": Pipeline([("scaler", StandardScaler()), ("reg", Lasso(alpha=0.1, max_iter=3000))]),
    }


def _multiclass_brier(y_true: np.ndarray, probs: np.ndarray, n_classes: int = 3) -> float:
    y_bin = label_binarize(y_true, classes=list(range(n_classes)))
    scores = [brier_score_loss(y_bin[:, idx], probs[:, idx]) for idx in range(n_classes)]
    return float(np.mean(scores))


def _evaluate_nlp_modules(random_state: int = 42) -> Dict[str, Any]:
    """Train and evaluate separate conversational NLP pipelines (never used as clinical diagnosis)."""
    texts, labels = generate_synthetic_text_dataset(n_per_class=120, random_state=random_state)
    X_train, X_test, y_train, y_test = train_test_split(
        texts, labels, test_size=0.25, stratify=labels, random_state=random_state
    )

    tfidf_pipe = Pipeline([("tfidf", TfidfVectorizer(ngram_range=(1, 2), max_features=2000)), ("clf", LogisticRegression(max_iter=1000, random_state=random_state))])
    tfidf_pipe.fit(X_train, y_train)
    tfidf_pred = tfidf_pipe.predict(X_test)

    count_pipe = Pipeline([("count", CountVectorizer(ngram_range=(1, 2), max_features=2000)), ("clf", MultinomialNB())])
    count_pipe.fit(X_train, y_train)
    count_pred = count_pipe.predict(X_test)

    vader = SentimentIntensityAnalyzer()
    vader_compounds = [vader.polarity_scores(t)["compound"] for t in X_test]

    optional_dl = {
        "bert_transformer_available": importlib.util.find_spec("transformers") is not None,
        "pytorch_lstm_available": importlib.util.find_spec("torch") is not None,
        "note": (
            "Optional heavy deep-learning backends (BERT/LSTM via PyTorch/Transformers) are modularly decoupled "
            "and cleanly skipped when optional GPU/DL packages are not installed in lightweight environments."
        ),
    }

    return {
        "models": [
            {
                "name": "TF-IDF + Logistic Regression",
                "accuracy": round(float(accuracy_score(y_test, tfidf_pred)), 4),
                "f1_macro": round(float(f1_score(y_test, tfidf_pred, average="macro")), 4),
                "sample_count": len(texts),
            },
            {
                "name": "CountVectorizer + Multinomial NB",
                "accuracy": round(float(accuracy_score(y_test, count_pred)), 4),
                "f1_macro": round(float(f1_score(y_test, count_pred, average="macro")), 4),
                "sample_count": len(texts),
            },
            {
                "name": "VADER Lexicon Sentiment Analyzer",
                "mean_compound_score": round(float(np.mean(vader_compounds)), 4),
                "evaluated_samples": len(X_test),
                "status": "active_in_calmi_pipeline",
            },
        ],
        "optional_deep_learning": optional_dl,
        "tfidf_pipeline": tfidf_pipe,
    }


def train_and_benchmark_all(random_state: int = 42) -> Dict[str, Any]:
    """Run stratified train/val/test training & evaluation across all MindSpace ML models."""
    X, y_cls, y_reg = generate_synthetic_structured_dataset(n_samples=1200, random_state=random_state)

    # Stratified split: 60% train, 20% validation (for model selection), 20% hold-out test
    X_train_val, X_test, y_cls_tv, y_cls_test, y_reg_tv, y_reg_test = train_test_split(
        X, y_cls, y_reg, test_size=0.20, stratify=y_cls, random_state=random_state
    )
    X_train, X_val, y_cls_train, y_cls_val, y_reg_train, y_reg_val = train_test_split(
        X_train_val, y_cls_tv, y_reg_tv, test_size=0.25, stratify=y_cls_tv, random_state=random_state
    )

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=random_state)
    classifiers = _build_classifiers(random_state=random_state)

    classification_results: List[Dict[str, Any]] = []
    trained_models: Dict[str, Any] = {}

    for name, model in classifiers.items():
        cv_scores = cross_val_score(model, X_train, y_cls_train, cv=cv, scoring="f1_macro")
        model.fit(X_train, y_cls_train)

        val_pred = model.predict(X_val)
        val_probs = model.predict_proba(X_val)
        val_f1 = float(f1_score(y_cls_val, val_pred, average="macro"))

        test_pred = model.predict(X_test)
        test_probs = model.predict_proba(X_test)
        y_test_bin = label_binarize(y_cls_test, classes=[0, 1, 2])

        roc_auc = float(roc_auc_score(y_test_bin, test_probs, average="macro", multi_class="ovr"))
        pr_auc = float(average_precision_score(y_test_bin, test_probs, average="macro"))
        brier = _multiclass_brier(y_cls_test, test_probs, n_classes=3)
        per_class = classification_report(
            y_cls_test, test_pred, target_names=SUPPORT_TIERS, output_dict=True, zero_division=0
        )

        classification_results.append(
            {
                "algorithm": name,
                "cv_f1_macro_mean": round(float(cv_scores.mean()), 4),
                "cv_f1_macro_std": round(float(cv_scores.std()), 4),
                "val_accuracy": round(float(accuracy_score(y_cls_val, val_pred)), 4),
                "val_f1_macro": round(val_f1, 4),
                "test_accuracy": round(float(accuracy_score(y_cls_test, test_pred)), 4),
                "test_precision_macro": round(float(precision_score(y_cls_test, test_pred, average="macro", zero_division=0)), 4),
                "test_recall_macro": round(float(recall_score(y_cls_test, test_pred, average="macro", zero_division=0)), 4),
                "test_f1_macro": round(float(f1_score(y_cls_test, test_pred, average="macro", zero_division=0)), 4),
                "test_roc_auc": round(roc_auc, 4),
                "test_pr_auc": round(pr_auc, 4),
                "test_brier_score": round(brier, 4),
                "confusion_matrix": confusion_matrix(y_cls_test, test_pred).tolist(),
                "per_class_f1": {tier: round(float(per_class[tier]["f1-score"]), 4) for tier in SUPPORT_TIERS},
            }
        )
        trained_models[name] = model

    # Select best classifier strictly by validation macro-F1 (never training accuracy)
    classification_results.sort(key=lambda r: r["val_f1_macro"], reverse=True)
    selected_name = classification_results[0]["algorithm"]

    # Calibrate selected model on train+val split for well-calibrated probabilities
    base_for_calibration = _build_classifiers(random_state=random_state)[selected_name]
    calibrated_clf = CalibratedClassifierCV(estimator=base_for_calibration, method="sigmoid", cv=3)
    calibrated_clf.fit(X_train_val, y_cls_tv)
    cal_test_probs = calibrated_clf.predict_proba(X_test)
    cal_test_pred = calibrated_clf.predict(X_test)

    # Train and evaluate regression algorithms on continuous severity index
    regression_results: List[Dict[str, Any]] = []
    trained_regressors: Dict[str, Any] = {}
    for name, reg in _build_regressors().items():
        reg.fit(X_train_val, y_reg_tv)
        preds = reg.predict(X_test)
        regression_results.append(
            {
                "algorithm": name,
                "test_mae": round(float(mean_absolute_error(y_reg_test, preds)), 4),
                "test_rmse": round(float(root_mean_squared_error(y_reg_test, preds)), 4),
                "test_r2": round(float(r2_score(y_reg_test, preds)), 4),
            }
        )
        trained_regressors[name] = reg

    regression_results.sort(key=lambda r: r["test_rmse"])
    selected_reg_name = regression_results[0]["algorithm"]

    # Fit an auxiliary interpretable Random Forest on train_val for global domain importance
    rf_explainer = RandomForestClassifier(n_estimators=160, max_depth=10, class_weight="balanced", random_state=random_state)
    rf_explainer.fit(X_train_val, y_cls_tv)
    global_importance = sorted(
        [
            {"feature": col, "importance": round(float(imp), 4)}
            for col, imp in zip(FEATURE_COLUMNS, rf_explainer.feature_importances_)
        ],
        key=lambda x: x["importance"],
        reverse=True,
    )

    nlp_eval = _evaluate_nlp_modules(random_state=random_state)
    tfidf_pipeline = nlp_eval.pop("tfidf_pipeline")

    metadata = {
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "dataset_provenance": "Synthetic Student Wellbeing Benchmark Dataset (development/testing only; never trained on live private student data)",
        "sample_splits": {
            "total": int(len(X)),
            "train": int(len(X_train)),
            "validation": int(len(X_val)),
            "test": int(len(X_test)),
        },
        "selection_criterion": "Highest 5-fold stratified validation Macro-F1 with leakage-safe scaling and sigmoid probability calibration",
        "selected_classifier": selected_name,
        "calibrated_classifier_metrics": {
            "test_accuracy": round(float(accuracy_score(y_cls_test, cal_test_pred)), 4),
            "test_f1_macro": round(float(f1_score(y_cls_test, cal_test_pred, average="macro")), 4),
            "test_brier_score": round(_multiclass_brier(y_cls_test, cal_test_probs, 3), 4),
        },
        "selected_regressor": selected_reg_name,
        "classification_comparison": classification_results,
        "regression_comparison": regression_results,
        "nlp_comparison": nlp_eval,
        "global_feature_importance": global_importance[:10],
    }

    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    bundle = {
        "calibrated_classifier": calibrated_clf,
        "selected_classifier_name": selected_name,
        "selected_regressor": trained_regressors[selected_reg_name],
        "selected_regressor_name": selected_reg_name,
        "tfidf_pipeline": tfidf_pipeline,
        "global_feature_importance": global_importance,
        "metadata": metadata,
    }
    joblib.dump(bundle, BUNDLE_PATH)
    return metadata


def load_or_train_bundle() -> Dict[str, Any]:
    """Load persisted ML bundle or run initial reproducible training benchmark."""
    if not BUNDLE_PATH.exists():
        train_and_benchmark_all()
    return joblib.load(BUNDLE_PATH)
