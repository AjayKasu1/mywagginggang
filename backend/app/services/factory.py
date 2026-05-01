"""Service factory — single source of truth for which adapter is wired.

Caches instances; switching at runtime requires a process restart (intentional —
adapter changes are env-config events, not request-time).
"""
from __future__ import annotations

from functools import lru_cache

from app.core.config import settings
from app.services.ai_parser import (
    AIParserAdapter,
    GeminiAIParserAdapter,
    MockAIParserAdapter,
)
from app.services.calendar_sync import (
    CalendarSyncAdapter,
    GoogleCalendarSyncAdapter,
    MockCalendarSyncAdapter,
)
from app.services.notification import (
    MockNotificationAdapter,
    NotificationAdapter,
    NotificationService,
    TwilioNotificationAdapter,
)
from app.services.payments import (
    MockPaymentsAdapter,
    PaymentsAdapter,
    PaymentsService,
    StripePaymentsAdapter,
)
from app.services.routing import (
    GoogleRoutingAdapter,
    MockRoutingAdapter,
    RoutingAdapter,
)


@lru_cache
def get_ai_parser() -> AIParserAdapter:
    if settings.ai_parser_adapter == "real" and settings.gemini_api_key:
        return GeminiAIParserAdapter(settings.gemini_api_key, settings.gemini_model)
    return MockAIParserAdapter()


@lru_cache
def get_assignment_service() -> RoutingAdapter:
    if settings.routing_adapter == "real" and settings.google_maps_api_key:
        return GoogleRoutingAdapter(settings.google_maps_api_key)
    return MockRoutingAdapter()


@lru_cache
def get_routing() -> RoutingAdapter:
    return get_assignment_service()


@lru_cache
def _notification_adapter() -> NotificationAdapter:
    if (
        settings.notification_adapter == "real"
        and settings.twilio_account_sid
        and settings.twilio_auth_token
        and settings.twilio_from_number
    ):
        return TwilioNotificationAdapter(
            settings.twilio_account_sid, settings.twilio_auth_token, settings.twilio_from_number,
        )
    return MockNotificationAdapter()


@lru_cache
def get_notification() -> NotificationService:
    return NotificationService(_notification_adapter())


@lru_cache
def _payments_adapter() -> PaymentsAdapter:
    if settings.payments_adapter == "real" and settings.stripe_secret_key:
        return StripePaymentsAdapter(settings.stripe_secret_key)
    return MockPaymentsAdapter()


@lru_cache
def get_payments() -> PaymentsService:
    return PaymentsService(_payments_adapter())


@lru_cache
def get_calendar_sync() -> CalendarSyncAdapter:
    if (
        settings.calendar_adapter == "real"
        and settings.google_calendar_client_id
        and settings.google_calendar_client_secret
    ):
        return GoogleCalendarSyncAdapter(
            settings.google_calendar_client_id,
            settings.google_calendar_client_secret,
            settings.google_calendar_redirect_uri,
        )
    return MockCalendarSyncAdapter()
