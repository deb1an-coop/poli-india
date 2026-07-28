"""Loads real state/UT and district geography for all of India from a bundled
static GeoJSON asset (app/fixtures/india_districts.geojson), so the
jurisdiction tree covers the whole country rather than the two-state demo
slice in app/services/seed_structure.py.

Unlike the connectors in app/connectors/*.py, this is not a live-vs-fixture
ingestion source -- the underlying geography doesn't change between runs, so
there is nothing to toggle via OFFLINE_MODE. It still records a
ProvenanceRecord per district so the map UI can cite where the boundary data
came from, same as every other fact in this tool.

The source dataset (github.com/udit-001/india-maps-data) is a community-
curated GeoJSON derived from India's 2011 Census district delineations, not
an official government publication -- it carries no formal license and some
districts created after 2011 may be missing or merged into their 2011-era
parent. Recorded here as confidence=unverified, distinct from the
confidence=seed_demo used for this tool's synthetic officeholder names.

Must run AFTER app.services.seed_structure.build_structure(db): both call
ensure_jurisdiction() for the same India/Maharashtra/Karnataka/Pune/Bengaluru
Urban rows, and ensure_jurisdiction() now updates fields on an existing
match, so running this second lets the real census state/district codes and
boundary geometry win over build_structure's placeholder state_code values.
"""

from __future__ import annotations

import datetime
import json
from pathlib import Path

from sqlalchemy.orm import Session

from app.models.provenance import ProvenanceRecord
from app.services.hierarchy import ensure_jurisdiction

FIXTURES_DIR = Path(__file__).resolve().parent.parent / "fixtures"
DISTRICTS_GEOJSON = FIXTURES_DIR / "india_districts.geojson"

SOURCE_NAME = "India Maps Data (community-curated, github.com/udit-001/india-maps-data)"
SOURCE_URL = "https://github.com/udit-001/india-maps-data"
LICENSE_NOTE = (
    "No formal license declared by the source repository; boundary geometry is "
    "derived from India's 2011 Census district delineations (public data). "
    "Verify licensing before any commercial or redistribution use."
)


def load_all_districts(db: Session) -> None:
    india = ensure_jurisdiction(db, "India", "national")

    with open(DISTRICTS_GEOJSON, "r", encoding="utf-8") as f:
        collection = json.load(f)

    states: dict[str, object] = {}
    fetched_at = datetime.datetime.utcnow()

    for feature in collection["features"]:
        props = feature["properties"]
        state_name = props["state"]
        district_name = props["district"]

        state = states.get(state_name)
        if state is None:
            state = ensure_jurisdiction(
                db, state_name, "state", parent=india, state_code=props.get("st_code")
            )
            states[state_name] = state

        district = ensure_jurisdiction(
            db,
            district_name,
            "district",
            parent=state,
            census_code=props.get("dt_code"),
            centroid_lat=props.get("centroid_lat"),
            centroid_lon=props.get("centroid_lon"),
            boundary_geojson=json.dumps(feature["geometry"]),
        )

        db.add(
            ProvenanceRecord(
                entity_type="jurisdiction",
                entity_id=district.id,
                source_name=SOURCE_NAME,
                source_url=SOURCE_URL,
                license=LICENSE_NOTE,
                fetched_at=fetched_at,
                confidence="unverified",
                notes="2011 Census-based district boundary; post-2011 district splits may not be reflected.",
            )
        )

    db.commit()
