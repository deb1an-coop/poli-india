from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.models.post import Post
from app.schemas.schemas import SubtreeNode, PostSummary
from app.services import profile as profile_service
from app.services.hierarchy import get_tree_roots

router = APIRouter(prefix="/api/posts", tags=["posts"])


@router.get("/roots", response_model=list[PostSummary])
def list_tree_roots(tree_type: str = Query(..., pattern="^(administrative|political)$"), db: Session = Depends(get_db)):
    return [profile_service.post_summary(db, p) for p in get_tree_roots(db, tree_type)]


@router.get("/{post_id}/subtree", response_model=SubtreeNode)
def get_post_subtree(post_id: int, max_depth: int = 6, db: Session = Depends(get_db)):
    result = profile_service.subtree(db, post_id, max_depth=max_depth)
    if result is None:
        raise HTTPException(status_code=404, detail="Post not found")
    return result


@router.get("/{post_id}", response_model=PostSummary)
def get_post(post_id: int, db: Session = Depends(get_db)):
    post = db.get(Post, post_id)
    if post is None:
        raise HTTPException(status_code=404, detail="Post not found")
    return profile_service.post_summary(db, post)
