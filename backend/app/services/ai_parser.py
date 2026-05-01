"""AIParserService — Gemini-backed natural-language parsing + walk summaries.

Mock adapter does best-effort regex parsing so the booking flow is testable
offline. All prompts live in app/prompts/ai_parser.py.
"""
from __future__ import annotations

import json
import logging
import re
from datetime import datetime, timedelta, timezone
from typing import Protocol

from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import Dog, Walk, Walker
from app.prompts.ai_parser import (
    PARSE_BOOKING_SYSTEM,
    PARSE_BOOKING_USER,
    PARSE_CALENDAR_EVENT_SYSTEM,
    PARSE_CALENDAR_EVENT_USER,
    WALK_SUMMARY_SYSTEM,
    WALK_SUMMARY_USER,
)
from app.schemas.booking import ParsedBooking

log = logging.getLogger("ai_parser")


class AIParserAdapter(Protocol):
    def parse_booking(self, text: str, *, db: Session) -> ParsedBooking: ...
    def parse_calendar_event(self, *, title: str, description: str, location: str,
                              start: str, end: str, color_id: str) -> dict: ...
    def summarize_walk(self, walk: Walk) -> str: ...


# ---------------- Mock adapter ----------------

_DURATION_RE = re.compile(r"(\d+)\s*(?:min|m)\b", re.I)
_HOUR_RE = re.compile(r"(\d+)\s*(?:hour|hr|h)\b", re.I)
_TIME_RE = re.compile(r"\b(\d{1,2})(?::(\d{2}))?\s*(am|pm)?\b", re.I)
_WEEKDAYS = {"mon": 0, "tue": 1, "wed": 2, "thu": 3, "fri": 4, "sat": 5, "sun": 6}


def _next_weekday(anchor: datetime, target: int) -> datetime:
    days_ahead = (target - anchor.weekday()) % 7
    if days_ahead == 0:
        days_ahead = 7
    return (anchor + timedelta(days=days_ahead)).replace(hour=10, minute=0)


def _resolve_when(text: str, anchor: datetime) -> datetime | None:
    t = text.lower()
    base: datetime | None = None

    if "tomorrow" in t:
        base = (anchor + timedelta(days=1)).replace(hour=10, minute=0)
    elif "today" in t:
        base = anchor.replace(hour=anchor.hour + 1, minute=0)
    else:
        for name, idx in _WEEKDAYS.items():
            if name in t:
                base = _next_weekday(anchor, idx)
                break
    if base is None:
        return None

    m = _TIME_RE.search(t)
    if m:
        hh = int(m.group(1))
        mm = int(m.group(2) or 0)
        ap = m.group(3)
        if ap and ap.lower() == "pm" and hh < 12:
            hh += 12
        if ap and ap.lower() == "am" and hh == 12:
            hh = 0
        if not ap and hh < 8:
            hh += 12
        base = base.replace(hour=hh, minute=mm)
    return base


