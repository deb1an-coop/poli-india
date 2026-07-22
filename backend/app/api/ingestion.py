from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.models.ingestion import IngestionRun
from app.schemas.schemas import IngestionRunOut

router = APIRouter(prefix="/api/ingestion-runs", tags=["ingestion"])


@router.get("", response_model=list[IngestionRunOut])
def list_ingestion_runs(db: Session = Depends(get_db)):
    return db.query(IngestionRun).order_by(IngestionRun.started_at.desc()).limit(100).all()
