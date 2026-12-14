"""Import the bundled fictional Red Barnet demo data into MySQL."""

import csv
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

from sqlalchemy import select

from app.database.connection import SessionLocal
from app.database.init_db import init_db
from app.models import Agreement, Donation, Donor, Interaction

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"


def rows(filename: str) -> list[dict[str, str]]:
    with (DATA / filename).open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def import_data() -> dict[str, int]:
    init_db()
    imported = {"donors": 0, "donations": 0, "agreements": 0, "interactions": 0}
    with SessionLocal() as db:
        donor_by_external = {
            donor.external_id: donor
            for donor in db.scalars(select(Donor)).all()
            if donor.external_id
        }
        new_external_ids: set[str] = set()
        for row in rows("donors.csv"):
            external_id = row["external_id"]
            if external_id in donor_by_external:
                continue
            donor = Donor(
                external_id=external_id,
                full_name=row["full_name"],
                email=row["email"],
                phone=row["phone"],
                status=row["status"],
                donor_since=date.fromisoformat(row["donor_since"]),
                regular_amount=Decimal(row["regular_amount"]),
                payment_frequency=row["payment_frequency"],
            )
            db.add(donor)
            donor_by_external[external_id] = donor
            new_external_ids.add(external_id)
            imported["donors"] += 1

        db.flush()
        for row in rows("donations.csv"):
            if row["external_id"] not in new_external_ids:
                continue
            db.add(
                Donation(
                    donor_id=donor_by_external[row["external_id"]].id,
                    amount=Decimal(row["amount"]),
                    donation_date=date.fromisoformat(row["donation_date"]),
                    donation_type=row["donation_type"],
                    campaign=row["campaign"],
                )
            )
            imported["donations"] += 1

        for row in rows("agreements.csv"):
            if row["external_id"] not in new_external_ids:
                continue
            db.add(
                Agreement(
                    donor_id=donor_by_external[row["external_id"]].id,
                    amount=Decimal(row["amount"]),
                    frequency=row["frequency"],
                    status=row["status"],
                    start_date=date.fromisoformat(row["start_date"]),
                    end_date=date.fromisoformat(row["end_date"])
                    if row["end_date"]
                    else None,
                )
            )
            imported["agreements"] += 1

        for row in rows("interactions.csv"):
            if row["external_id"] not in new_external_ids:
                continue
            db.add(
                Interaction(
                    donor_id=donor_by_external[row["external_id"]].id,
                    interaction_type=row["interaction_type"],
                    description=row["description"],
                    occurred_at=datetime.fromisoformat(row["occurred_at"]),
                    channel=row["channel"],
                )
            )
            imported["interactions"] += 1
        db.commit()
    return imported


if __name__ == "__main__":
    counts = import_data()
    print(
        "Import gennemført:",
        ", ".join(f"{key}: {value}" for key, value in counts.items()),
    )
    if not counts["donors"]:
        print("Ingen nye donorer blev tilføjet. Datasættet er allerede importeret.")
