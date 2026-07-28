---
name: reseed
description: Reset/reseed the poli-india dev SQLite database by re-running the bootstrap and all connectors. Use when sample data looks stale, the DB schema changed, or the user asks to reset/reseed local data.
disable-model-invocation: true
---

From `backend/`, with the venv active (`source .venv/bin/activate`):

```bash
python -m app.bootstrap
```

This creates tables if missing, seeds jurisdiction/post structure, and runs every connector in `app/connectors/` (each reads its fixture in `app/fixtures/*.json` since `OFFLINE_MODE` defaults to `true`). The whole run is idempotent — safe to re-run any time, including on existing data.

If the user wants a truly clean slate instead of an idempotent re-run, delete `backend/data/*.db` first (gitignored, local only), then run the command above.
