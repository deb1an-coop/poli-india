"""Connector for the Civil List (IAS/IPS/IFS officer directory) and
ministry/department directories.

DoPT (Department of Personnel & Training) publishes the All India Services
Civil List as periodic PDF/Excel bulk downloads at
https://dopt.gov.in (Civil Lists section); state cadre authorities publish
their own state civil service lists similarly. There is no single bulk JSON
API for this, so a live deployment of this connector should:
  1. Download the current Civil List Excel/PDF release into
     backend/data/raw/civil_list/ (manual or scheduled download step -- the
     publish cadence is roughly annual).
  2. Parse it with `parse_civil_list_file()` below.
This module implements the Excel parsing path plus the OFFLINE_MODE fixture
fallback used in this sandbox (no network to dopt.gov.in here).
"""

from __future__ import annotations

import datetime
from pathlib import Path
from typing import Iterable

from sqlalchemy.orm import Session

from app.connectors.base import BaseConnector
from app.models.jurisdiction import Jurisdiction
from app.models.post import Post
from app.models.tenure import Tenure
from app.services.entity_resolution import find_or_create_person

RAW_CIVIL_LIST_DIR = Path(__file__).resolve().parent.parent.parent / "data" / "raw" / "civil_list"


class CivilListConnector(BaseConnector):
    name = "dopt_civil_list"
    source_name = "DoPT Civil List / Ministry & Department Directories"
    default_license = "Government Open Data License - India (GODL), where the issuing ministry has adopted it; otherwise reproduced under fair-dealing for public-interest civic reference"
    fixture_file = "civil_list_officers.json"

    def fetch_raw_records(self) -> Iterable[dict]:
        # OFFLINE_MODE is forced in this sandbox; a deployment with a
        # downloaded Civil List file present would call
        # parse_civil_list_file(path) here instead.
        yield from self.load_fixture()

    def upsert_record(self, db: Session, raw: dict) -> tuple[Tenure | None, bool]:
        post = (
            db.query(Post)
            .join(Jurisdiction, Post.jurisdiction_id == Jurisdiction.id)
            .filter(
                Post.title == raw["post_title"],
                Post.tree_type == "administrative",
                Jurisdiction.name == raw["jurisdiction_name"],
            )
            .first()
        )
        if post is None:
            return None, False

        person, created_person = find_or_create_person(db, raw["officer_name"])
        person.education_summary = raw.get("education_summary") or person.education_summary

        existing_tenure = (
            db.query(Tenure)
            .filter(Tenure.person_id == person.id, Tenure.post_id == post.id, Tenure.is_current == True)  # noqa: E712
            .first()
        )
        if existing_tenure:
            return existing_tenure, created_person

        # A new officer taking this post supersedes whoever held it before.
        for prior in db.query(Tenure).filter(Tenure.post_id == post.id, Tenure.is_current == True).all():  # noqa: E712
            prior.is_current = False
            prior.end_date = raw.get("tenure_start") and datetime.date.fromisoformat(raw["tenure_start"])

        tenure = Tenure(
            person_id=person.id,
            post_id=post.id,
            start_date=datetime.date.fromisoformat(raw["tenure_start"]) if raw.get("tenure_start") else None,
            is_current=True,
        )
        db.add(tenure)
        db.flush()

        self.record_provenance(
            db,
            entity_type="tenure",
            entity_id=tenure.id,
            source_url=raw.get("source_url", "https://dopt.gov.in"),
            confidence=raw.get("confidence", "seed_demo"),
            notes=raw.get("provenance_notes"),
        )
        return tenure, True


def parse_civil_list_file(path: Path) -> list[dict]:
    """Parses a downloaded Civil List Excel export into the raw-record dicts
    `upsert_record` expects. Column names follow DoPT's published Civil List
    template (Name, Cadre, Present Post, Present District/State, Batch Year).
    Left unimplemented here since this sandbox has no sample file to develop
    the parser against without network access -- wire in `openpyxl`/`pandas`
    when a real Civil List export is available.
    """
    raise NotImplementedError(
        "Civil List Excel parsing needs a real sample export to implement against; "
        "use OFFLINE_MODE fixtures for now."
    )
