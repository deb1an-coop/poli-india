from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.models.correction import CorrectionRequest
from app.schemas.schemas import CorrectionRequestIn, CorrectionRequestOut

router = APIRouter(prefix="/api/corrections", tags=["corrections"])


@router.post("", response_model=CorrectionRequestOut, status_code=201)
def submit_correction(payload: CorrectionRequestIn, db: Session = Depends(get_db)):
    correction = CorrectionRequest(
        entity_type=payload.entity_type,
        entity_id=payload.entity_id,
        field_name=payload.field_name,
        message=payload.message,
        requester_contact=payload.requester_contact,
        status="open",
    )
    db.add(correction)
    db.commit()
    db.refresh(correction)
    return correction
