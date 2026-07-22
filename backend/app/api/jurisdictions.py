from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.models.jurisdiction import Jurisdiction
from app.models.post import Post
from app.schemas.schemas import JurisdictionWithChildren, JurisdictionOut
from app.services.profile import post_summary

router = APIRouter(prefix="/api/jurisdictions", tags=["jurisdictions"])


@router.get("/roots", response_model=list[JurisdictionOut])
def list_roots(db: Session = Depends(get_db)):
    return db.query(Jurisdiction).filter(Jurisdiction.level == "national").all()


@router.get("/{jurisdiction_id}", response_model=JurisdictionWithChildren)
def get_jurisdiction(jurisdiction_id: int, db: Session = Depends(get_db)):
    jurisdiction = db.get(Jurisdiction, jurisdiction_id)
    if jurisdiction is None:
        raise HTTPException(status_code=404, detail="Jurisdiction not found")

    children = db.query(Jurisdiction).filter(Jurisdiction.parent_id == jurisdiction.id).order_by(Jurisdiction.name).all()
    posts = db.query(Post).filter(Post.jurisdiction_id == jurisdiction.id).order_by(Post.title).all()

    return JurisdictionWithChildren(
        id=jurisdiction.id,
        name=jurisdiction.name,
        level=jurisdiction.level,
        parent_id=jurisdiction.parent_id,
        children=[JurisdictionOut.model_validate(c) for c in children],
        administrative_posts=[post_summary(db, p) for p in posts if p.tree_type == "administrative"],
        political_posts=[post_summary(db, p) for p in posts if p.tree_type == "political"],
    )
