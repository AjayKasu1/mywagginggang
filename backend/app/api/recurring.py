from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_admin
from app.db.session import get_db
from app.models import RecurringWalk
from app.models.user import User
from app.schemas.recurring import RecurringWalkCreate, RecurringWalkOut

router = APIRouter(prefix="/api/recurring", tags=["recurring"])


@router.get("", response_model=list[RecurringWalkOut])
def list_recurring(db: Session = Depends(get_db), _: User = Depends(get_current_user)) -> list[RecurringWalk]:
    return db.query(RecurringWalk).filter_by(active=True).all()


@router.post("", response_model=RecurringWalkOut)
def create_recurring(payload: RecurringWalkCreate, db: Session = Depends(get_db), _: User = Depends(require_admin)) -> RecurringWalk:
    r = RecurringWalk(**payload.model_dump())
    db.add(r)
    db.commit()
    db.refresh(r)
    return r


@router.delete("/{rid}", status_code=204)
def delete_recurring(rid: int, db: Session = Depends(get_db), _: User = Depends(require_admin)) -> None:
    r = db.get(RecurringWalk, rid)
    if not r:
        raise HTTPException(404, "not found")
    r.active = False
    db.commit()
