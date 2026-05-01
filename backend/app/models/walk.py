from datetime import datetime
from enum import Enum

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class WalkStatus(str, Enum):
    draft = "draft"            # came from calendar import, awaiting confirmation
    scheduled = "scheduled"
    en_route = "en_route"
    in_progress = "in_progress"
    completed = "completed"
    cancelled = "cancelled"
    problem = "problem"


class WalkServiceType(str, Enum):
    walk = "walk"
    dog_park = "dog_park"
    boarding = "boarding"
    daycare = "daycare"


class PaymentStatus(str, Enum):
    unpaid = "unpaid"
    pending = "pending"
    paid = "paid"
    refunded = "refunded"


class Walk(Base):
    __tablename__ = "walks"

    id: Mapped[int] = mapped_column(primary_key=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.id"))
    dog_id: Mapped[int] = mapped_column(ForeignKey("dogs.id"))
    walker_id: Mapped[int | None] = mapped_column(ForeignKey("walkers.id"), nullable=True)

    scheduled_start: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    duration_min: Mapped[int] = mapped_column(Integer, default=30)
    service_type: Mapped[WalkServiceType] = mapped_column(String(20), default=WalkServiceType.walk)
    status: Mapped[WalkStatus] = mapped_column(String(20), default=WalkStatus.scheduled, index=True)

    price: Mapped[float] = mapped_column(Numeric(8, 2), default=0)
    payment_method: Mapped[str] = mapped_column(String(16), default="card")  # card | cash | zelle
    payment_status: Mapped[PaymentStatus] = mapped_column(String(16), default=PaymentStatus.unpaid)

    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    walker_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    ai_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    photo_urls: Mapped[list[str]] = mapped_column(JSON, default=list)

    route_order: Mapped[int | None] = mapped_column(Integer, nullable=True)  # order within walker's day
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    google_calendar_event_id: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    customer = relationship("Customer", back_populates="walks")
    dog = relationship("Dog", back_populates="walks")
    walker = relationship("Walker", back_populates="walks")
    payment = relationship("Payment", back_populates="walk", uselist=False, cascade="all, delete-orphan")
