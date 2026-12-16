
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import require_api_key
from app.database.connection import get_db
from app.models import Donor
from app.schemas.donor import DonorCreate, DonorRead

router = APIRouter(
    prefix="/api/donors",
    tags=["Donors"],
    dependencies=[Depends(require_api_key)],  # noqa: B008
)


@router.post("", response_model=DonorRead, status_code=status.HTTP_201_CREATED)
def create_donor(
    payload: DonorCreate,
    db: Annotated[Session, Depends(get_db)],
) -> Donor:
    """Create a donor record."""
    donor = Donor(**payload.model_dump())
    db.add(donor)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A donor with this external_id already exists",
        ) from exc
    db.refresh(donor)
    return donor


@router.get("", response_model=list[DonorRead])
def list_donors(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    status: str | None = None,
    db: Session = Depends(get_db),  # noqa: B008
) -> list[Donor]:
    query = select(Donor).order_by(Donor.id).offset(offset).limit(limit)
    if status:
        query = query.where(Donor.status == status)
    return list(db.scalars(query).all())


@router.get("/{donor_id}", response_model=DonorRead)
def get_donor(donor_id: int, db: Session = Depends(get_db)) -> Donor:  # noqa: B008
    donor = db.get(Donor, donor_id)
    if donor is None:
        raise HTTPException(status_code=404, detail="Donor not found")
    return donor
