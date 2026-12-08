from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import Date, DateTime, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base

if TYPE_CHECKING:
    from app.models.agreement import Agreement
    from app.models.churn_result import ChurnResult
    from app.models.donation import Donation
    from app.models.interaction import Interaction
    from app.models.workflow_case import WorkflowCase


class Donor(Base):
    __tablename__ = "donors"

    id: Mapped[int] = mapped_column(primary_key=True)
    external_id: Mapped[str | None] = mapped_column(
        String(100), unique=True, index=True
    )
    full_name: Mapped[str] = mapped_column(String(200), nullable=False)
    email: Mapped[str | None] = mapped_column(String(255), index=True)
    phone: Mapped[str | None] = mapped_column(String(50))
    status: Mapped[str] = mapped_column(String(50), default="active", nullable=False)
    donor_since: Mapped[date | None] = mapped_column(Date)
    regular_amount: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    payment_frequency: Mapped[str | None] = mapped_column(String(50))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    donations: Mapped[list["Donation"]] = relationship(
        back_populates="donor", cascade="all, delete-orphan"
    )
    agreements: Mapped[list["Agreement"]] = relationship(
        back_populates="donor", cascade="all, delete-orphan"
    )
    interactions: Mapped[list["Interaction"]] = relationship(
        back_populates="donor", cascade="all, delete-orphan"
    )
    churn_results: Mapped[list["ChurnResult"]] = relationship(
        back_populates="donor", cascade="all, delete-orphan"
    )
    workflow_cases: Mapped[list["WorkflowCase"]] = relationship(
        back_populates="donor", cascade="all, delete-orphan"
    )
