from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Walker(Base):
    __tablename__ = "walkers"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    display_name: Mapped[str] = mapped_column(String(80))
    color: Mapped[str] = mapped_column(String(16), default="#0ea5e9")  # mirrors Google Calendar color
    weekly_schedule: Mapped[dict] = mapped_column(
        JSON,
        default=lambda: {
            d: {"start": "08:00", "end": "18:00"} for d in
            ["mon", "tue", "wed", "thu", "fri"]
        },
    )
    zones: Mapped[list[str]] = mapped_column(JSON, default=list)  # neighborhoods served
    daily_capacity: Mapped[int] = mapped_column(Integer, default=8)
    hourly_rate: Mapped[float] = mapped_column(Numeric(8, 2), default=30.00)
    rating: Mapped[float] = mapped_column(Numeric(3, 2), default=5.00)
    active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    user = relationship("User", back_populates="walker")
    walks = relationship("Walk", back_populates="walker")
