---
name: dev-up
description: Start both the backend (FastAPI/uvicorn on :8000) and frontend (Vite on :5173) dev servers for poli-india. Use when the user wants to run, start, or preview the app locally.
---

Start both dev servers for this repo. They are independent processes — run both in the background so they don't block each other.

1. Backend, from `backend/`:
   - If `backend/.venv` doesn't exist yet: `python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt`
   - Otherwise: `source .venv/bin/activate`
   - If `backend/data/*.db` doesn't exist yet, run `python -m app.bootstrap` first (creates DB, structure, and sample data — required before first run, safe to re-run).
   - Start: `uvicorn app.main:app --reload --port 8000` (run in background). API docs land at `http://localhost:8000/docs`.

2. Frontend, from `frontend/`:
   - If `frontend/node_modules` doesn't exist yet: `npm install`
   - If `frontend/.env` doesn't exist yet: `cp .env.example .env`
   - Start: `npm run dev -- --port 5173` (run in background). App at `http://localhost:5173`.

Report both URLs once running. If either port is already in use, say so rather than silently picking a different port — the frontend expects the backend specifically at `:8000` (`VITE_API_BASE` in `frontend/.env`).
