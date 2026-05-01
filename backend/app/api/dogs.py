from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_admin
from app.db.session import get_db
from app.models import Dog
from app.models.user import User
from app.schemas.dog import DogCreate, DogOut, DogUpdate

router = APIRouter(prefix="/api/dogs", tags=["dogs"])


@router.get("", response_model=list[DogOut])
def list_dogs(db: Session = Depends(get_db), _: User = Depends(get_current_user)) -> list[Dog]:
    return db.query(Dog).order_by(Dog.name).all()


@router.get("/{dog_id}", response_model=DogOut)
def get_dog(dog_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)) -> Dog:
    d = db.get(Dog, dog_id)
    if not d:
        raise HTTPException(404, "dog not found")
    return d


@router.post("", response_model=DogOut)
def create_dog(payload: DogCreate, db: Session = Depends(get_db), _: User = Depends(require_admin)) -> Dog:
    d = Dog(**payload.model_dump())
    db.add(d)
    db.commit()
    db.refresh(d)
    return d


@router.patch("/{dog_id}", response_model=DogOut)
def update_dog(
    dog_id: int,
    payload: DogUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> Dog:
    d = db.get(Dog, dog_id)
    if not d:
        raise HTTPException(404, "dog not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(d, k, v)
    db.commit()
    db.refresh(d)
    return d
