from app.schemas.common import ORMModel


class DogBase(ORMModel):
    customer_id: int
    name: str
    breed: str | None = None
    age: int | None = None
    notes: str | None = None
    photo_url: str | None = None
    behavior_flags: list[str] = []


class DogCreate(DogBase):
    pass


class DogUpdate(ORMModel):
    name: str | None = None
    breed: str | None = None
    age: int | None = None
    notes: str | None = None
    photo_url: str | None = None
    behavior_flags: list[str] | None = None


class DogOut(DogBase):
    id: int
