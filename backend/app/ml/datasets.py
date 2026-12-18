"""Synthetic student wellbeing dataset generators for development, validation, and testing.

Note: Synthetic datasets are strictly isolated from live user answers and always labeled synthetic.
"""

from __future__ import annotations

from typing import List, Tuple

import numpy as np
import pandas as pd

FEATURE_COLUMNS: List[str] = [
    "interest_loss",
    "low_mood",
    "sleep_disruption",
    "low_energy",
    "appetite_change",
    "self_criticism",
    "concentration_issue",
    "psychomotor_shift",
    "feeling_tense",
    "uncontrollable_worry",
    "multi_worry",
    "trouble_relaxing",
    "restlessness",
    "irritability",
    "fear_anticipation",
    "study_hours_norm",
    "sleep_regularity_norm",
]

FEATURE_LABELS: dict[str, str] = {
    "interest_loss": "Interest & Enjoyment",
    "low_mood": "Mood Balance",
    "sleep_disruption": "Sleep Routine",
    "low_energy": "Daily Energy",
    "appetite_change": "Eating Routine",
    "self_criticism": "Self-Compassion",
    "concentration_issue": "Study Focus & Concentration",
    "psychomotor_shift": "Daily Pace & Restlessness",
    "feeling_tense": "Pre-Task Tension",
    "uncontrollable_worry": "Worry Control",
    "multi_worry": "Overlapping Academic/Life Worries",
    "trouble_relaxing": "Ability to Unwind",
    "restlessness": "Physical Restlessness",
    "irritability": "Frustration Tolerance",
    "fear_anticipation": "Exam/Event Anticipation",
    "study_hours_norm": "Academic Workload Pressure",
    "sleep_regularity_norm": "Sleep Schedule Irregularity",
}

SUPPORT_TIERS = ["LOW", "MODERATE", "HIGH"]


def generate_synthetic_structured_dataset(
    n_samples: int = 1200,
    random_state: int = 42,
) -> Tuple[pd.DataFrame, np.ndarray, np.ndarray]:
    """Generate a realistic imbalanced student wellbeing benchmark dataset (SYNTHETIC ONLY).

    Returns:
        X: Feature matrix (n_samples, 17)
        y_class: Support tier indices (0=LOW, 1=MODERATE, 2=HIGH)
        y_continuous: Continuous stress/distress index (0.0 - 45.0)
    """
    rng = np.random.default_rng(random_state)

    # Realistic college population skew: ~52% LOW, ~34% MODERATE, ~14% HIGH
    latent_archetype = rng.choice([0, 1, 2], size=n_samples, p=[0.52, 0.34, 0.14])

    rows = []
    continuous_targets = []
    class_targets = []

    for tier in latent_archetype:
        if tier == 0:
            probs = [0.62, 0.27, 0.08, 0.03]
            study_p = rng.beta(2.2, 4.0)
            sleep_irr = rng.beta(2.0, 4.5)
        elif tier == 1:
            probs = [0.22, 0.41, 0.26, 0.11]
            study_p = rng.beta(3.5, 2.5)
            sleep_irr = rng.beta(3.4, 2.6)
        else:
            probs = [0.07, 0.20, 0.38, 0.35]
            study_p = rng.beta(5.0, 2.0)
            sleep_irr = rng.beta(5.2, 1.8)

        items = rng.choice([0, 1, 2, 3], size=15, p=probs).astype(float)
        # Add realistic non-linear interaction & measurement noise
        composite = float(items.sum() + 2.2 * study_p + 2.5 * sleep_irr + rng.normal(0, 1.6))
        composite = float(np.clip(composite, 0.0, 45.0))

        # Operational label derived with slight boundary overlap to mirror real survey noise
        if composite < 14.5:
            y_cls = 0
        elif composite < 27.0:
            y_cls = 1
        else:
            y_cls = 2

        rows.append(list(items) + [round(float(study_p), 4), round(float(sleep_irr), 4)])
        continuous_targets.append(round(composite, 3))
        class_targets.append(y_cls)

    X = pd.DataFrame(rows, columns=FEATURE_COLUMNS)
    return X, np.array(class_targets, dtype=int), np.array(continuous_targets, dtype=float)


def generate_synthetic_text_dataset(
    n_per_class: int = 120,
    random_state: int = 42,
) -> Tuple[List[str], List[str]]:
    """Generate synthetic bilingual/student conversational text samples for NLP model benchmarking."""
    rng = np.random.default_rng(random_state)

    templates = {
        "calm_positive": [
            "Finished my assignment early and feeling balanced today",
            "Had a good walk on campus and slept well last night",
            "Taking small breaks between lectures really helped my focus",
            "Feeling hopeful and calm before this week's classes",
            "आज पढ़ाई अच्छी रही और मन काफी शांत महसूस हो रहा है",
        ],
        "academic_stress": [
            "I feel so overwhelmed with upcoming deadlines and exams",
            "Too many lab submissions and presentations this week, feeling tense",
            "My mind keeps wandering while studying and I cannot relax",
            "Tired even after sleeping because of constant exam worry",
            "परीक्षा और असाइनमेंट का बहुत तनाव लग रहा है, ध्यान नहीं लग पा रहा",
        ],
        "emotional_distress": [
            "Feeling very low, lonely, and exhausted from everything lately",
            "Nothing feels enjoyable anymore and I feel disappointed in myself",
            "Everything feels like too much and I struggle to get through the day",
            "I feel hopeless about catching up with classes and sleep",
            "बहुत उदास और थका हुआ महसूस हो रहा है, किसी काम में मन नहीं लग रहा",
        ],
    }

    modifiers = ["", " honestly.", " right now.", " this semester.", " lately."]
    texts: List[str] = []
    labels: List[str] = []
    for label, phrases in templates.items():
        for _ in range(n_per_class):
            base = str(rng.choice(phrases))
            mod = str(rng.choice(modifiers))
            texts.append(f"{base}{mod}".strip())
            labels.append(label)

    return texts, labels
