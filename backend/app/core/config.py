from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # core
    app_env: str = "development"
    secret_key: str = "dev-secret-change-me"
    database_url: str = "postgresql+psycopg://wgg:wgg@db:5432/wgg"
    frontend_origin: str = "http://localhost:5173"
    timezone: str = "America/New_York"

    # adapter selection
    ai_parser_adapter: Literal["mock", "real"] = "mock"
    routing_adapter: Literal["mock", "real"] = "mock"
    notification_adapter: Literal["mock", "real"] = "mock"
    payments_adapter: Literal["mock", "real"] = "mock"
    calendar_adapter: Literal["mock", "real"] = "mock"

    # gemini
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.0-flash"

    # google maps
    google_maps_api_key: str = ""

    # google calendar
    google_calendar_client_id: str = ""
    google_calendar_client_secret: str = ""
    google_calendar_redirect_uri: str = "http://localhost:8000/api/calendar/oauth/callback"

    # stripe
    stripe_secret_key: str = ""
    stripe_webhook_secret: str = ""
    stripe_publishable_key: str = ""

    # twilio
    twilio_account_sid: str = ""
    twilio_auth_token: str = ""
    twilio_from_number: str = ""

    # business info
    business_name: str = "MyWaggingGang"
    business_phone: str = "646-220-6393"
    business_email: str = "mywagginggang@gmail.com"

    # seed admin
    seed_admin_email: str = "mywagginggang@gmail.com"
    seed_admin_password: str = "changeme"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
