"""Rule-based walker assignment.

Produces top-3 candidates ranked by:
  1. Available at requested time (hard filter — weekly_schedule)
  2. Covers customer's zone (hard filter)
  3. Under daily capacity (hard filter)
  4. Lowest travel time from previous walk that day (RoutingService)
  5. Tiebreaker: has walked this dog before
"""
from __future__ import annotations

from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.models import Walk, Walker
from app.models.walk import WalkStatus
from app.schemas.booking import AssignmentSuggestion
from app.services.routing import RoutingAdapter

_DAY_KEYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]


class AssignmentService:
    def __init__(self, db: Session, routing: RoutingAdapter) -> None:
        self.db = db
        self.routing = routing

    def top_3(self, walk: Walk) -> list[AssignmentSuggestion]:
        candidates = self.db.query(Walker).filter(Walker.active.is_(True)).all()
        scored: list[AssignmentSuggestion] = []
        when = walk.scheduled_start
        end = when + timedelta(minutes=walk.duration_min)
        zone = walk.customer.zone if walk.customer else None
        day_key = _DAY_KEYS[when.weekday()]
        time_str = when.strftime("%H:%M")

        for w in candidates:
            reasons: list[str] = []

            sched = (w.weekly_schedule or {}).get(day_key) if w.weekly_schedule else None
            if not sched:
                continue
            if not (sched.get("start", "00:00") <= time_str <= sched.get("end", "23:59")):
                continue
            reasons.append(f"available {sched.get('start')}–{sched.get('end')} on {day_key}")

            if zone and w.zones and zone not in w.zones:
                continue
            if zone:
                reasons.append(f"covers {zone}")

            day_start = when.replace(hour=0, minute=0, second=0, microsecond=0)
            day_end = day_start + timedelta(days=1)
            todays_walks = (
                self.db.query(Walk)
                .filter(
                    Walk.walker_id == w.id,
                    Walk.scheduled_start >= day_start,
                    Walk.scheduled_start < day_end,
                    Walk.status != WalkStatus.cancelled.value,
                )
                .order_by(Walk.scheduled_start)
                .all()
            )
            if len(todays_walks) >= w.daily_capacity:
                continue
            reasons.append(f"{len(todays_walks)}/{w.daily_capacity} walks today")

            # double-book check
            for tw in todays_walks:
                tw_end = tw.scheduled_start + timedelta(minutes=tw.duration_min)
                if tw.scheduled_start < end and tw_end > when:
                    break
            else:
                pass  # no overlap; continue

            # travel from previous stop
            prev = None
            for tw in todays_walks:
                if tw.scheduled_start <= when:
                    prev = tw
            travel_min = 0.0
            if prev and prev.customer and walk.customer and walk.customer.address:
                travel_min = self.routing.travel_time_minutes(prev.customer.address, walk.customer.address)
                reasons.append(f"{int(travel_min)}-min walk from previous stop")
            else:
                reasons.append("first stop of the day")

            # has walked this dog before?
            history_count = (
                self.db.query(Walk)
                .filter(Walk.walker_id == w.id, Walk.dog_id == walk.dog_id, Walk.status == WalkStatus.completed.value)
                .count()
            )
            if history_count > 0:
                reasons.append(f"has walked {walk.dog.name if walk.dog else 'this dog'} {history_count}× before")

            # lower score is better
            score = travel_min - (history_count * 2)
            scored.append(
                AssignmentSuggestion(
                    walker_id=w.id,
                    walker_name=w.display_name,
                    score=score,
                    reasons=reasons,
                )
            )

        scored.sort(key=lambda s: s.score)
        return scored[:3]
