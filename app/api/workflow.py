from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.security import require_api_key
from app.database.connection import get_db
from app.models import ChurnResult, Donor, Recommendation, WorkflowCase
from app.schemas.workflow import (
    WorkflowCaseCreate,
    WorkflowCaseRead,
    WorkflowCaseUpdate,
)

router = APIRouter(
    prefix="/api/workflow/cases",
    tags=["Donor follow-up"],
    dependencies=[Depends(require_api_key)],  # noqa: B008
)


def _recommendation_for(risk_level: str) -> str:
    if risk_level == "high":
        return (
            "Prioritér personlig kontakt. Undersøg betalingsproblemer og ændringer "
            "i donationsønsker. Aftal en konkret opfølgning."
        )
    if risk_level == "medium":
        return (
            "Følg donorens udvikling. Overvej en venlig kontakt for at høre, om "
            "donationsaftalen stadig passer til donorens situation."
        )
    return (
        "Ingen akut fastholdelsesindsats foreslås. Fortsæt almindelig "
        "donorpleje og følg udviklingen."
    )


def _serialize(case: WorkflowCase) -> dict:
    donor = case.donor
    latest_recommendation = (
        max(case.recommendations, key=lambda item: item.created_at)
        if case.recommendations
        else None
    )
    return {
        "id": case.id,
        "donor_id": case.donor_id,
        "donor_name": donor.full_name,
        "case_type": case.case_type,
        "status": case.status,
        "reason": case.reason,
        "recommendation": (
            latest_recommendation.recommendation_text
            if latest_recommendation
            else None
        ),
        "opened_at": case.opened_at,
        "closed_at": case.closed_at,
    }


@router.get("", response_model=list[WorkflowCaseRead])
def list_cases(db: Session = Depends(get_db)) -> list[dict]:  # noqa: B008
    statement = (
        select(WorkflowCase)
        .options(
            joinedload(WorkflowCase.donor),
            joinedload(WorkflowCase.recommendations),
        )
        .order_by(WorkflowCase.opened_at.desc())
    )
    return [_serialize(case) for case in db.scalars(statement).unique().all()]


@router.post("", response_model=WorkflowCaseRead, status_code=201)
def create_case(
    payload: WorkflowCaseCreate,
    db: Session = Depends(get_db),  # noqa: B008
) -> dict:
    donor = db.get(Donor, payload.donor_id)
    if donor is None:
        raise HTTPException(status_code=404, detail="Donor blev ikke fundet.")
    if donor.status.lower() != "active":
        raise HTTPException(
            status_code=400,
            detail="Der kan kun oprettes fastholdelsessager for aktive donorer.",
        )

    existing_case = db.scalar(
        select(WorkflowCase)
        .where(
            WorkflowCase.donor_id == donor.id,
            WorkflowCase.status.in_({"open", "in_progress"}),
        )
        .limit(1)
    )
    if existing_case is not None:
        raise HTTPException(
            status_code=409,
            detail="Donoren har allerede en åben opfølgningssag.",
        )

    latest_score = db.scalar(
        select(ChurnResult)
        .where(ChurnResult.donor_id == donor.id)
        .order_by(ChurnResult.id.desc())
        .limit(1)
    )
    risk_level = latest_score.risk_level if latest_score else "unknown"
    reason = payload.reason or (
        f"Opfølgning oprettet på baggrund af seneste churn-vurdering: "
        f"{risk_level} risiko."
    )
    case = WorkflowCase(
        donor_id=donor.id,
        case_type="retention",
        status="open",
        reason=reason,
    )
    case.recommendations.append(
        Recommendation(
            recommendation_text=_recommendation_for(risk_level),
            status="pending_review",
        )
    )
    db.add(case)
    db.commit()
    db.refresh(case)
    case = db.scalar(
        select(WorkflowCase)
        .where(WorkflowCase.id == case.id)
        .options(
            joinedload(WorkflowCase.donor),
            joinedload(WorkflowCase.recommendations),
        )
    )
    return _serialize(case)


@router.patch("/{case_id}", response_model=WorkflowCaseRead)
def update_case(
    case_id: int,
    payload: WorkflowCaseUpdate,
    db: Session = Depends(get_db),  # noqa: B008
) -> dict:
    allowed = {"open", "in_progress", "closed"}
    if payload.status not in allowed:
        raise HTTPException(
            status_code=400,
            detail="Status skal være open, in_progress eller closed.",
        )
    case = db.scalar(
        select(WorkflowCase)
        .where(WorkflowCase.id == case_id)
        .options(
            joinedload(WorkflowCase.donor),
            joinedload(WorkflowCase.recommendations),
        )
    )
    if case is None:
        raise HTTPException(status_code=404, detail="Opfølgningssag blev ikke fundet.")
    case.status = payload.status
    case.closed_at = datetime.now(UTC) if payload.status == "closed" else None
    db.commit()
    db.refresh(case)
    return _serialize(case)
