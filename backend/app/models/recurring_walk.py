from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class RecurringWalk(Base):
    """A pattern (e.g. Mon/Wed/Fri 10am, 30min, $28, walker=Maria) that
    auto-generates Walk rows for the next ~30 days, rolling forward weekly.
    """

    __tablename__ = "recurring_walks"

    id: Mapped[int] = mapped_column(primary_key=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.id"))
    dog_id: Mapped[int] = mapped_column(ForeignKey("dogs.id"))
    walker_id: Mapped[int | None] = mapped_column(ForeignKey("walkers.id"), nullable=True)

    # weekday_pattern: list of "mon".."sun"
    weekday_pattern: Mapped[list[str]] = mapped_column(JSON, default=list)
    time_of_day: Mapped[str] = mapped_column(String(8), default="10:00")  # local HH:MM
    duration_min: Mapped[int] = mapped_column(Integer, default=30)
    price: Mapped[float] = mapped_column(Numeric(8, 2), default=0)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
