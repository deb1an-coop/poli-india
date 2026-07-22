from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.schemas.schemas import SearchResultItem
from app.services.search import search as search_service

router = APIRouter(prefix="/api/search", tags=["search"])


@router.get("", response_model=list[SearchResultItem])
def search(q: str = Query(..., min_length=1), db: Session = Depends(get_db)):
    return search_service(db, q)
