"""Shared upsert logic for any connector that populates the *political*
Post tree with an elected officeholder: Parliament (Sansad), state
legislative assemblies, and local bodies (municipal corporations,
panchayats) all publish member directories in this same shape (member name,
post/seat, jurisdiction, party). Subclassing this instead of re-implementing
`upsert_record` per source keeps that logic in one place.
"""

from __future__ import annotations

from typing import Iterable

from sqlalchemy.orm import Session

from app.connectors.base import BaseConnector
from app.models.jurisdiction import Jurisdiction
from app.models.post import Post
from app.models.tenure import Tenure, PoliticalAffiliation
from app.services.entity_resolution import find_or_create_person


class ElectedOfficeConnector(BaseConnector):
    def fetch_raw_records(self) -> Iterable[dict]:
        yield from self.load_fixture()

    def upsert_record(self, db: Session, raw: dict) -> tuple[Tenure | None, bool]:
        post = (
            db.query(Post)
            .join(Jurisdiction, Post.jurisdiction_id == Jurisdiction.id)
            .filter(
                Post.title == raw["post_title"],
                Post.tree_type == "political",
                Jurisdiction.name == raw["jurisdiction_name"],
            )
            .first()
        )
        if post is None:
            return None, False

        person, created_person = find_or_create_person(db, raw["member_name"])

        existing_tenure = (
            db.query(Tenure)
            .filter(Tenure.person_id == person.id, Tenure.post_id == post.id, Tenure.is_current == True)  # noqa: E712
            .first()
        )
        if existing_tenure:
            tenure, changed = existing_tenure, created_person
        else:
            for prior in db.query(Tenure).filter(Tenure.post_id == post.id, Tenure.is_current == True).all():  # noqa: E712
                prior.is_current = False
            tenure = Tenure(person_id=person.id, post_id=post.id, is_current=True)
            db.add(tenure)
            db.flush()
            changed = True

        if raw.get("party_name"):
            has_affiliation = (
                db.query(PoliticalAffiliation).filter(PoliticalAffiliation.tenure_id == tenure.id).first()
            )
            if not has_affiliation:
                db.add(
                    PoliticalAffiliation(
                        tenure_id=tenure.id,
                        party_name=raw["party_name"],
                        party_abbreviation=raw.get("party_abbreviation"),
                    )
                )
                changed = True

        self.record_provenance(
            db,
            entity_type="tenure",
            entity_id=tenure.id,
            source_url=raw.get("source_url", ""),
            confidence=raw.get("confidence", "seed_demo"),
            notes=raw.get("provenance_notes"),
        )
        return tenure, changed
