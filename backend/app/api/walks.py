from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.core.deps import get_current_user, require_admin
from app.db.session import get_db
from app.models import Customer, Dog, Walk, Walker
from app.models.user import User, UserRole
from app.models.walk import PaymentStatus, WalkStatus
from app.schemas.booking import (
    AssignmentSuggestion,
    FreeTextBookingIn,
    ParsedBooking,
)
from app.schemas.walk import (
    ConflictReport,
    WalkCreate,
    WalkOut,
    WalkStatusUpdate,
    WalkUpdate,
)
from app.services.assignment import AssignmentService
from app.services.factory import (
    get_ai_parser,
    get_assignment_service,
    get_calendar_sync,
    get_notification,
    get_payments,
)

router = APIRouter(prefix="/api/walks", tags=["walks"])


def _serialize(w: Walk) -> WalkOut:
    return WalkOut(
        id=w.id,
        customer_id=w.customer_id,
        dog_id=w.dog_id,
        walker_id=w.walker_id,
        scheduled_start=w.scheduled_start,
        duration_min=w.duration_min,
        service_type=w.service_type if isinstance(w.service_type, str) else w.service_type.value,
        status=w.status if isinstance(w.status, str) else w.status.value,
        price=float(w.price or 0),
        payment_method=w.payment_method,
        payment_status=w.payment_status if isinstance(w.payment_status, str) else w.payment_status.value,
        notes=w.notes,
        walker_notes=w.walker_notes,
        ai_summary=w.ai_summary,
        photo_urls=w.photo_urls or [],
        route_order=w.route_order,
        started_at=w.started_at,
        completed_at=w.completed_at,
        google_calendar_event_id=w.google_calendar_event_id,
        dog_name=w.dog.name if w.dog else None,
        customer_name=w.customer.name if w.customer else None,
        walker_name=w.walker.display_name if w.walker else None,
        address=w.customer.address if w.customer else None,
        apt=w.customer.apt if w.customer else None,
    )


def _walks_query(db: Session):
    return db.query(Walk).options(
        joinedload(Walk.dog),
        joinedload(Walk.customer),
        joinedload(Walk.walker),
    )


