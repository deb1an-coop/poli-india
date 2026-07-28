# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

Indian government hierarchy explorer: a FastAPI + SQLAlchemy backend and a React + TypeScript frontend, as two independent sibling projects (no shared workspace tooling — `cd` into each separately). Lets a citizen look up who governs them (by jurisdiction or PIN code) across two structurally separate trees: **administrative** (civil service chain of command) and **political** (elected offices, a forest with multiple roots, not one hierarchy).

## Commands

Backend (from `backend/`, with `.venv` active):
```bash
python -m app.bootstrap                          # required once before first run: creates DB, structure, seed data. Idempotent — safe to re-run.
uvicorn app.main:app --reload --port 8000         # API docs at /docs
```

Frontend (from `frontend/`):
```bash
npm run dev -- --port 5173
npm run lint     # oxlint (not eslint) — config in frontend/.oxlintrc.json
npm run build    # tsc -b && vite build — this IS the typecheck step, no separate typecheck script
```

No test suite exists in this repo (no pytest, no vitest/jest). Don't add tests for a change unless explicitly asked.

## The critical gotcha: OFFLINE_MODE

`OFFLINE_MODE=true` is the default and is forced in sandboxes with no route to real government sites. When true, every connector (`backend/app/connectors/*.py`) reads its fixture in `app/fixtures/*.json` instead of hitting the network. All sample data is `[SAMPLE]`-prefixed and tagged `confidence: seed_demo` — never mistake it for real officeholder data. Going live requires `DATA_GOV_IN_API_KEY`, `OFFLINE_MODE=false`, and implementing the three stubbed parsers in `app/connectors/` (`parse_civil_list_file`, `parse_member_directory_html`, `parse_affidavit_pdf`) — each currently raises `NotImplementedError`. See `@docs/CONNECTORS.md` for the full going-live checklist and per-source detail.

## Data model and guardrails

Full schema reference: `@docs/DATA_SCHEMA.md`. Non-negotiable guardrails (privacy/legal rationale): `@docs/GUARDRAILS.md`. The load-bearing decisions to keep in mind when touching models or connectors:

- **Administrative and political trees are structurally separate.** A `Post.tree_type` is `administrative` or `political`; a post only ever reports to another post of the *same* tree_type. Don't add edges across trees.
- **Posts, not people, form the reporting-chain skeleton** (`app/models/post.py`) — this is what lets tenure history exist independently of who currently holds a seat.
- **Every fact must carry a `ProvenanceRecord`** (source, URL, license, fetched_at, confidence). Any new connector or field must wire this in, not add data silently.
- **No private personal info, ever.** Only what appears in a public government directory, ministry site, Civil List, or ECI affidavit. Don't add fields for home address, personal phone, or family details.
- **ECI affidavit data is always self-declared**, hardcoded `confidence: self_declared` in `eci_affidavits.py` — never left per-record configurable.
- **Civil servants have no political affiliation** — this is an explicit `political_affiliation_note` computed in `app/services/profile.py`, not a blank/omitted field.

## Code style

- Python: 4-space indent, modern SQLAlchemy 2.0 typed-declarative style (`Mapped[...] = mapped_column(...)`), double-quoted strings, `ABC`/`@abstractmethod` for the connector base class.
- TypeScript/React: 2-space indent, functional components only (no classes), hooks-based state, no external state-management library, `type`-only imports (`verbatimModuleSyntax` is on), PascalCase component files with a single default export.
- Comments/strings repo-wide use `--` as a double-hyphen dash substitute rather than a real em dash — match this in new code.
