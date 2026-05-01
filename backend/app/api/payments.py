from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload

from app.core.deps import get_current_user, require_admin
from app.db.session import get_db
from app.models import Customer, Dog, Payment, Walk
from app.models.user import User
from app.models.walk import PaymentStatus
from app.schemas.payment import CashReceivedIn, OutstandingRow, PaymentOut
from app.services.factory import get_notification, get_payments

router = APIRouter(prefix="/api/payments", tags=["payments"])


@router.get("", response_model=list[PaymentOut])
def list_payments(db: Session = Depends(get_db), _: User = Depends(require_admin)) -> list[Payment]:
    return db.query(Payment).order_by(Payment.created_at.desc()).limit(500).all()


@router.get("/outstanding", response_model=list[OutstandingRow])
def outstanding(db: Session = Depends(get_db), _: User = Depends(require_admin)) -> list[OutstandingRow]:
    rows = (
        db.query(Walk)
        .options(joinedload(Walk.dog), joinedload(Walk.customer))
        .filter(Walk.payment_status == PaymentStatus.unpaid.value, Walk.status == "completed")
        .order_by(Walk.completed_at)
        .all()
    )
    out: list[OutstandingRow] = []
    now = datetime.now(timezone.utc)
    for w in rows:
        days = (now - w.completed_at).days if w.completed_at else 0
        out.append(
            OutstandingRow(
                customer_id=w.customer_id,
                customer_name=w.customer.name if w.customer else "",
                walk_id=w.id,
                dog_name=w.dog.name if w.dog else "",
                amount=float(w.price or 0),
                method=w.payment_method,
                days_overdue=days,
                walk_completed_at=w.completed_at,
            )
        )
    return out


@router.post("/{walk_id}/cash-received", response_model=PaymentOut)
def mark_cash_received(
    walk_id: int,
    payload: CashReceivedIn,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Payment:
    w = db.get(Walk, walk_id)
    if not w:
        raise HTTPException(404, "walk not found")
    pay = db.query(Payment).filter_by(walk_id=walk_id).first()
    if not pay:
        pay = Payment(walk_id=walk_id, method="cash", amount=w.price)
        db.add(pay)
    pay.method = "cash"
    pay.status = "paid"
    pay.cash_received_photo_url = payload.photo_url
    pay.paid_at = datetime.now(timezone.utc)
    w.payment_status = PaymentStatus.paid.value
    w.payment_method = "cash"
    db.commit()
    db.refresh(pay)
    return pay


@router.post("/{walk_id}/resend-link", response_model=PaymentOut)
def resend_link(walk_id: int, db: Session = Depends(get_db), _: User = Depends(require_admin)) -> Payment:
    w = db.get(Walk, walk_id)
    if not w:
        raise HTTPException(404, "walk not found")
    pay = get_payments().on_walk_completed(w)
    if pay:
        get_notification().send_payment_link(w)
    return db.query(Payment).filter_by(walk_id=walk_id).first()


@router.post("/webhook/stripe", status_code=200)
async def stripe_webhook(db: Session = Depends(get_db)) -> dict:
    # TODO: real Stripe signature verification + event handling
    # For now this is just a placeholder that the real adapter wires up.
    return {"ok": True}
