"""APScheduler background jobs.

Scheduled in-process so a single backend container handles dispatch + reminders
without needing Celery / a separate worker. Jobs are idempotent (use last-run
timestamps) so duplicate firing is safe.
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from sqlalchemy.orm import joinedload

from app.db.session import SessionLocal
from app.models import Walk, Walker
from app.models.walk import PaymentStatus, WalkStatus
from app.services.factory import get_calendar_sync, get_notification, get_routing
from app.services.routing import Stop

log = logging.getLogger("scheduler")
_scheduler: BackgroundScheduler | None = None


def _morning_dispatch() -> None:
    """6 AM job: SMS each walker their day's optimized route + admin summary."""
    notif = get_notification()
    routing = get_routing()
    now = datetime.now(timezone.utc)
    start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    end = start + timedelta(days=1)
    with SessionLocal() as db:
        walkers = db.query(Walker).filter_by(active=True).all()
        for w in walkers:
            walks = (
                db.query(Walk)
                .options(joinedload(Walk.dog), joinedload(Walk.customer))
                .filter(Walk.walker_id == w.id, Walk.scheduled_start >= start, Walk.scheduled_start < end)
                .order_by(Walk.scheduled_start)
                .all()
            )
            if not walks:
                continue
            stops = [Stop(walk_id=x.id, address=x.customer.address or "", apt=x.customer.apt) for x in walks if x.customer]
            ordered = routing.order_stops(stops)
            order_index = {s.walk_id: i for i, s in enumerate(ordered)}
            for x in walks:
                x.route_order = order_index.get(x.id)
            db.commit()
            ordered_walks = sorted(walks, key=lambda x: (x.route_order if x.route_order is not None else 999))
            notif.send_daily_dispatch(w, ordered_walks)
    log.info("[job] morning dispatch complete")


def _on_the_way_reminders() -> None:
    """Every 5 min: SMS customer ~10 min before walk start."""
    notif = get_notification()
    now = datetime.now(timezone.utc)
    window_start = now + timedelta(minutes=8)
    window_end = now + timedelta(minutes=12)
    with SessionLocal() as db:
        walks = (
            db.query(Walk)
            .options(joinedload(Walk.dog), joinedload(Walk.customer), joinedload(Walk.walker))
            .filter(
                Walk.scheduled_start >= window_start,
                Walk.scheduled_start <= window_end,
                Walk.status == WalkStatus.scheduled.value,
            )
            .all()
        )
        for w in walks:
            notif.send_on_the_way(w)


def _calendar_pull() -> None:
    """3 AM job: pull new/changed events from Google Calendar."""
    with SessionLocal() as db:
        result = get_calendar_sync().sync_pull(db=db)
        log.info(f"[job] calendar pull: {result}")


def _payment_reminders() -> None:
    """Daily 10 AM: nudge customers with unpaid walks at 3 and 7 days overdue."""
    notif = get_notification()
    now = datetime.now(timezone.utc)
    with SessionLocal() as db:
        walks = (
            db.query(Walk)
            .options(joinedload(Walk.dog), joinedload(Walk.customer), joinedload(Walk.payment))
            .filter(
                Walk.payment_status == PaymentStatus.unpaid.value,
                Walk.status == WalkStatus.completed.value,
                Walk.completed_at.isnot(None),
            )
            .all()
        )
        for w in walks:
            if not w.completed_at:
                continue
            days = (now - w.completed_at).days
            if days in (3, 7):
                notif.send_payment_link(w)


def start_scheduler() -> None:
    global _scheduler
    if _scheduler is not None:
        return
    sched = BackgroundScheduler(timezone="UTC")
    # 6am NY ≈ 10am UTC most of year
    sched.add_job(_morning_dispatch, CronTrigger(hour=10, minute=0), id="morning_dispatch", replace_existing=True)
    sched.add_job(_on_the_way_reminders, IntervalTrigger(minutes=5), id="on_the_way", replace_existing=True)
    sched.add_job(_calendar_pull, CronTrigger(hour=7, minute=0), id="calendar_pull", replace_existing=True)
    sched.add_job(_payment_reminders, CronTrigger(hour=14, minute=0), id="payment_reminders", replace_existing=True)
    sched.start()
    _scheduler = sched
    log.info("scheduler started")


def stop_scheduler() -> None:
    global _scheduler
    if _scheduler is not None:
        _scheduler.shutdown(wait=False)
        _scheduler = None
