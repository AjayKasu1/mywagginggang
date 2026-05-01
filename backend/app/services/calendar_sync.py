"""CalendarSyncService — two-way sync with the owner's Google Calendar.

The mock adapter pretends to import a handful of legacy events so the
review-and-confirm UI is testable offline. The real adapter wires up OAuth
and the actual Google Calendar API.
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Protocol

from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import Customer, Dog, Walk, Walker
from app.models.walk import WalkStatus

log = logging.getLogger("calendar_sync")


class CalendarSyncAdapter(Protocol):
    def oauth_start_url(self) -> str: ...
    def oauth_callback(self, code: str, *, db: Session) -> dict: ...
    def preview_import(self, *, db: Session) -> list[dict]: ...
    def commit_import(self, rows: list[dict], *, db: Session) -> dict: ...
    def sync_pull(self, *, db: Session) -> dict: ...
    def create_event(self, walk: Walk) -> str | None: ...
    def update_event(self, walk: Walk) -> None: ...
    def delete_event(self, walk: Walk) -> None: ...


class MockCalendarSyncAdapter:
    """Pretends to read events from the owner's calendar so the import-review
    flow can be demoed offline.
    """

    def oauth_start_url(self) -> str:
        return "https://mock-oauth.local/authorize?next=/api/calendar/oauth/callback&code=fake"

    def oauth_callback(self, code: str, *, db: Session) -> dict:
        return {"connected": True, "calendar": "owner@gmail.com (mock)"}

    def preview_import(self, *, db: Session) -> list[dict]:
        # Realistic mix of inconsistent calendar titles
        now = datetime.now(timezone.utc)
        samples = [
            ("Buddy 10–11", "212 Warren Apt 12L", now + timedelta(days=1, hours=2), 60, "10"),
            ("Magda to walk Wookiee at 450 North End Ave, Apt 20A", "", now + timedelta(days=1, hours=3), 30, "11"),
            ("Walk for Eddie & Zane", "300 North End Ap 14N", now + timedelta(days=2), 45, "9"),
            ("BOARDING — Pancho 3 nights", "400 Chambers 23K", now + timedelta(days=3), 60 * 24 * 3, "5"),
            ("Bailey morning", "400 Chambers 16M", now + timedelta(days=1, hours=1), 60, "10"),
        ]
        rows: list[dict] = []
        for title, location, start, dur, color in samples:
            rows.append({
                "raw_title": title,
                "raw_location": location,
                "raw_color_id": color,
                "start": start.isoformat(),
                "duration_min": dur,
                "parsed": {
                    "dog_name": title.split()[0].rstrip(","),
                    "address": location,
                    "duration_min": dur,
                    "service_type": "boarding" if "BOARDING" in title else "walk",
                },
                "needs_review": True,
            })
        return rows

    def commit_import(self, rows: list[dict], *, db: Session) -> dict:
        created = 0
        for r in rows:
            parsed = r.get("parsed") or {}
            dog_name = (parsed.get("dog_name") or "").strip()
            if not dog_name:
                continue
            dog = db.query(Dog).filter(Dog.name.ilike(dog_name)).first()
            if not dog:
                continue
            walk = Walk(
                customer_id=dog.customer_id,
                dog_id=dog.id,
                scheduled_start=datetime.fromisoformat(r["start"]),
                duration_min=parsed.get("duration_min") or 30,
                service_type=parsed.get("service_type") or "walk",
                status=WalkStatus.draft.value,
            )
            db.add(walk)
            created += 1
        db.commit()
        return {"created": created}

    def sync_pull(self, *, db: Session) -> dict:
        # Mock: pretend nothing new came in
        return {"new": 0, "updated": 0}

    def create_event(self, walk: Walk) -> str | None:
        return f"mock-evt-{walk.id}"

    def update_event(self, walk: Walk) -> None:
        log.info(f"[mock-cal] update walk {walk.id}")

    def delete_event(self, walk: Walk) -> None:
        log.info(f"[mock-cal] delete walk {walk.id}")


class GoogleCalendarSyncAdapter:
    """Real adapter using google-api-python-client.

    TODO: implement OAuth 2 flow:
      1. /oauth/start -> build flow with installed-app or web client, return auth URL
      2. /oauth/callback -> exchange code for refresh_token, persist on owner User row
      3. preview_import -> call events().list() over the last 2 years + future,
         pass each event to AIParserService.parse_calendar_event()
      4. create_event/update/delete -> events().insert/patch/delete
      5. sync_pull -> use sync tokens (nextSyncToken) for incremental sync
    """

    def __init__(self, client_id: str, client_secret: str, redirect_uri: str) -> None:
        self.client_id = client_id
        self.client_secret = client_secret
        self.redirect_uri = redirect_uri

    def oauth_start_url(self) -> str:
        raise NotImplementedError("GoogleCalendarSyncAdapter.oauth_start_url — TODO")

    def oauth_callback(self, code: str, *, db: Session) -> dict:
        raise NotImplementedError("GoogleCalendarSyncAdapter.oauth_callback — TODO")

    def preview_import(self, *, db: Session) -> list[dict]:
        raise NotImplementedError("GoogleCalendarSyncAdapter.preview_import — TODO")

    def commit_import(self, rows: list[dict], *, db: Session) -> dict:
        raise NotImplementedError("GoogleCalendarSyncAdapter.commit_import — TODO")

    def sync_pull(self, *, db: Session) -> dict:
        raise NotImplementedError("GoogleCalendarSyncAdapter.sync_pull — TODO")

    def create_event(self, walk: Walk) -> str | None:
        raise NotImplementedError("GoogleCalendarSyncAdapter.create_event — TODO")

    def update_event(self, walk: Walk) -> None:
        raise NotImplementedError("GoogleCalendarSyncAdapter.update_event — TODO")

    def delete_event(self, walk: Walk) -> None:
        raise NotImplementedError("GoogleCalendarSyncAdapter.delete_event — TODO")
