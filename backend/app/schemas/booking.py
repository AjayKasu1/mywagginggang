from datetime import datetime

from app.schemas.common import ORMModel


class FreeTextBookingIn(ORMModel):
    text: str


class ParsedBooking(ORMModel):
    """Output of AIParserService.parse_booking — pre-fills the structured form."""
    dog_name: str | None = None
    customer_name: str | None = None
    walker_name: str | None = None
    when: datetime | None = None
    duration_min: int | None = None
    service_type: str = "walk"
    notes: str | None = None
    confidence: float = 0.0
    raw: str = ""


class AssignmentSuggestion(ORMModel):
    walker_id: int
    walker_name: str
    score: float
    reasons: list[str]
