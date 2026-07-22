# Poli-India: Indian Government Hierarchy Explorer

A web tool that aggregates publicly available data about Indian government
personnel -- career civil servants (IAS/IPS/IFS and state services) and
elected representatives -- into a single, interactive, zoomable hierarchy so
a user can drill from the national level down to their own area and see the
chain of command plus basic profile information for each official.

**This tool is informational only and is not authoritative.** It aggregates
public data that may be outdated or incomplete. Always verify any fact
against the cited primary source before relying on it. See
[`docs/GUARDRAILS.md`](docs/GUARDRAILS.md) for the full policy.

## Important: sandbox limitation on this build

This repository was built in a network-restricted development sandbox with
**no outbound access to data.gov.in, sansad.in, eci.gov.in, or any state
government site** (verified: the egress proxy returns HTTP 403 for these
hosts). As a result:

- Every connector is fully implemented for the **live HTTP path**, but this
  build runs them in `OFFLINE_MODE`, which reads bundled fixture files
  (`backend/app/fixtures/*.json`) instead of hitting the real APIs/sites.
- The bundled dataset uses **`[SAMPLE]`-prefixed placeholder names** for
  every individual (officer, minister, MP, MLA, etc.) instead of real
  officeholders. The *institutional structure* -- office titles, jurisdiction
  names and nesting, cadres, and reporting relationships -- is accurate and
  based on India's real constitutional/administrative setup; only the
  *people currently holding each post* are fictional placeholders.
- This was a deliberate choice, not an oversight: populating real named
  officeholders without the ability to live-verify them against an official
  source (and this sandbox's knowledge cutoff not lining up with "today")
  would risk exactly the kind of unsourced/stale claim this tool's own
  guardrails prohibit. Every placeholder record is tagged
  `confidence: seed_demo` end-to-end so the UI never presents it as fact.
- To go live: get a data.gov.in API key, set `DATA_GOV_IN_API_KEY` and
  `OFFLINE_MODE=false`, and implement the HTML/PDF parsers stubbed in
  `app/connectors/*.py` (`parse_civil_list_file`, `parse_member_directory_html`,
  `parse_affidavit_pdf`) against real sample pages/exports from a network
  that can reach those sites. See [`docs/CONNECTORS.md`](docs/CONNECTORS.md).

## Architecture

```
backend/   FastAPI + SQLAlchemy + SQLite (swap for Postgres/PostGIS in prod)
  app/models/        SQLAlchemy ORM models (see docs/DATA_SCHEMA.md)
  app/connectors/     One module per data source, all sharing app/connectors/base.py
  app/services/       Entity resolution, hierarchy builder, geo lookup, profile assembly
  app/schemas/         Pydantic response models (the public API contract)
  app/api/              FastAPI routers
  app/fixtures/         Offline sample data (see sandbox note above)
  app/bootstrap.py      One-shot: create tables + build structure + run all connectors

frontend/  React + TypeScript + Vite + @xyflow/react (React Flow)
  src/components/GraphView.tsx     zoomable/pannable hierarchy graph
  src/components/ProfilePanel.tsx  per-official profile with field-level provenance
  src/components/SearchBar.tsx     search by name / area / PIN code / designation
  src/lib/layout.ts                 tidy-tree layout for the graph (forest-aware)

docs/
  DATA_SCHEMA.md    the data model, documented
  CONNECTORS.md     each ingestion connector, its real source, and how to go live
  GUARDRAILS.md     privacy/legal guardrails, DPDP Act 2023 notes, correction policy
  DEPLOYMENT.md     deploying backend to Railway + frontend to Vercel
```

## Quickstart

### Backend

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m app.bootstrap        # creates SQLite DB, structure, and sample data
uvicorn app.main:app --reload --port 8000
```

API docs: http://localhost:8000/docs (FastAPI auto-generated OpenAPI UI).

### Frontend

```bash
cd frontend
npm install
npm run dev -- --port 5173
```

Open http://localhost:5173. The frontend expects the API at
`http://localhost:8000` by default (see `frontend/.env`, `VITE_API_BASE`).

## Key design decisions

- **Administrative and political trees are structurally separate**
  (`Post.tree_type`). A District Collector's chain of command never merges
  with an MLA's -- India's constitutionally neutral civil service and its
  elected offices are different structures, and conflating them into one
  graph would misrepresent that. The UI renders them as two switchable,
  visually distinct trees (blue = administrative, orange = political).
- **The political tree is a forest, not one tree.** The Prime Minister,
  every state's Chief Minister, mayors, and panchayat heads are all
  independent roots -- there is no single elected "boss of India" the way
  the Cabinet Secretary sits atop the civil service. The graph lays out all
  top-level political posts side by side rather than inventing a fake
  unifying root.
- **Every displayed fact carries a `ProvenanceRecord`**: source name, URL,
  license, fetch timestamp, and a confidence flag
  (`official_primary` / `official_secondary` / `self_declared` / `seed_demo`
  / `unverified`). The frontend renders this next to the fact, not just in a
  footer.
- **ECI affidavit data is always labeled self-declared.** Assets, education,
  and criminal cases from election affidavits are the candidate's own
  declaration, never presented as independently verified fact.
- **Career civil servants have no political affiliation field** -- the API
  returns an explicit `political_affiliation_note` explaining *why* it's
  null (service-neutrality rule), rather than just omitting the field, so it
  doesn't read as missing data.
- **No non-public personal information** is modeled or stored anywhere:
  no home addresses, personal phone numbers, or family details. See
  `docs/GUARDRAILS.md`.

## Known limitations of this build

- Sample dataset covers 2 states (Maharashtra, Karnataka) with full
  national-to-ward depth under one district (Pune) -- enough to exercise
  every jurisdiction level and both tree types, not a full national rollout.
- Entity resolution (`app/services/entity_resolution.py`) uses name
  normalization + fuzzy matching only; production use should add a stronger
  secondary signal (date of birth, cadre + allotment year, or a persistent
  external ID) per person, since name-only matching can't safely split two
  different people who share a normalized name.
- SQLite is used for simplicity; the schema has no geometry columns yet --
  swap in PostGIS and store real jurisdiction boundary polygons for
  production-grade geo lookup (this build's PIN-code lookup is a flat
  pincode-to-district table, not a spatial query).
- No authentication/authorization layer -- the correction-request endpoint is
  open (rate limiting/anti-spam would be needed for a public deployment).
- No scheduler is wired up; `python -m app.bootstrap` is meant to be run on
  a cron (e.g. daily) for the "scheduled refresh" requirement -- every step
  is idempotent so re-running is safe.
