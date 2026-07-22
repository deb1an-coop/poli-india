from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.schemas.schemas import PersonProfileOut
from app.services.profile import person_profile

router = APIRouter(prefix="/api/people", tags=["people"])


@router.get("/{person_id}", response_model=PersonProfileOut)
def get_person(person_id: int, db: Session = Depends(get_db)):
    profile = person_profile(db, person_id)
    if profile is None:
        raise HTTPException(status_code=404, detail="Person not found")
    return profile
