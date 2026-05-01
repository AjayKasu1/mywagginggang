from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Payment(Base):
    __tablename__ = "payments"

    id: Mapped[int] = mapped_column(primary_key=True)
    walk_id: Mapped[int] = mapped_column(ForeignKey("walks.id", ondelete="CASCADE"), unique=True)
    method: Mapped[str] = mapped_column(String(16))  # card | cash | zelle
    amount: Mapped[float] = mapped_column(Numeric(8, 2))
    status: Mapped[str] = mapped_column(String(16), default="unpaid")
    stripe_payment_link: Mapped[str | None] = mapped_column(String(512), nullable=True)
    stripe_session_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    cash_received_photo_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    walk = relationship("Walk", back_populates="payment")
