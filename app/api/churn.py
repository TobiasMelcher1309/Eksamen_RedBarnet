from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.schemas.churn import ChurnOverviewRead, ChurnTrainingRead
from app.services.churn import MODEL_VERSION, calculate_predictions, train_churn_model

router = APIRouter(prefix="/api/churn", tags=["Churn prediction"])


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
            "Evaluering på et lille syntetisk datasæt. Resultaterne demonstrerer "
            "teknikken og er ikke dokumentation for præcision på rigtige donorer."
        ),
    }


@router.get("/predictions", response_model=ChurnOverviewRead)
def get_predictions(db: Session = Depends(get_db)) -> dict:  # noqa: B008
    """Calculate churn probabilities for all donors and save a result history."""
    try:
        metrics, predictions = calculate_predictions(db)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {
        "total_donors": len(predictions),
        "high_risk": sum(item["risk_level"] == "high" for item in predictions),
        "medium_risk": sum(item["risk_level"] == "medium" for item in predictions),
        "low_risk": sum(item["risk_level"] == "low" for item in predictions),
        "predictions": predictions,
        "note": (
            f"Demo-model {MODEL_VERSION}. Træningsgrundlag: "
            f"{metrics['training_records']} syntetiske donorer. "
            "Sandsynlighederne er illustrative og må ikke bruges til beslutninger "
            "om virkelige donorer."
        ),
    }
