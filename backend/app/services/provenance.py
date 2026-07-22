from sqlalchemy.orm import Session

from app.models.provenance import ProvenanceRecord


def get_provenance(db: Session, entity_type: str, entity_id: int) -> list[ProvenanceRecord]:
    return (
        db.query(ProvenanceRecord)
        .filter(ProvenanceRecord.entity_type == entity_type, ProvenanceRecord.entity_id == entity_id)
        .order_by(ProvenanceRecord.fetched_at.desc())
        .all()
    )
