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

from typing import Iterable

from sqlalchemy.orm import Session

from app.connectors.base import BaseConnector
from app.core.config import DATA_GOV_IN_API_KEY, OFFLINE_MODE
from app.models.geo import PincodeMapping
from app.models.jurisdiction import Jurisdiction

API_BASE = "https://api.data.gov.in/resource"


class DataGovInResourceConnector(BaseConnector):
    source_name = "Open Government Data (OGD) Platform India (data.gov.in)"
    default_license = "Government Open Data License - India (GODL)"
    resource_id: str = ""

    def fetch_raw_records(self) -> Iterable[dict]:
        if OFFLINE_MODE or not DATA_GOV_IN_API_KEY:
            yield from self.load_fixture()
            return
        offset = 0
        limit = 500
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
    "All India Pincode Directory" (resource id varies by state/release;
    configure the current one via `resource_id` in production). Used to
    populate PincodeMapping so a citizen's PIN code resolves to their
    district/state jurisdiction node.
    """

    name = "data_gov_in_pincode_directory"
    resource_id = "all-india-pincode-directory"  # placeholder id; set the real published resource id in deployment
    fixture_file = "datagovin_pincode_directory.json"

    def upsert_record(self, db: Session, raw: dict) -> tuple[PincodeMapping, bool]:
        pincode = str(raw["pincode"])
        district_name = raw["district"]
        state_name = raw["state"]

        jurisdiction = (
            db.query(Jurisdiction)
            .filter(Jurisdiction.level == "district", Jurisdiction.name == district_name)
            .first()
        )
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
            source_url="https://data.gov.in/resource/all-india-pincode-directory",
            confidence="official_secondary",
        )
        return entity, changed
