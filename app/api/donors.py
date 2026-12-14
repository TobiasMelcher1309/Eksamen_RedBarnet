from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.models import Donor
from app.schemas.donor import DonorRead
from app.security import require_api_key

router = APIRouter(
    prefix="/api/donors",
    tags=["Donors"],
    dependencies=[Depends(require_api_key)],
)


@router.get("", response_model=list[DonorRead])
def list_donors(
    db: Annotated[Session, Depends(get_db)],
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    status: str | None = None,
) -> list[Donor]:
    query = select(Donor).order_by(Donor.id).offset(offset).limit(limit)
    if status:
        query = query.where(Donor.status == status)
    return list(db.scalars(query).all())


@router.get("/{donor_id}", response_model=DonorRead)
def get_donor(donor_id: int, db: Annotated[Session, Depends(get_db)]) -> Donor:
    donor = db.get(Donor, donor_id)
    if donor is None:
        raise HTTPException(status_code=404, detail="Donor not found")
    return donor
