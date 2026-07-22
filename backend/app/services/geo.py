from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.geo import PincodeMapping
from app.models.jurisdiction import Jurisdiction
from app.models.post import Post
from app.services.profile import post_summary


def lookup_pincode(db: Session, pincode: str) -> dict | None:
    mapping = db.query(PincodeMapping).filter(PincodeMapping.pincode == pincode).first()
    if mapping is None:
        return None

    jurisdiction = db.get(Jurisdiction, mapping.jurisdiction_id)

    # Walk up from this jurisdiction to the root, collecting every post
    # (both trees) attached at each level -- this is "who governs me" for a
    # citizen who only knows their PIN code.
    officials = []
    node = jurisdiction
    while node is not None:
        posts = db.query(Post).filter(Post.jurisdiction_id == node.id).order_by(Post.tree_type, Post.title).all()
        officials.extend(post_summary(db, p) for p in posts)
        node = db.get(Jurisdiction, node.parent_id) if node.parent_id else None

    return {
        "pincode": mapping.pincode,
        "district_name": mapping.district_name,
        "state_name": mapping.state_name,
        "jurisdiction": jurisdiction,
        "officials": officials,
    }
