"""Connector for the Open Government Data (OGD) Platform India
(https://data.gov.in), which exposes most datasets through a uniform REST
API at https://api.data.gov.in/resource/{resource_id}.

Usage against the live API requires a free API key from a data.gov.in
account (Sign in -> My Account -> API Key) passed as DATA_GOV_IN_API_KEY.
The platform's published usage policy asks consumers to cache responses and
avoid hammering the API -- this connector honours that via BaseConnector's
rate limiter (default: 1 req/sec/resource) and a 6-hour disk cache.

Concrete datasets (e.g. the India Post PIN code directory used for
geo-mapping) are thin subclasses that just set `resource_id` and a field
mapper, since the wire format is the same for every OGD resource.
"""

from __future__ import annotations

import re
from typing import Iterable

from rapidfuzz import fuzz
from sqlalchemy.orm import Session

from app.connectors.base import BaseConnector
from app.core.config import DATA_GOV_IN_API_KEY, OFFLINE_MODE
from app.models.geo import PincodeMapping
from app.models.jurisdiction import Jurisdiction

API_BASE = "https://api.data.gov.in/resource"

DISTRICT_FUZZY_MATCH_THRESHOLD = 90.0


def _normalize_place_name(name: str) -> str:
    name = name.upper().strip()
    name = name.replace("&", "AND")
    return re.sub(r"\s+", " ", name)


class DataGovInResourceConnector(BaseConnector):
    source_name = "Open Government Data (OGD) Platform India (data.gov.in)"
    default_license = "Government Open Data License - India (GODL)"
    resource_id: str = ""

    def fetch_raw_records(self) -> Iterable[dict]:
        if OFFLINE_MODE or not DATA_GOV_IN_API_KEY:
            yield from self.load_fixture()
            return
        offset = 0
        limit = 1000
        while True:
            payload = self.cached_get(
                f"{API_BASE}/{self.resource_id}",
                params={
                    "api-key": DATA_GOV_IN_API_KEY,
                    "format": "json",
                    "limit": limit,
                    "offset": offset,
                },
            )
            records = payload.get("records", [])
            if not records:
                break
            yield from records
            offset += limit
            if offset >= int(payload.get("total", 0)):
                break


class PincodeDirectoryConnector(DataGovInResourceConnector):
    """India Post PIN code directory. Real resource on data.gov.in:
    "Locality based Pincode" (Department of Posts), resource id
    7eca2fa3-d6f5-444e-b3d6-faa441e35294 -- confirmed against the live API.
    Used to populate PincodeMapping so a citizen's PIN code resolves to their
    district/state jurisdiction node.

    The Department of Posts' district/state names don't always exactly match
    the Census-derived jurisdiction names loaded by app.services.seed_geo
    (case, "&" vs "and", minor spelling drift), so matching is normalized
    and falls back to a fuzzy match scoped to the record's state -- same
    approach as app.services.entity_resolution uses for person names.
    """

    name = "data_gov_in_pincode_directory"
    resource_id = "7eca2fa3-d6f5-444e-b3d6-faa441e35294"
    fixture_file = "datagovin_pincode_directory.json"

    _district_index: list[tuple[str, str, Jurisdiction]] | None = None  # (norm_state, norm_district, jurisdiction)

    def _district_lookup_index(self, db: Session) -> list[tuple[str, str, Jurisdiction]]:
        if self._district_index is None:
            states = {j.id: j for j in db.query(Jurisdiction).filter(Jurisdiction.level == "state").all()}
            districts = db.query(Jurisdiction).filter(Jurisdiction.level == "district").all()
            self._district_index = [
                (
                    _normalize_place_name(states[d.parent_id].name) if d.parent_id in states else "",
                    _normalize_place_name(d.name),
                    d,
                )
                for d in districts
            ]
        return self._district_index

    def _match_district(self, db: Session, state_name: str, district_name: str) -> Jurisdiction | None:
        norm_state = _normalize_place_name(state_name)
        norm_district = _normalize_place_name(district_name)
        index = self._district_lookup_index(db)

        candidates = [(s, d, j) for s, d, j in index if s == norm_state] or index

        for _, d, j in candidates:
            if d == norm_district:
                return j

        best, best_score = None, 0.0
        for _, d, j in candidates:
            score = fuzz.ratio(norm_district, d)
            if score > best_score:
                best, best_score = j, score
        return best if best_score >= DISTRICT_FUZZY_MATCH_THRESHOLD else None

    def upsert_record(self, db: Session, raw: dict) -> tuple[PincodeMapping | None, bool]:
        pincode = str(raw.get("pincode", "")).strip()
        district_name = raw.get("districtname") or raw.get("district")
        state_name = raw.get("_statename") or raw.get("state")
        if not pincode or not district_name or not state_name:
            return None, False

        jurisdiction = self._match_district(db, state_name, district_name)
        if jurisdiction is None:
            # District not yet in our jurisdiction catalogue -- skip rather
            # than fabricate a parentless node; the hierarchy builder is the
            # source of truth for jurisdiction structure.
            return None, False

        existing = db.query(PincodeMapping).filter(PincodeMapping.pincode == pincode).first()
        if existing and existing.jurisdiction_id == jurisdiction.id:
            return existing, False

        if existing:
            existing.jurisdiction_id = jurisdiction.id
            existing.district_name = district_name
            existing.state_name = state_name
            entity, changed = existing, True
        else:
            entity = PincodeMapping(
                pincode=pincode,
                district_name=district_name,
                state_name=state_name,
                jurisdiction_id=jurisdiction.id,
            )
            db.add(entity)
            db.flush()
            changed = True

        self.record_provenance(
            db,
            entity_type="pincode_mapping",
            entity_id=entity.id,
            source_url="https://www.data.gov.in/resource/locality-based-pincode",
            confidence="official_secondary",
        )
        return entity, changed
