"""One-shot pipeline runner: creates tables, builds the jurisdiction/post
skeleton, then runs every ingestion connector. Run with:

    python -m app.bootstrap

Safe to re-run: every step is idempotent (ensure_* / upsert_record all
check-then-write), which is what lets the "scheduled refresh" requirement
just mean "run this on a cron".
"""

from __future__ import annotations

from app.core.db import Base, SessionLocal, engine
from app.connectors.civil_list import CivilListConnector
from app.connectors.datagovin import PincodeDirectoryConnector
from app.connectors.eci_affidavits import EciAffidavitConnector
from app.connectors.local_body import LocalBodyConnector
from app.connectors.sansad import SansadMemberDirectoryConnector
from app.connectors.state_assembly import StateAssemblyConnector
from app.services.seed_structure import build_structure

import app.models  # noqa: F401 -- ensures every model is registered on Base.metadata

CONNECTORS = [
    PincodeDirectoryConnector,
    CivilListConnector,
    SansadMemberDirectoryConnector,
    StateAssemblyConnector,
    LocalBodyConnector,
    EciAffidavitConnector,
]


def run_pipeline() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        build_structure(db)
        for connector_cls in CONNECTORS:
            connector = connector_cls()
            ingestion_run = connector.run(db)
            print(
                f"[{connector.name}] status={ingestion_run.status} "
                f"fetched={ingestion_run.records_fetched} changed={ingestion_run.records_changed}"
            )
    finally:
        db.close()


if __name__ == "__main__":
    run_pipeline()
