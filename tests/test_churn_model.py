from datetime import date, datetime, timedelta

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.database.base import Base
from app.models import Agreement, Donation, Donor, Interaction
from app.machine_learning.churn import calculate_predictions, train_churn_model


def make_demo_database() -> tuple[object, Session]:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    db = Session(engine)
    today = date.today()
    for index in range(24):
        cancelled = index < 6
        donor = Donor(
            external_id=f"TEST-{index}",
            full_name=f"Demo Donor {index}",
            status="inactive" if cancelled else "active",
            donor_since=today - timedelta(days=500 + index * 10),
            regular_amount=50 + index * 5,
            payment_frequency="monthly",
        )
        donor.agreements.append(
            Agreement(
                amount=donor.regular_amount,
                frequency="monthly",
                status="cancelled" if cancelled else "active",
                start_date=donor.donor_since,
                end_date=today if cancelled else None,
            )
        )
        donor.donations.append(
            Donation(
                amount=donor.regular_amount,
                donation_date=today - timedelta(days=180 if cancelled else 20),
                donation_type="regular",
                campaign="Demo",
            )
        )
        if cancelled:
            donor.interactions.append(
                Interaction(
                    interaction_type="complaint",
                    occurred_at=datetime.combine(
                        today - timedelta(days=220), datetime.min.time()
                    ),
                    channel="email",
                )
            )
        else:
            donor.interactions.append(
                Interaction(
                    interaction_type="thank_you",
                    occurred_at=datetime.combine(
                        today - timedelta(days=10), datetime.min.time()
                    ),
                    channel="email",
                )
            )
        db.add(donor)
    db.commit()
    return engine, db


def test_model_trains_and_returns_expected_label_counts() -> None:
    engine, db = make_demo_database()
    try:
        _, metrics = train_churn_model(db)
        assert metrics["training_records"] == 500
        assert metrics["cancelled_records"] + metrics["active_records"] == 500
        assert 0 <= metrics["accuracy"] <= 1
        assert 0 <= metrics["balanced_accuracy"] <= 1
        assert 0 <= metrics["specificity"] <= 1
        assert len(metrics["feature_importance"]) == 15
        assert (
            metrics["true_negatives"]
            + metrics["false_positives"]
            + metrics["false_negatives"]
            + metrics["true_positives"]
            > 0
        )
    finally:
        db.close()
        engine.dispose()


def test_predictions_are_created_for_all_donors() -> None:
    engine, db = make_demo_database()
    try:
        _, predictions = calculate_predictions(db)
        assert len(predictions) == 18
        assert all(0 <= item["churn_probability"] <= 1 for item in predictions)
        assert all("positive_factors" in item for item in predictions)
        assert all("negative_factors" in item for item in predictions)
        assert all("shap_base_value" in item for item in predictions)
        assert db.query(Agreement).count() == 24
    finally:
        db.close()
        engine.dispose()
