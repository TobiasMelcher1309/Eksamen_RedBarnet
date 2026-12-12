from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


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
