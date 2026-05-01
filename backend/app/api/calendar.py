"""Google Calendar OAuth + import + sync routes.

Uses the CalendarSyncService — the mock adapter pretends to import a few
canned events so the review UI is testable offline.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.deps import require_admin
from app.db.session import get_db
from app.models.user import User
from app.services.factory import get_calendar_sync

router = APIRouter(prefix="/api/calendar", tags=["calendar"])


@router.get("/oauth/start")
def oauth_start(_: User = Depends(require_admin)) -> dict:
    return {"url": get_calendar_sync().oauth_start_url()}


@router.get("/oauth/callback")
def oauth_callback(code: str = "", db: Session = Depends(get_db)) -> dict:
    return get_calendar_sync().oauth_callback(code, db=db)


@router.get("/preview-import")
def preview_import(_: User = Depends(require_admin), db: Session = Depends(get_db)) -> list[dict]:
    """Pulls events from Google Calendar (or returns mock fixtures) parsed into
    structured draft walks. Admin reviews + confirms before commit.
    """
    return get_calendar_sync().preview_import(db=db)


@router.post("/commit-import")
def commit_import(rows: list[dict], _: User = Depends(require_admin), db: Session = Depends(get_db)) -> dict:
    return get_calendar_sync().commit_import(rows, db=db)


@router.post("/sync-now")
def sync_now(_: User = Depends(require_admin), db: Session = Depends(get_db)) -> dict:
    return get_calendar_sync().sync_pull(db=db)
