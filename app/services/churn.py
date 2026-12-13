"""Small, explainable demo churn model trained on the bundled synthetic data."""

from datetime import date, datetime, timezone

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score
import shap
from sklearn.model_selection import train_test_split
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models import ChurnResult, Donor

MODEL_VERSION = "synthetic-random-forest-v1-shap"
FEATURE_LABELS = {
    "tenure_months": "Lang donorhistorik",
    "regular_amount": "Fast donationsbeløb",
    "is_monthly": "Månedlig donation",
    "donation_count": "Antal gennemførte donationer",
    "average_donation": "Gennemsnitligt donationsbeløb",
    "donation_std": "Variation i donationsbeløb",
    "days_since_last_donation": "Dage siden seneste donation",
    "interaction_count": "Antal interaktioner",
    "days_since_last_interaction": "Dage siden seneste interaktion",
    "complaint_count": "Registrerede klager",
    "payment_reminder_count": "Betalingspåmindelser",
}

FEATURE_NAMES = [
    "tenure_months",
    "regular_amount",
    "is_monthly",
    "donation_count",
    "average_donation",
    "donation_std",
    "days_since_last_donation",
    "interaction_count",
    "days_since_last_interaction",
    "complaint_count",
    "payment_reminder_count",
]


def _days_since(value: date | datetime | None, today: date) -> int:
    if value is None:
        return 3650
    event_date = value.date() if isinstance(value, datetime) else value
    return max((today - event_date).days, 0)


def donor_features(donor: Donor, today: date | None = None) -> dict[str, float]:
    """Build model features from donor behavior without using the churn label."""
    reference_date = today or date.today()
    donations = sorted(
        donor.donations,
        key=lambda item: item.donation_date or date.min,
    )
    interactions = [item for item in donor.interactions if item.occurred_at]
    amounts = np.array([float(item.amount) for item in donations], dtype=float)
    last_donation = donations[-1].donation_date if donations else None
    last_interaction = max((item.occurred_at for item in interactions), default=None)
    donor_since = donor.donor_since
    tenure_days = max((reference_date - donor_since).days, 0) if donor_since else 0
    return {
        "tenure_months": tenure_days / 30.4375,
        "regular_amount": float(donor.regular_amount or 0),
        "is_monthly": float((donor.payment_frequency or "").lower() == "monthly"),
        "donation_count": float(len(donations)),
        "average_donation": float(amounts.mean()) if amounts.size else 0.0,
        "donation_std": float(amounts.std()) if amounts.size else 0.0,
        "days_since_last_donation": float(_days_since(last_donation, reference_date)),
        "interaction_count": float(len(interactions)),
        "days_since_last_interaction": float(
            _days_since(last_interaction, reference_date)
        ),
        "complaint_count": float(
            sum(item.interaction_type.lower() == "complaint" for item in interactions)
        ),
        "payment_reminder_count": float(
            sum(
                item.interaction_type.lower() == "payment_reminder"
                for item in interactions
            )
        ),
    }


def _load_donors(db: Session) -> list[Donor]:
    statement = select(Donor).options(
        selectinload(Donor.donations),
        selectinload(Donor.interactions),
        selectinload(Donor.agreements),
    )
    return list(db.scalars(statement).unique().all())


def _label(donor: Donor) -> int | None:
    """1 means cancelled; 0 means active. Unknown statuses are excluded."""
    statuses = {agreement.status.lower() for agreement in donor.agreements}
    if "cancelled" in statuses or donor.status.lower() in {"inactive", "cancelled"}:
        return 1
    if "active" in statuses and donor.status.lower() == "active":
        return 0
    return None


