from __future__ import annotations

import json

from sqlalchemy import func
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


def districts_geojson(db: Session) -> dict:
    """All districts with boundary geometry + officeholder counts, as a
    GeoJSON FeatureCollection -- the shape deck.gl's GeoJsonLayer consumes
    natively for the map view.
    """
    districts = db.query(Jurisdiction).filter(Jurisdiction.level == "district").all()
    parents = {j.id: j for j in db.query(Jurisdiction).filter(Jurisdiction.level == "state").all()}

    counts = (
        db.query(Post.jurisdiction_id, Post.tree_type, func.count(Post.id))
        .filter(Post.jurisdiction_id.in_([d.id for d in districts]))
        .group_by(Post.jurisdiction_id, Post.tree_type)
        .all()
    )
    count_map: dict[tuple[int, str], int] = {(jid, tree_type): n for jid, tree_type, n in counts}

    features = []
    for district in districts:
        if not district.boundary_geojson:
            continue
        state = parents.get(district.parent_id)
        features.append(
            {
                "type": "Feature",
                "properties": {
                    "jurisdiction_id": district.id,
                    "name": district.name,
                    "state_name": state.name if state else "",
                    "administrative_post_count": count_map.get((district.id, "administrative"), 0),
                    "political_post_count": count_map.get((district.id, "political"), 0),
                    "centroid_lat": district.centroid_lat,
                    "centroid_lon": district.centroid_lon,
                },
                "geometry": json.loads(district.boundary_geojson),
            }
        )

    return {"type": "FeatureCollection", "features": features}
