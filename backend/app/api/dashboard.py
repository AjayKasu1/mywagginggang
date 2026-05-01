from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models import Walk, Walker
from app.models.user import User
from app.models.walk import PaymentStatus, WalkStatus

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/today")
def today_kpis(db: Session = Depends(get_db), _: User = Depends(get_current_user)) -> dict:
    now = datetime.now(timezone.utc)
    start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    end = start + timedelta(days=1)

    walks_today = db.query(Walk).filter(Walk.scheduled_start >= start, Walk.scheduled_start < end).all()
    walkers_on_duty = (
        db.query(Walk.walker_id)
        .filter(Walk.scheduled_start >= start, Walk.scheduled_start < end, Walk.walker_id.isnot(None))
        .distinct()
        .count()
    )
    revenue_today = sum(float(w.price or 0) for w in walks_today)
    completed_today = sum(1 for w in walks_today if (w.status if isinstance(w.status, str) else w.status.value) == "completed")
    unpaid_count = (
        db.query(func.count(Walk.id))
        .filter(Walk.payment_status == PaymentStatus.unpaid.value, Walk.status == WalkStatus.completed.value)
        .scalar() or 0
    )
    unpaid_amount = (
        db.query(func.coalesce(func.sum(Walk.price), 0))
        .filter(Walk.payment_status == PaymentStatus.unpaid.value, Walk.status == WalkStatus.completed.value)
        .scalar() or 0
    )
    unassigned = sum(1 for w in walks_today if w.walker_id is None)

    return {
        "walks_today": len(walks_today),
        "completed_today": completed_today,
        "walkers_on_duty": walkers_on_duty,
        "revenue_today": revenue_today,
        "unpaid_count": unpaid_count,
        "unpaid_amount": float(unpaid_amount),
        "unassigned_today": unassigned,
    }


@router.get("/revenue-monthly")
def revenue_monthly(db: Session = Depends(get_db), _: User = Depends(get_current_user)) -> list[dict]:
    """Last 6 months of completed walk revenue, grouped by month."""
    rows = (
        db.query(
            func.date_trunc("month", Walk.completed_at).label("month"),
            func.sum(Walk.price).label("amount"),
            Walk.payment_method,
        )
        .filter(Walk.status == WalkStatus.completed.value, Walk.completed_at.isnot(None))
        .group_by("month", Walk.payment_method)
        .order_by("month")
        .all()
    )
    return [{"month": r.month.isoformat() if r.month else None, "amount": float(r.amount or 0), "method": r.payment_method} for r in rows]
