from __future__ import annotations

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.models.person import Person
from app.models.post import Post
from app.models.jurisdiction import Jurisdiction
from app.models.geo import PincodeMapping
from app.schemas.schemas import SearchResultItem


def search(db: Session, query: str, limit: int = 20) -> list[SearchResultItem]:
    q = query.strip()
    if not q:
        return []
    results: list[SearchResultItem] = []

    if q.isdigit() and len(q) == 6:
        pincode_matches = db.query(PincodeMapping).filter(PincodeMapping.pincode == q).all()
        for pm in pincode_matches:
            results.append(
                SearchResultItem(
                    result_type="jurisdiction",
                    id=pm.jurisdiction_id,
                    label=f"PIN {pm.pincode} -- {pm.district_name}, {pm.state_name}",
                    subtitle="PIN code area",
                    jurisdiction_id=pm.jurisdiction_id,
                )
            )

    like = f"%{q}%"

    for person in db.query(Person).filter(Person.canonical_name.ilike(like)).limit(limit).all():
        results.append(
            SearchResultItem(result_type="person", id=person.id, label=person.canonical_name, subtitle="Official")
        )

    for post in (
        db.query(Post)
        .filter(or_(Post.title.ilike(like)))
        .limit(limit)
        .all()
    ):
        results.append(
            SearchResultItem(
                result_type="post",
                id=post.id,
                label=post.title,
                subtitle=f"{post.tree_type.capitalize()} post",
                jurisdiction_id=post.jurisdiction_id,
            )
        )

    for jurisdiction in db.query(Jurisdiction).filter(Jurisdiction.name.ilike(like)).limit(limit).all():
        results.append(
            SearchResultItem(
                result_type="jurisdiction",
                id=jurisdiction.id,
                label=jurisdiction.name,
                subtitle=jurisdiction.level.replace("_", " ").title(),
                jurisdiction_id=jurisdiction.id,
            )
        )

    return results[:limit]
