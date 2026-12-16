from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class DonorCreate(BaseModel):
    """Fields accepted when a new donor is created."""

    external_id: str | None = None
    full_name: str = Field(min_length=1, max_length=200)
    email: str | None = Field(default=None, max_length=255)
    phone: str | None = Field(default=None, max_length=50)
    status: str = Field(default="active", max_length=50)
    donor_since: date | None = None
    regular_amount: Decimal | None = None
    payment_frequency: str | None = Field(default=None, max_length=50)


class DonorRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    external_id: str | None
    full_name: str
    email: str | None
    phone: str | None
    status: str
    donor_since: date | None
    regular_amount: Decimal | None
    payment_frequency: str | None
    created_at: datetime
