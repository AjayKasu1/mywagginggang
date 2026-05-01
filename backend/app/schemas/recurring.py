from app.schemas.common import ORMModel


class RecurringWalkBase(ORMModel):
    customer_id: int
    dog_id: int
    walker_id: int | None = None
    weekday_pattern: list[str]
    time_of_day: str
    duration_min: int = 30
    price: float = 0
    notes: str | None = None
    active: bool = True


class RecurringWalkCreate(RecurringWalkBase):
    pass


class RecurringWalkOut(RecurringWalkBase):
    id: int