class MockAIParserAdapter:
    def parse_booking(self, text: str, *, db: Session) -> ParsedBooking:
        anchor = datetime.now(timezone.utc)
        dog_name = None
        for d in db.query(Dog).all():
            if re.search(rf"\b{re.escape(d.name)}\b", text, re.I):
                dog_name = d.name
                break

        walker_name = None
        for w in db.query(Walker).all():
            if re.search(rf"\b{re.escape(w.display_name)}\b", text, re.I):
                walker_name = w.display_name
                break

        duration = None
        if mh := _HOUR_RE.search(text):
            duration = int(mh.group(1)) * 60
        if md := _DURATION_RE.search(text):
            duration = int(md.group(1))

        when = _resolve_when(text, anchor)

        service = "walk"
        if "boarding" in text.lower() or "stay" in text.lower():
            service = "boarding"
        elif "park" in text.lower():
            service = "dog_park"
        elif "daycare" in text.lower():
            service = "daycare"

        return ParsedBooking(
            dog_name=dog_name,
            walker_name=walker_name,
            when=when,
            duration_min=duration or 30,
            service_type=service,
            notes=None,
            confidence=0.6 if dog_name and when else 0.3,
            raw=text,
        )

    def parse_calendar_event(self, *, title: str, description: str, location: str,
                              start: str, end: str, color_id: str) -> dict:
        # very simple regex-based parser — mock only
        text = " ".join(filter(None, [title, description, location]))
        return {
            "dog_name": next(iter(re.findall(r"\b[A-Z][a-z]+\b", title)), None),
            "customer_name": None,
            "walker_color_hint": color_id,
            "address": location or None,
            "apt": next(iter(re.findall(r"(?:Apt|Ap)\s*\.?\s*([0-9A-Z]+)", text, re.I)), None),
            "duration_min": 30,
            "service_type": "walk",
            "confidence": 0.4,
        }

    def summarize_walk(self, walk: Walk) -> str:
        dog = walk.dog.name if walk.dog else "Your dog"
        return (
            f"{dog} had a great {walk.duration_min}-min walk and was well-behaved on leash. "
            f"All happy and home safe!"
        )


# ---------------- Real Gemini adapter ----------------

class GeminiAIParserAdapter:
    def __init__(self, api_key: str, model: str) -> None:
        # TODO: defer import until first call so mock-only deployments don't need google-generativeai
        import google.generativeai as genai  # type: ignore
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel(model)

    def _json_call(self, system: str, user: str) -> dict:
        prompt = f"{system}\n\n{user}\n\nReturn ONLY valid JSON."
        try:
            resp = self.model.generate_content(prompt)
            txt = (resp.text or "").strip()
            # strip markdown code fences if present
            if txt.startswith("```"):
                txt = re.sub(r"^```(?:json)?\n?", "", txt)
                txt = re.sub(r"\n?```$", "", txt)
            return json.loads(txt)
        except Exception as exc:  # pragma: no cover
            log.warning(f"gemini parse failed: {exc}")
            return {}

    def parse_booking(self, text: str, *, db: Session) -> ParsedBooking:
        walker_names = ", ".join(w.display_name for w in db.query(Walker).all())
        dog_names = ", ".join(d.name for d in db.query(Dog).all())
        user = PARSE_BOOKING_USER.format(
            today=datetime.now(timezone.utc).isoformat(),
            walker_names=walker_names, dog_names=dog_names, text=text,
        )
        data = self._json_call(PARSE_BOOKING_SYSTEM, user)
        return ParsedBooking(
            dog_name=data.get("dog_name"),
            customer_name=data.get("customer_name"),
            walker_name=data.get("walker_name"),
            when=datetime.fromisoformat(data["when"]) if data.get("when") else None,
            duration_min=data.get("duration_min") or 30,
            service_type=data.get("service_type") or "walk",
            notes=data.get("notes"),
            confidence=float(data.get("confidence") or 0),
            raw=text,
        )

    def parse_calendar_event(self, **kwargs) -> dict:
        user = PARSE_CALENDAR_EVENT_USER.format(**kwargs)
        return self._json_call(PARSE_CALENDAR_EVENT_SYSTEM, user)

    def summarize_walk(self, walk: Walk) -> str:
        user = WALK_SUMMARY_USER.format(
            dog_name=walk.dog.name if walk.dog else "the dog",
            breed=(walk.dog.breed if walk.dog and walk.dog.breed else "mixed"),
            duration_min=walk.duration_min,
            walker_note=walk.walker_notes or "no notes",
            behavior_flags=", ".join(walk.dog.behavior_flags) if walk.dog and walk.dog.behavior_flags else "none",
        )
        try:
            prompt = f"{WALK_SUMMARY_SYSTEM}\n\n{user}"
            resp = self.model.generate_content(prompt)
            return (resp.text or "").strip()
        except Exception:  # pragma: no cover
            return MockAIParserAdapter().summarize_walk(walk)
