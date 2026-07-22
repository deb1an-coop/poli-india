"""Connector for ECI (Election Commission of India) candidate affidavits
(Form 26 declarations of assets, liabilities, education, and criminal
cases), published per-candidate as PDFs on the ECI affidavit portal
(https://affidavit.eci.gov.in). ECI does not expose a bulk structured API;
a live deployment fetches the affidavit index for a given
election/constituency, downloads each PDF, and runs OCR/text extraction to
pull the declared fields (`parse_affidavit_pdf` stub below) -- a
non-trivial parsing job against ECI's PDF template that needs a real sample
to develop against, unavailable in this network-restricted sandbox.

Every field this connector produces is inherently self-declared by the
candidate (that is what an election affidavit is), so ElectedDeclaration
rows are never treated as independently verified fact -- the API always
surfaces them with confidence="self_declared".
"""

from __future__ import annotations

from typing import Iterable

from sqlalchemy.orm import Session

from app.connectors.base import BaseConnector
from app.models.elected import ElectedDeclaration
from app.services.entity_resolution import find_or_create_person


class EciAffidavitConnector(BaseConnector):
    name = "eci_affidavits"
    source_name = "Election Commission of India -- Candidate Affidavits (Form 26)"
    default_license = "Public record filed under the Conduct of Elections Rules, 1961; reproduced for public-interest civic reference"
    fixture_file = "eci_affidavits.json"

    def fetch_raw_records(self) -> Iterable[dict]:
        yield from self.load_fixture()

    def upsert_record(self, db: Session, raw: dict) -> tuple[ElectedDeclaration, bool]:
        person, _created = find_or_create_person(db, raw["candidate_name"])

        existing = (
            db.query(ElectedDeclaration)
            .filter(
                ElectedDeclaration.person_id == person.id,
                ElectedDeclaration.election_year == raw["election_year"],
                ElectedDeclaration.election_type == raw["election_type"],
            )
            .first()
        )
        if existing:
            return existing, False

        declaration = ElectedDeclaration(
            person_id=person.id,
            election_year=raw["election_year"],
            election_type=raw["election_type"],
            constituency_name=raw.get("constituency_name"),
            education_declared=raw.get("education_declared"),
            total_assets_declared=raw.get("total_assets_declared"),
            total_liabilities_declared=raw.get("total_liabilities_declared"),
            criminal_cases_declared=raw.get("criminal_cases_declared", []),
            affidavit_source_url=raw.get("affidavit_source_url"),
        )
        db.add(declaration)
        db.flush()

        self.record_provenance(
            db,
            entity_type="elected_declaration",
            entity_id=declaration.id,
            source_url=raw.get("affidavit_source_url", "https://affidavit.eci.gov.in"),
            confidence="self_declared",
            notes="All figures/claims in this record are self-declared by the candidate on their election affidavit, not independently verified.",
        )
        return declaration, True


def parse_affidavit_pdf(pdf_bytes: bytes) -> dict:
    raise NotImplementedError(
        "ECI affidavit PDFs need OCR/layout-aware extraction against ECI's real template; "
        "not available from this sandbox. Use OFFLINE_MODE fixtures for now."
    )
