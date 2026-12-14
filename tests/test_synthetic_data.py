import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"


def test_synthetic_dataset_has_expected_related_records() -> None:
    def read(name: str) -> list[dict[str, str]]:
        with (DATA / name).open(encoding="utf-8-sig", newline="") as file:
            return list(csv.DictReader(file))

    donors = read("donors.csv")
    donations = read("donations.csv")
    agreements = read("agreements.csv")
    interactions = read("interactions.csv")

    donor_ids = {row["external_id"] for row in donors}
    assert len(donors) == 200
    assert len(donor_ids) == 200
    assert donations and agreements and interactions
    assert all(row["external_id"] in donor_ids for row in donations)
    assert all(row["external_id"] in donor_ids for row in agreements)
    assert all(row["external_id"] in donor_ids for row in interactions)


def test_churn_training_data_contains_500_records_and_both_labels() -> None:
    training = read_training_data()
    assert len(training) == 500
    labels = {row["churn_label"] for row in training}
    assert labels == {"0", "1"}
    required_features = {
        "donation_amount_change_pct",
        "recent_donation_trend",
        "failed_payment_count",
        "agreement_change_count",
    }
    assert required_features.issubset(training[0])
    with (DATA / "interactions.csv").open(encoding="utf-8-sig", newline="") as file:
        interactions = list(csv.DictReader(file))
    interaction_types = {row["interaction_type"] for row in interactions}
    assert {"payment_failed", "payment_declined", "donation_amount_changed"}.issubset(
        interaction_types
    )


def read_training_data() -> list[dict[str, str]]:
    with (DATA / "churn_training.csv").open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))
