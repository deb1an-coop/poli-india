# Ingestion Connectors

All connectors subclass `BaseConnector` (`backend/app/connectors/base.py`),
which provides:

- **Rate limiting** -- `RateLimiter` blocks the calling thread until at
  least `rate_limit_seconds` has passed since the connector's last request
  (default 1 req/sec; override per connector).
- **Disk caching** -- `cached_get()` caches successful GET responses for 6
  hours (via `diskcache`), so repeated runs within that window don't re-hit
  the source.
- **Offline fixtures** -- every connector has a `fixture_file` in
  `app/fixtures/`. When `OFFLINE_MODE=true` (the default, and forced in this
  sandbox since it has no route to any of these sites), `fetch_raw_records()`
  reads the fixture instead of the network.
- **Provenance** -- `record_provenance()` writes a `ProvenanceRecord` for
  every entity the connector touches.
- **Audit log** -- `.run(db)` wraps a connector's work in an `IngestionRun`
  row (status, counts, error).

Run all connectors: `python -m app.bootstrap` (from `backend/`, with the
venv active). Every step is idempotent, so this is safe to run on a
schedule (cron/Airflow/etc.) for the "scheduled refresh" requirement.

## Connector-by-connector

### `data_gov_in_pincode_directory` (`datagovin.py`)
- **Real source**: Open Government Data Platform India, India Post PIN code
  directory. Generic `DataGovInResourceConnector` base hits
  `https://api.data.gov.in/resource/{resource_id}` -- the same wire format
  every OGD dataset uses.
- **Needs**: a free API key from a data.gov.in account
  (`DATA_GOV_IN_API_KEY`), and the real published `resource_id` for the
  current pincode-directory release (the one in code is a placeholder).
- **License**: Government Open Data License - India (GODL).
- **Status here**: fixture only (`fixtures/datagovin_pincode_directory.json`,
  5 real PIN codes for Pune/Bengaluru Urban -- PIN-to-district mapping is
  stable public geography, so these are real, not placeholders).

### `dopt_civil_list` (`civil_list.py`)
- **Real source**: DoPT (Department of Personnel & Training) Civil List for
  IAS/IPS/IFS officers, published as periodic PDF/Excel bulk downloads
  (https://dopt.gov.in), plus individual ministry/department directory
  pages. No bulk JSON API exists.
- **Needs**: download the current Civil List export into
  `backend/data/raw/civil_list/`, then implement `parse_civil_list_file()`
  (stubbed -- needs a real sample file to develop the column-mapping
  against, which this sandbox couldn't fetch).
- **License**: GODL where adopted; otherwise reproduced under fair-dealing
  for public-interest civic reference.
- **Status here**: fixture only (`fixtures/civil_list_officers.json`, all
  `[SAMPLE]` placeholder officers).

### `sansad_member_directory` (`sansad.py`)
- **Real source**: Parliament of India member directories,
  https://sansad.in/ls (Lok Sabha) and https://sansad.in/rs (Rajya Sabha).
  Browsable HTML, no API.
- **Needs**: an HTML parser (`parse_member_directory_html()`, stubbed)
  written against the live markup, respecting robots.txt and the site's
  rate limits.
- **Status here**: fixture only (`fixtures/sansad_members.json`).

### `state_assembly_directory` (`state_assembly.py`)
- **Real source**: each state's own Vidhan Sabha site (e.g.
  mahavidhansabha.gov.in, kla.kar.nic.in). 28 states + UTs means 28+ site-
  specific parsers in a real deployment; this connector documents the shared
  upsert shape (`ElectedOfficeConnector`) all of them feed into.
- **Status here**: fixture only (`fixtures/state_assembly_members.json`).

### `local_body_directory` (`local_body.py`)
- **Real source**: individual municipal corporation / panchayat sites (e.g.
  pmc.gov.in). Coverage and data quality vary enormously across India's
  local bodies; onboard incrementally.
- **Status here**: fixture only (`fixtures/local_body_members.json`).

### `eci_affidavits` (`eci_affidavits.py`)
- **Real source**: ECI candidate affidavits (Form 26),
  https://affidavit.eci.gov.in, published per-candidate as PDF scans. No
  bulk structured API.
- **Needs**: fetch the affidavit index for an election/constituency,
  download each PDF, and run OCR/layout-aware extraction
  (`parse_affidavit_pdf()`, stubbed) against ECI's real template.
- **Guardrail**: every field this connector produces is inherently
  self-declared by the candidate -- `confidence` is hardcoded to
  `self_declared` in `upsert_record()`, not configurable per-record, since
  that is simply what an election affidavit is.
- **Status here**: fixture only (`fixtures/eci_affidavits.json`).

## Shared upsert logic

`sansad.py`, `state_assembly.py`, and `local_body.py` all subclass
`ElectedOfficeConnector` (`elected_office.py`), which implements
`upsert_record()` once: find the matching `Post` by (title, jurisdiction,
tree_type=political), resolve the person via
`app/services/entity_resolution.find_or_create_person`, upsert the current
`Tenure`, and attach `PoliticalAffiliation` if a party is given. Only
`name`/`source_name`/`license`/`fixture_file` differ per source.

## Entity resolution

`app/services/entity_resolution.py`: strips honorifics/suffixes
(Shri/Smt/Dr./IAS/IPS/etc.), then matches new names against existing
`Person` rows by exact match, then by known variant, then by fuzzy
token-sort ratio (rapidfuzz, threshold 92). This is a pragmatic baseline,
not a guarantee -- see the module docstring and `README.md`'s "Known
limitations" for what a production system should add (DOB, cadre +
allotment year, or an external persistent ID as a second signal).

## Going live: checklist

1. Get a data.gov.in API key; set `DATA_GOV_IN_API_KEY`.
2. Set `OFFLINE_MODE=false`.
3. Implement the three stubbed parsers against real sample documents/pages
   (Civil List Excel, sansad.in HTML, ECI affidavit PDFs) from a network
   that can reach them -- each stub raises `NotImplementedError` with a note
   on what's needed.
4. Extend `app/services/seed_structure.py` (or replace it with a connector
   that ingests the full LGD jurisdiction hierarchy from data.gov.in) to
   cover all 28 states/8 UTs, not just the 2-state demo slice.
5. Point `DATABASE_URL` at Postgres+PostGIS for production scale and real
   geo queries.
6. Put `python -m app.bootstrap` on a schedule (cron/Airflow) for
   scheduled refresh with change tracking (already recorded via
   `IngestionRun`).