@router.get("", response_model=list[WalkOut])
def list_walks(
    start: datetime | None = None,
    end: datetime | None = None,
    walker_id: int | None = None,
    status_: str | None = Query(None, alias="status"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[WalkOut]:
    q = _walks_query(db)
    if start:
        q = q.filter(Walk.scheduled_start >= start)
    if end:
        q = q.filter(Walk.scheduled_start < end)
    if walker_id:
        q = q.filter(Walk.walker_id == walker_id)
    if status_:
        q = q.filter(Walk.status == status_)

    # walkers see only their own walks
    if user.role == UserRole.walker:
        my_walker = db.query(Walker).filter_by(user_id=user.id).first()
        if my_walker:
            q = q.filter(Walk.walker_id == my_walker.id)

    return [_serialize(w) for w in q.order_by(Walk.scheduled_start).all()]


@router.get("/today", response_model=list[WalkOut])
def todays_walks(
    db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> list[WalkOut]:
    now = datetime.now(timezone.utc)
    start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    end = start + timedelta(days=1)
    return list_walks(start=start, end=end, walker_id=None, status_=None, db=db, user=user)


@router.get("/{walk_id}", response_model=WalkOut)
def get_walk(walk_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)) -> WalkOut:
    w = _walks_query(db).filter(Walk.id == walk_id).first()
    if not w:
        raise HTTPException(404, "walk not found")
    return _serialize(w)


def _detect_conflicts(db: Session, walk: Walk) -> list[str]:
    issues: list[str] = []
    end = walk.scheduled_start + timedelta(minutes=walk.duration_min)

    # walker double-booked
    if walk.walker_id:
        overlap_walker = (
            db.query(Walk)
            .filter(
                Walk.id != walk.id,
                Walk.walker_id == walk.walker_id,
                Walk.status.in_([WalkStatus.scheduled.value, WalkStatus.en_route.value, WalkStatus.in_progress.value]),
                Walk.scheduled_start < end,
            )
            .all()
        )
        for o in overlap_walker:
            o_end = o.scheduled_start + timedelta(minutes=o.duration_min)
            if o_end > walk.scheduled_start:
                issues.append(f"Walker double-booked at {o.scheduled_start.isoformat()}")
                break

    # dog double-booked
    overlap_dog = (
        db.query(Walk)
        .filter(
            Walk.id != walk.id,
            Walk.dog_id == walk.dog_id,
            Walk.status.in_([WalkStatus.scheduled.value, WalkStatus.en_route.value, WalkStatus.in_progress.value]),
            Walk.scheduled_start < end,
        )
        .all()
    )
    for o in overlap_dog:
        o_end = o.scheduled_start + timedelta(minutes=o.duration_min)
        if o_end > walk.scheduled_start:
            issues.append(f"Same dog already booked at {o.scheduled_start.isoformat()}")
            break

    # walker zone coverage
    if walk.walker_id and walk.customer and walk.customer.zone:
        walker = db.get(Walker, walk.walker_id)
        if walker and walker.zones and walk.customer.zone not in walker.zones:
            issues.append(f"Walker doesn't cover zone {walk.customer.zone}")

    return issues


@router.post("", response_model=WalkOut)
def create_walk(payload: WalkCreate, db: Session = Depends(get_db), _: User = Depends(require_admin)) -> WalkOut:
    w = Walk(**payload.model_dump())
    db.add(w)
    db.commit()
    db.refresh(w)
    # push to calendar
    try:
        evt_id = get_calendar_sync().create_event(w)
        if evt_id:
            w.google_calendar_event_id = evt_id
            db.commit()
    except Exception:
        pass
    # confirmation SMS to customer
    try:
        get_notification().send_booking_confirmation(w)
    except Exception:
        pass
    return _serialize(_walks_query(db).filter(Walk.id == w.id).first())


@router.patch("/{walk_id}", response_model=WalkOut)
def update_walk(
    walk_id: int,
    payload: WalkUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> WalkOut:
    w = db.get(Walk, walk_id)
    if not w:
        raise HTTPException(404, "walk not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(w, k, v)
    db.commit()
    return _serialize(_walks_query(db).filter(Walk.id == walk_id).first())


@router.post("/{walk_id}/status", response_model=WalkOut)
def transition_status(
    walk_id: int,
    payload: WalkStatusUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> WalkOut:
    w = db.get(Walk, walk_id)
    if not w:
        raise HTTPException(404, "walk not found")
    # walker may only transition their own walk
    if user.role == UserRole.walker:
        my_walker = db.query(Walker).filter_by(user_id=user.id).first()
        if not my_walker or w.walker_id != my_walker.id:
            raise HTTPException(403, "not your walk")
    w.status = payload.status
    if payload.walker_notes:
        w.walker_notes = payload.walker_notes
    now = datetime.now(timezone.utc)
    if payload.status == WalkStatus.in_progress.value and not w.started_at:
        w.started_at = now
    if payload.status == WalkStatus.completed.value and not w.completed_at:
        w.completed_at = now
        # AI summary + payment link
        try:
            w.ai_summary = get_ai_parser().summarize_walk(w)
        except Exception:
            pass
        try:
            get_payments().on_walk_completed(w)
        except Exception:
            pass
        try:
            get_notification().send_walk_completed(w)
        except Exception:
            pass
    db.commit()
    return _serialize(_walks_query(db).filter(Walk.id == walk_id).first())


@router.get("/{walk_id}/conflicts", response_model=ConflictReport)
def conflicts_for_walk(walk_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)) -> ConflictReport:
    w = db.get(Walk, walk_id)
    if not w:
        raise HTTPException(404, "walk not found")
    issues = _detect_conflicts(db, w)
    return ConflictReport(has_conflict=bool(issues), conflicts=issues)


@router.get("/{walk_id}/suggestions", response_model=list[AssignmentSuggestion])
def suggest_walkers(walk_id: int, db: Session = Depends(get_db), _: User = Depends(require_admin)) -> list[AssignmentSuggestion]:
    w = db.get(Walk, walk_id)
    if not w:
        raise HTTPException(404, "walk not found")
    return AssignmentService(db, get_assignment_service()).top_3(w)


@router.post("/parse", response_model=ParsedBooking)
def parse_free_text(payload: FreeTextBookingIn, db: Session = Depends(get_db), _: User = Depends(require_admin)) -> ParsedBooking:
    return get_ai_parser().parse_booking(payload.text, db=db)


@router.delete("/{walk_id}", status_code=204)
def delete_walk(walk_id: int, db: Session = Depends(get_db), _: User = Depends(require_admin)) -> None:
    w = db.get(Walk, walk_id)
    if not w:
        raise HTTPException(404, "walk not found")
    try:
        get_calendar_sync().delete_event(w)
    except Exception:
        pass
    db.delete(w)
    db.commit()
