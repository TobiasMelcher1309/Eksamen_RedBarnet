from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.core.security import require_api_key
from app.database.connection import get_db
from app.machine_learning.churn import (
    MODEL_VERSION,
    calculate_predictions,
    train_churn_model,
)
from app.models import ChurnResult, Donor
from app.schemas.churn import ChurnOverviewRead, ChurnTrainingRead

router = APIRouter(
    prefix="/api/churn",
    tags=["Churn prediction"],
    dependencies=[Depends(require_api_key)],  # noqa: B008
)


@router.post("/train", response_model=ChurnTrainingRead)
def train_model(db: Session = Depends(get_db)) -> dict:  # noqa: B008
    """Train and evaluate the demo model using labelled synthetic donor history."""
    try:
        _, metrics = train_churn_model(db)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {
        **metrics,
        "model_version": MODEL_VERSION,
        "note": (
            "Evaluering på syntetiske historiske donorforløb. "
            "Resultaterne demonstrerer "
            "teknikken og er ikke dokumentation for præcision på rigtige donorer."
        ),
    }


@router.post("/predictions", response_model=ChurnOverviewRead)
def create_predictions(db: Session = Depends(get_db)) -> dict:  # noqa: B008
    """Calculate predictions and persist a new prediction history."""
    try:
        metrics, predictions = calculate_predictions(db)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return _build_overview(
        predictions,
        note=(
            f"Demo-model {MODEL_VERSION}. Træningsgrundlag: "
            f"{metrics['training_records']} syntetiske historiske træningsrecords. "
            "Sandsynlighederne er illustrative og må ikke bruges til beslutninger "
            "om virkelige donorer."
        ),
    )


@router.get("/predictions", response_model=ChurnOverviewRead)
def get_predictions(db: Session = Depends(get_db)) -> dict:  # noqa: B008
    """Read the latest saved prediction per donor without changing data."""
    latest_ids = (
        select(
            ChurnResult.donor_id,
            func.max(ChurnResult.id).label("latest_id"),
        )
        .group_by(ChurnResult.donor_id)
        .subquery()
    )
    statement = (
        select(ChurnResult)
        .join(latest_ids, ChurnResult.id == latest_ids.c.latest_id)
        .join(Donor, Donor.id == ChurnResult.donor_id)
        .where(Donor.status == "active")
        .options(joinedload(ChurnResult.donor))
        .order_by(ChurnResult.score.desc())
    )
    results = list(db.scalars(statement).unique().all())
    predictions = [
        {
            "donor_id": result.donor_id,
            "donor_name": result.donor.full_name,
            "churn_probability": float(result.score),
            "risk_level": result.risk_level,
            # Older persisted rows contain a readable summary, not structured SHAP data.
            "positive_factors": [],
            "negative_factors": [],
            "shap_base_value": 0.0,
            "model_version": result.model_version or MODEL_VERSION,
            "calculated_at": result.calculated_at,
        }
        for result in results
    ]
    return _build_overview(
        predictions,
        note=(
            "Viser senest gemte churn-resultat pr. donor. Dette GET-kald "
            "genberegner ikke modellen og ændrer ikke databasen. "
            "SHAP-faktorer vises kun for nye beregninger via POST-endpointet."
        ),
    )


def _build_overview(predictions: list[dict], note: str) -> dict:
    return {
        "total_donors": len(predictions),
        "high_risk": sum(item["risk_level"] == "high" for item in predictions),
        "medium_risk": sum(item["risk_level"] == "medium" for item in predictions),
        "low_risk": sum(item["risk_level"] == "low" for item in predictions),
        "predictions": predictions,
        "note": note,
    }
