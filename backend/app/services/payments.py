"""PaymentsService — Stripe Payment Links + cash tracking.

Mock adapter generates fake payment links and (for testing) auto-marks card
payments as paid 30 seconds after creation via the scheduler tick. Cash always
requires the in-app "cash received" confirmation.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Protocol

from app.core.config import settings
from app.db.session import SessionLocal
from app.models import Payment, Walk
from app.models.walk import PaymentStatus


class PaymentsAdapter(Protocol):
    def create_payment_link(self, walk: Walk) -> str: ...


class PaymentsService:
    def __init__(self, adapter: PaymentsAdapter) -> None:
        self.adapter = adapter

    def on_walk_completed(self, walk: Walk) -> Payment | None:
        """Called when walk.status flips to completed.
        - card: create Stripe Payment Link, attach to payment row
        - cash: payment row exists pending walker confirmation
        - zelle: instructions sent in SMS template
        """
        with SessionLocal() as db:
            pay = db.query(Payment).filter_by(walk_id=walk.id).first()
            if not pay:
                pay = Payment(walk_id=walk.id, method=walk.payment_method, amount=walk.price, status="unpaid")
                db.add(pay)
                db.flush()
            if walk.payment_method == "card":
                pay.stripe_payment_link = self.adapter.create_payment_link(walk)
                pay.status = "pending"
                w = db.get(Walk, walk.id)
                if w:
                    w.payment_status = PaymentStatus.pending.value
            db.commit()
            db.refresh(pay)
            return pay


class MockPaymentsAdapter:
    def create_payment_link(self, walk: Walk) -> str:
        return f"https://mock-pay.local/walk/{walk.id}?amount={float(walk.price):.2f}"


class StripePaymentsAdapter:
    """Real adapter using Stripe Payment Links API.

    TODO: when wiring this:
      1. import stripe; stripe.api_key = settings.stripe_secret_key
      2. Create or fetch a stripe Product + Price for each walk amount, OR use
         price_data inline on Payment Links.
      3. POST /v1/payment_links with line_items + after_completion redirect
      4. Configure a webhook for `checkout.session.completed` and `payment_link.payment_succeeded`
         to flip payment_status -> paid (handler in app/api/payments.py:stripe_webhook).
    """

    def __init__(self, api_key: str) -> None:
        self.api_key = api_key

    def create_payment_link(self, walk: Walk) -> str:
        raise NotImplementedError("StripePaymentsAdapter.create_payment_link — TODO")
