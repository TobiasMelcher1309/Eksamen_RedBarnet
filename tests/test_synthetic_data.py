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
    assert len(donors) == 100
    assert len(donor_ids) == 100
    assert donations and agreements and interactions
    assert all(row["external_id"] in donor_ids for row in donations)
    assert all(row["external_id"] in donor_ids for row in agreements)
    assert all(row["external_id"] in donor_ids for row in interactions)
