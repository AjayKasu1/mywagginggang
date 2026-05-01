from fastapi import APIRouter, Depends

from app.core.config import settings
from app.core.deps import require_admin
from app.models.user import User

router = APIRouter(prefix="/api/settings", tags=["settings"])


@router.get("")
def read_settings(_: User = Depends(require_admin)) -> dict:
    """Returns non-secret settings + which adapters are wired (real vs mock)."""
    return {
        "business": {
            "name": settings.business_name,
            "phone": settings.business_phone,
            "email": settings.business_email,
        },
        "adapters": {
            "ai_parser": settings.ai_parser_adapter,
            "routing": settings.routing_adapter,
            "notification": settings.notification_adapter,
            "payments": settings.payments_adapter,
            "calendar": settings.calendar_adapter,
        },
        "integrations_configured": {
            "gemini": bool(settings.gemini_api_key),
            "google_maps": bool(settings.google_maps_api_key),
            "google_calendar": bool(settings.google_calendar_client_id),
            "stripe": bool(settings.stripe_secret_key),
            "twilio": bool(settings.twilio_account_sid),
        },
        "timezone": settings.timezone,
    }