def train_churn_model(
    db: Session,
) -> tuple[RandomForestClassifier, dict[str, float | int]]:
    donors = _load_donors(db)
    labelled = [(donor, _label(donor)) for donor in donors]
    labelled = [(donor, label) for donor, label in labelled if label is not None]
    if len(labelled) < 20:
        raise ValueError(
            "Der skal være mindst 20 donorer med kendt status "
            "for at træne demo-modellen."
        )

    x = np.array(
        [[*donor_features(donor).values()] for donor, _ in labelled],
        dtype=float,
    )
    y = np.array([label for _, label in labelled], dtype=int)
    classes, counts = np.unique(y, return_counts=True)
    if len(classes) != 2 or counts.min() < 2:
        raise ValueError(
            "Modellen kræver både aktive og opsagte donorer (mindst 2 i hver gruppe)."
        )

    x_train, x_test, y_train, y_test = train_test_split(
        x, y, test_size=0.25, random_state=42, stratify=y
    )
    evaluation_model = RandomForestClassifier(
        n_estimators=200,
        max_depth=5,
        min_samples_leaf=2,
        class_weight="balanced",
        random_state=42,
    )
    evaluation_model.fit(x_train, y_train)
    predicted = evaluation_model.predict(x_test)
    metrics = {
        "training_records": int(len(labelled)),
        "cancelled_records": int((y == 1).sum()),
        "active_records": int((y == 0).sum()),
        "accuracy": float(accuracy_score(y_test, predicted)),
        "precision": float(precision_score(y_test, predicted, zero_division=0)),
        "recall": float(recall_score(y_test, predicted, zero_division=0)),
        "f1_score": float(f1_score(y_test, predicted, zero_division=0)),
    }

    final_model = RandomForestClassifier(
        n_estimators=200,
        max_depth=5,
        min_samples_leaf=2,
        class_weight="balanced",
        random_state=42,
    )
    final_model.fit(x, y)
    return final_model, metrics


def _risk_level(probability: float) -> str:
    if probability >= 0.65:
        return "high"
    if probability >= 0.35:
        return "medium"
    return "low"


def _shap_explanation(
    model: RandomForestClassifier, feature_row: np.ndarray, background: np.ndarray
) -> tuple[float, list[dict], list[dict]]:
    """Return real TreeSHAP contributions for the cancelled (class=1) output.

    Positive SHAP values push the model toward churn; negative values push it
    away from churn. Values are in probability units for this model output.
    """
    explainer = shap.TreeExplainer(
        model,
        data=background,
        model_output="probability",
        feature_perturbation="interventional",
    )
    explanation = explainer(feature_row)
    values = np.asarray(explanation.values)
    base_values = np.asarray(explanation.base_values)

    churn_class_index = list(model.classes_).index(1)
    if values.ndim == 3:
        contributions = values[0, :, churn_class_index]
    elif values.ndim == 2:
        contributions = values[0]
    else:
        raise ValueError("SHAP returnerede en uventet form på forklaringen.")

    if base_values.ndim == 2:
        base_value = float(base_values[0, churn_class_index])
    elif base_values.ndim == 1:
        base_value = (
            float(base_values[churn_class_index])
            if base_values.size > 1
            else float(base_values[0])
        )
    else:
        base_value = float(base_values)

    details = []
    for feature_name, contribution in zip(FEATURE_NAMES, contributions, strict=True):
        details.append(
            {
                "feature": feature_name,
                "label": FEATURE_LABELS[feature_name],
                "shap_value": round(float(contribution), 5),
                "direction": "increases_churn" if contribution > 0 else "reduces_churn",
            }
        )

    positive = sorted(
        (item for item in details if item["shap_value"] > 0),
        key=lambda item: item["shap_value"],
        reverse=True,
    )[:3]
    negative = sorted(
        (item for item in details if item["shap_value"] < 0),
        key=lambda item: item["shap_value"],
    )[:3]
    return round(base_value, 5), positive, negative


def calculate_predictions(db: Session) -> tuple[dict[str, float | int], list[dict]]:
    model, metrics = train_churn_model(db)
    donors = _load_donors(db)
    predictions = []
    background = np.array(
        [list(donor_features(donor).values()) for donor in donors], dtype=float
    )
    churn_index = list(model.classes_).index(1)
    for donor in donors:
        feature_values = donor_features(donor)
        vector = np.array([list(feature_values.values())], dtype=float)
        probability = float(model.predict_proba(vector)[0][churn_index])
        level = _risk_level(probability)
        shap_base, positive_factors, negative_factors = _shap_explanation(
            model, vector, background
        )
        calculated_at = datetime.now(timezone.utc)
        explanation_parts = [
            f"{item['label']} ({item['shap_value']:+.3f})"
            for item in positive_factors + negative_factors
        ]
        result = ChurnResult(
            donor_id=donor.id,
            score=round(probability, 4),
            risk_level=level,
            explanation="; ".join(explanation_parts),
            model_version=MODEL_VERSION,
            calculated_at=calculated_at,
        )
        db.add(result)
        predictions.append(
            {
                "donor_id": donor.id,
                "donor_name": donor.full_name,
                "churn_probability": round(probability, 4),
                "risk_level": level,
                "positive_factors": positive_factors,
                "negative_factors": negative_factors,
                "shap_base_value": shap_base,
                "model_version": MODEL_VERSION,
                "calculated_at": calculated_at,
            }
        )
    db.commit()
    predictions.sort(key=lambda item: item["churn_probability"], reverse=True)
    return metrics, predictions
