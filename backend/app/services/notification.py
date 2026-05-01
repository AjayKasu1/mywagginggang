"""NotificationService — SMS to customers and walkers.

Mock adapter writes notifications to the DB and stdout so the whole client
communication flow is testable offline.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Protocol

from app.core.config import settings
from app.db.session import SessionLocal
from app.models import Customer, Notification, Walk, Walker

log = logging.getLogger("notification")


def _customer_link(walk: Walk) -> str:
    return walk.payment.stripe_payment_link if walk.payment and walk.payment.stripe_payment_link else ""


class NotificationAdapter(Protocol):
    def send_sms(self, to: str, body: str, *, template: str, recipient_type: str, recipient_id: int | None = None,
                 payload: dict | None = None) -> Notification: ...


def _persist(template: str, body: str, *, recipient_type: str, recipient_id: int | None,
             channel: str, payload: dict | None, status: str, error: str | None) -> Notification:
    with SessionLocal() as db:
        n = Notification(
            recipient_type=recipient_type,
            recipient_id=recipient_id,
            channel=channel,
            template=template,
            payload=payload or {},
            body=body,
            status=status,
            error=error,
            sent_at=datetime.now(timezone.utc) if status == "sent" else None,
        )
        db.add(n)
        db.commit()
        db.refresh(n)
        return n


class MockNotificationAdapter:
    """Writes the SMS body to logs and stores it in the notifications table.
    Useful so the whole comms flow is exercised offline.
    """

    def send_sms(self, to: str, body: str, *, template: str, recipient_type: str,
                 recipient_id: int | None = None, payload: dict | None = None) -> Notification:
        log.info(f"[mock-sms] to={to} template={template} body={body!r}")
        return _persist(
            template, f"to {to}: {body}",
            recipient_type=recipient_type, recipient_id=recipient_id,
            channel="log", payload=payload, status="sent", error=None,
        )


class TwilioNotificationAdapter:
    """Real adapter using Twilio REST API. Requires TWILIO_* env vars."""

    def __init__(self, sid: str, token: str, from_number: str) -> None:
        # TODO: defer twilio.rest.Client construction until first use
        from twilio.rest import Client  # type: ignore
        self.client = Client(sid, token)
        self.from_number = from_number

    def send_sms(self, to: str, body: str, *, template: str, recipient_type: str,
                 recipient_id: int | None = None, payload: dict | None = None) -> Notification:
        try:
            msg = self.client.messages.create(to=to, from_=self.from_number, body=body)
            return _persist(template, body, recipient_type=recipient_type, recipient_id=recipient_id,
                            channel="sms", payload={**(payload or {}), "sid": msg.sid},
                            status="sent", error=None)
        except Exception as exc:  # pragma: no cover
            return _persist(template, body, recipient_type=recipient_type, recipient_id=recipient_id,
                            channel="sms", payload=payload, status="failed", error=str(exc)[:300])


# ---- Templates (kept in code so they're tunable + reviewable) ----

class NotificationService:
    """Higher-level helpers used by API routes + jobs. Always go through the
    adapter (mock or twilio) so behavior is consistent in dev + prod.
    """

    def __init__(self, adapter: NotificationAdapter) -> None:
        self.adapter = adapter

    # --- customer-facing
    def send_booking_confirmation(self, walk: Walk) -> Notification | None:
        if not walk.customer or not walk.customer.phone:
            return None
        body = (
            f"Hi! {settings.business_name} confirmed your {walk.duration_min}-min walk "
            f"for {walk.dog.name if walk.dog else 'your dog'} at "
            f"{walk.scheduled_start.strftime('%a %b %-d, %-I:%M %p')}. "
            f"Questions? Call {settings.business_phone}."
        )
        return self.adapter.send_sms(
            walk.customer.phone, body,
            template="booking_confirmation", recipient_type="customer", recipient_id=walk.customer_id,
            payload={"walk_id": walk.id},
        )

    def send_on_the_way(self, walk: Walk) -> Notification | None:
        if not walk.customer or not walk.customer.phone:
            return None
        body = (
            f"{walk.walker.display_name if walk.walker else 'Your walker'} is on the way to "
            f"{walk.dog.name if walk.dog else 'your dog'} now. — {settings.business_name}"
        )
        return self.adapter.send_sms(
            walk.customer.phone, body,
            template="on_the_way", recipient_type="customer", recipient_id=walk.customer_id,
            payload={"walk_id": walk.id},
        )

    def send_walk_completed(self, walk: Walk) -> Notification | None:
        if not walk.customer or not walk.customer.phone:
            return None
        summary = walk.ai_summary or f"{walk.dog.name if walk.dog else 'Your dog'} had a great walk!"
        body = summary
        if walk.payment and walk.payment.stripe_payment_link and walk.payment_method == "card":
            body += f"  Pay: {walk.payment.stripe_payment_link}"
        return self.adapter.send_sms(
            walk.customer.phone, body,
            template="walk_completed", recipient_type="customer", recipient_id=walk.customer_id,
            payload={"walk_id": walk.id},
        )

    def send_payment_link(self, walk: Walk) -> Notification | None:
        if not walk.customer or not walk.customer.phone:
            return None
        link = walk.payment.stripe_payment_link if walk.payment else ""
        body = f"Friendly reminder: ${float(walk.price):.2f} for {walk.dog.name if walk.dog else 'your walk'}.  Pay: {link}"
        return self.adapter.send_sms(
            walk.customer.phone, body,
            template="payment_reminder", recipient_type="customer", recipient_id=walk.customer_id,
            payload={"walk_id": walk.id},
        )

    # --- walker-facing
    def send_daily_dispatch(self, walker: Walker, walks: list[Walk]) -> Notification | None:
        if not walker.user or not walker.user.phone:
            return None
        lines = [f"Good morning {walker.display_name}! Your day:"]
        for w in walks:
            t = w.scheduled_start.strftime("%-I:%M %p")
            addr = f"{w.customer.address} {w.customer.apt or ''}".strip() if w.customer else ""
            lines.append(f"• {t} — {w.dog.name if w.dog else '?'} ({w.duration_min}m) — {addr}")
        lines.append(f"\nReply to this # if anything's off. — {settings.business_name}")
        body = "\n".join(lines)
        return self.adapter.send_sms(
            walker.user.phone, body,
            template="daily_dispatch", recipient_type="walker", recipient_id=walker.id,
            payload={"walk_ids": [w.id for w in walks]},
        )
