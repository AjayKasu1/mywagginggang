from app.schemas.common import ORMModel


class WalkerOut(ORMModel):
    id: int
    user_id: int
    display_name: str
    color: str
    weekly_schedule: dict
    zones: list[str]
    daily_capacity: int
    hourly_rate: float
    rating: float
    active: bool


class WalkerUpdate(ORMModel):
    display_name: str | None = None
    color: str | None = None
    weekly_schedule: dict | None = None
    zones: list[str] | None = None
    daily_capacity: int | None = None
    hourly_rate: float | None = None
    active: bool | None = None
