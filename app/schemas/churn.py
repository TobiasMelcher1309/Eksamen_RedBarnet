from datetime import datetime

from pydantic import BaseModel, Field


class ChurnTrainingRead(BaseModel):
    model_version: str
    training_records: int
    cancelled_records: int
    active_records: int
    accuracy: float
    balanced_accuracy: float
    precision: float
    recall: float
    specificity: float
    f1_score: float
    true_negatives: int
    false_positives: int
    false_negatives: int
    true_positives: int
    feature_importance: list[dict]
    note: str


class ChurnPredictionRead(BaseModel):
    donor_id: int
    donor_name: str
    churn_probability: float
    risk_level: str
    positive_factors: list[dict] = Field(default_factory=list)
    negative_factors: list[dict] = Field(default_factory=list)
    shap_base_value: float = 0.0
    model_version: str
    calculated_at: datetime


class ChurnOverviewRead(BaseModel):
    total_donors: int
    high_risk: int
    medium_risk: int
    low_risk: int
    predictions: list[ChurnPredictionRead]
    note: str
