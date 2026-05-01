from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_admin
from app.db.session import get_db
from app.models import Walker
from app.models.user import User
from app.schemas.walker import WalkerOut, WalkerUpdate

router = APIRouter(prefix="/api/walkers", tags=["walkers"])


@router.get("", response_model=list[WalkerOut])
def list_walkers(db: Session = Depends(get_db), _: User = Depends(get_current_user)) -> list[Walker]:
    return db.query(Walker).order_by(Walker.display_name).all()


@router.get("/{walker_id}", response_model=WalkerOut)
def get_walker(walker_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)) -> Walker:
    w = db.get(Walker, walker_id)
    if not w:
        raise HTTPException(404, "walker not found")
    return w


@router.patch("/{walker_id}", response_model=WalkerOut)
def update_walker(
    walker_id: int,
    payload: WalkerUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> Walker:
    w = db.get(Walker, walker_id)
    if not w:
        raise HTTPException(404, "walker not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(w, k, v)
    db.commit()
    db.refresh(w)
    return w
