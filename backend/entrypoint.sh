#!/bin/sh
# Idempotent: creates tables (if missing) and upserts the structure/sample
# data on every boot. This matters because Railway's filesystem is ephemeral
# without an attached volume -- SQLite would otherwise start empty on every
# redeploy. Safe to run repeatedly against a persistent volume or Postgres
# too, since every step in app/bootstrap.py checks-then-writes.
set -e
python -m app.bootstrap
exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}"
