"""Shared connector infrastructure: rate limiting, on-disk response caching,
and ingestion-run bookkeeping. Concrete connectors (app/connectors/*.py)
subclass `BaseConnector` and implement `fetch_raw_records()` +
`upsert_record()`.

Every connector must be able to run in OFFLINE_MODE (see app/core/config.py)
by reading from app/fixtures/*.json, because this development sandbox has no
outbound access to data.gov.in / sansad.in / eci.gov.in (verified: the
egress proxy returns 403 for those hosts here). The HTTP path is fully
implemented and is what a deployment with real network access and API keys
would use.
"""

from __future__ import annotations

import datetime
import json
import time
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, Iterable

import httpx
from diskcache import Cache
from sqlalchemy.orm import Session

from app.core.config import CACHE_DIR, OFFLINE_MODE, DEFAULT_RATE_LIMIT_SECONDS
from app.models.ingestion import IngestionRun
from app.models.provenance import ProvenanceRecord

FIXTURES_DIR = Path(__file__).resolve().parent.parent / "fixtures"


class RateLimiter:
    """Simplest-possible per-host rate limiter: blocks the calling thread
    until at least `min_interval_seconds` has passed since the last request.
    Adequate for a single-process scheduled batch job; a multi-worker
    deployment should replace this with a shared token bucket (e.g. Redis).
    """

    def __init__(self, min_interval_seconds: float):
        self.min_interval_seconds = min_interval_seconds
        self._last_request_at: float = 0.0

    def wait(self) -> None:
        elapsed = time.monotonic() - self._last_request_at
        remaining = self.min_interval_seconds - elapsed
        if remaining > 0:
            time.sleep(remaining)
        self._last_request_at = time.monotonic()


class BaseConnector(ABC):
    name: str  # short machine identifier, e.g. "data_gov_in_lok_sabha_members"
    source_name: str  # human-readable source, e.g. "Open Government Data Platform India"
    default_license: str
    rate_limit_seconds: float = DEFAULT_RATE_LIMIT_SECONDS
    fixture_file: str | None = None  # relative to app/fixtures/, used when OFFLINE_MODE

    def __init__(self):
        self._cache = Cache(str(CACHE_DIR / self.name))
        self._rate_limiter = RateLimiter(self.rate_limit_seconds)
        self._client = httpx.Client(
            timeout=30.0,
            headers={
                "User-Agent": "poli-india-hierarchy-tool/0.1 (public-interest civic transparency project; "
                "respects robots.txt and published API rate limits)"
            },
        )

    def cached_get(self, url: str, params: dict | None = None) -> dict:
        """GET with disk caching + rate limiting. Cache key is url+params so
        repeated runs within the cache TTL don't re-hit the source, per the
        "rate limiting and caching" ingestion requirement.
        """
        cache_key = f"{url}?{json.dumps(params or {}, sort_keys=True)}"
        cached = self._cache.get(cache_key)
        if cached is not None:
            return cached
        self._rate_limiter.wait()
        response = self._client.get(url, params=params)
        response.raise_for_status()
        data = response.json()
        self._cache.set(cache_key, data, expire=6 * 3600)
        return data

    def load_fixture(self) -> list[dict]:
        if not self.fixture_file:
            raise NotImplementedError(f"{self.name} has no offline fixture configured")
        path = FIXTURES_DIR / self.fixture_file
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)

    @abstractmethod
    def fetch_raw_records(self) -> Iterable[dict]:
        """Yield raw records, either from a live API/download (if
        OFFLINE_MODE is false and credentials/network are available) or from
        the bundled fixture."""
        raise NotImplementedError

    @abstractmethod
    def upsert_record(self, db: Session, raw: dict) -> tuple[Any, bool]:
        """Persist one raw record. Returns (entity, changed) where `changed`
        indicates whether this run altered existing data (for change
        tracking in the IngestionRun audit log)."""
        raise NotImplementedError

    def record_provenance(
        self,
        db: Session,
        entity_type: str,
        entity_id: int,
        source_url: str,
        confidence: str,
        field_name: str | None = None,
        notes: str | None = None,
        fetched_at: datetime.datetime | None = None,
    ) -> None:
        db.add(
            ProvenanceRecord(
                entity_type=entity_type,
                entity_id=entity_id,
                field_name=field_name,
                source_name=self.source_name,
                source_url=source_url,
                license=self.default_license,
                fetched_at=fetched_at or datetime.datetime.utcnow(),
                confidence=confidence,
                notes=notes,
            )
        )

    def run(self, db: Session) -> IngestionRun:
        ingestion_run = IngestionRun(
            connector_name=self.name,
            started_at=datetime.datetime.utcnow(),
            status="running",
        )
        db.add(ingestion_run)
        db.flush()

        fetched = 0
        changed = 0
        try:
            for raw in self.fetch_raw_records():
                fetched += 1
                _entity, was_changed = self.upsert_record(db, raw)
                if was_changed:
                    changed += 1
            ingestion_run.status = "success"
        except Exception as exc:  # noqa: BLE001 -- audit log needs to capture any failure mode
            ingestion_run.status = "failed"
            ingestion_run.error_message = str(exc)
            raise
        finally:
            ingestion_run.records_fetched = fetched
            ingestion_run.records_upserted = fetched
            ingestion_run.records_changed = changed
            ingestion_run.finished_at = datetime.datetime.utcnow()
            db.commit()

        return ingestion_run
