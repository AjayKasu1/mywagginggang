from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    user_id: int
    full_name: str


class LoginIn(BaseModel):
    email: str
    password: str


class HealthOut(BaseModel):
    status: str
    db: str
    time: datetime
