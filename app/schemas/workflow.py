from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class WorkflowCaseCreate(BaseModel):
    donor_id: int
    reason: str | None = Field(default=None, max_length=2000)


class WorkflowCaseUpdate(BaseModel):
    status: str


class WorkflowCaseRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    donor_id: int
    donor_name: str
    case_type: str
    status: str
    reason: str | None
    recommendation: str | None
    opened_at: datetime
    closed_at: datetime | None
