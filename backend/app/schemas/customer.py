from app.schemas.common import ORMModel


class CustomerBase(ORMModel):
    name: str
    phone: str | None = None
    email: str | None = None
    address: str | None = None
    apt: str | None = None
    zone: str | None = None
    notes: str | None = None
    payment_method_default: str = "card"


class CustomerCreate(CustomerBase):
    pass


class CustomerUpdate(ORMModel):
    name: str | None = None
    phone: str | None = None
    email: str | None = None
    address: str | None = None
    apt: str | None = None
    zone: str | None = None
    notes: str | None = None
    payment_method_default: str | None = None


class CustomerOut(CustomerBase):
    id: int
    stripe_customer_id: str | None = None
