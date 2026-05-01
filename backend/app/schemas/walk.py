from datetime import datetime

from app.schemas.common import ORMModel


class WalkBase(ORMModel):
    customer_id: int
    dog_id: int
    walker_id: int | None = None
    scheduled_start: datetime
    duration_min: int = 30
    service_type: str = "walk"
    price: float = 0
    payment_method: str = "card"
    notes: str | None = None


class WalkCreate(WalkBase):
    pass


class WalkUpdate(ORMModel):
    walker_id: int | None = None
    scheduled_start: datetime | None = None
    duration_min: int | None = None
    service_type: str | None = None
    status: str | None = None
    price: float | None = None
    payment_method: str | None = None
    payment_status: str | None = None
    notes: str | None = None
    walker_notes: str | None = None
    route_order: int | None = None


class WalkOut(WalkBase):
    id: int
    status: str
    payment_status: str
    walker_notes: str | None = None
    ai_summary: str | None = None
    photo_urls: list[str] = []
    route_order: int | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    google_calendar_event_id: str | None = None

    # denormalized for table rendering
    dog_name: str | None = None
    customer_name: str | None = None
    walker_name: str | None = None
    address: str | None = None
    apt: str | None = None


class WalkStatusUpdate(ORMModel):
    status: str  # en_route | in_progress | completed | problem
    walker_notes: str | None = None


class ConflictReport(ORMModel):
    has_conflict: bool
    conflicts: list[str]
