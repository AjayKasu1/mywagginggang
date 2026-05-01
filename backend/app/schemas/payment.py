from datetime import datetime

from app.schemas.common import ORMModel


class PaymentOut(ORMModel):
    id: int
    walk_id: int
    method: str
    amount: float
    status: str
    stripe_payment_link: str | None = None
    cash_received_photo_url: str | None = None
    paid_at: datetime | None = None
    created_at: datetime


class CashReceivedIn(ORMModel):
    photo_url: str | None = None
    note: str | None = None


class OutstandingRow(ORMModel):
    customer_id: int
    customer_name: str
    walk_id: int
    dog_name: str
    amount: float
    method: str
    days_overdue: int
    walk_completed_at: datetime | None = None
