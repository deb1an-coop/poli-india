# Deploying to Railway (backend) + Vercel (frontend)

This repo is configured for this split, but actually creating the projects
requires *your* Railway and Vercel accounts -- there's no CLI or token
available in the sandbox this was built in, so the steps below are meant
for you to run yourself (dashboard or CLI, your choice).

## What's already in the repo

| File | Purpose |
|---|---|
| `backend/Dockerfile` | Builds the FastAPI app; Railway builds this directly (`railway.toml` points at it) |
| `backend/entrypoint.sh` | Runs `python -m app.bootstrap` (idempotent: creates tables + seeds structure/sample data) then starts uvicorn on Railway's `$PORT` |
| `backend/railway.toml` | Tells Railway to use the Dockerfile and health-check `/api/about` |
| `frontend/vercel.json` | Pins the Vite build (`npm run build` -> `dist`) |

## 1. Backend on Railway

**Dashboard path:**
1. https://railway.app -> New Project -> Deploy from GitHub repo -> pick
   `deb1an-coop/poli-india`.
2. In the new service's Settings, set **Root Directory** to `backend`
   (this is a monorepo -- Railway needs to know where the Dockerfile is).
3. Railway auto-detects `railway.toml` and builds via Docker. First deploy
   will run `entrypoint.sh`, which seeds the bundled sample dataset.
4. Settings -> Networking -> **Generate Domain** to get a public URL
   (e.g. `poli-india-backend-production.up.railway.app`).
5. Variables tab -- set what you need (all optional, sane defaults exist):
   - `CORS_ORIGINS` -- comma-separated list of allowed frontend origins.
     **Set this to your Vercel URL once you have it** (step 2 below), e.g.
     `https://poli-india.vercel.app`. Defaults to localhost only, which
     will block the deployed frontend until you set this.
   - `OFFLINE_MODE` -- leave `true` (default) to keep running on the
     bundled `[SAMPLE]` fixture data (see the main README for why). Set to
     `false` only once you've implemented the real connector parsers (see
     `docs/CONNECTORS.md`) and have a `DATA_GOV_IN_API_KEY`.
   - `DATABASE_URL` -- omit to use SQLite (fine for this demo dataset, but
     Railway's filesystem is ephemeral without a volume, so data resets on
     every redeploy -- harmless here since `entrypoint.sh` reseeds it
     anyway). For persistence, add a Railway Postgres plugin and Railway
     will inject `DATABASE_URL` for you automatically (psycopg2 is already
     in `requirements.txt`).

**CLI path** (if you'd rather script it, once `railway login` is done on
your machine):
```bash
cd backend
railway init
railway up
railway domain   # generates/prints the public URL
railway variables --set "CORS_ORIGINS=https://<your-vercel-domain>"
```

Verify it's live: `curl https://<your-railway-domain>/api/about` should
return the disclaimer JSON.

## 2. Frontend on Vercel

**Dashboard path:**
1. https://vercel.com -> Add New -> Project -> import
   `deb1an-coop/poli-india`.
2. **Root Directory**: set to `frontend` (monorepo, same reason as above).
   Framework preset should auto-detect as Vite (confirmed by
   `frontend/vercel.json`).
3. Environment Variables -- add:
   - `VITE_API_BASE` = your Railway backend's public URL from step 1
     (e.g. `https://poli-india-backend-production.up.railway.app`), **no
     trailing slash**.
4. Deploy. Vercel gives you a `*.vercel.app` URL.
5. Go back to Railway and set `CORS_ORIGINS` to that Vercel URL (step 1.5
   above) -- until you do, the browser will block API calls with a CORS
   error even though the backend is reachable.

**CLI path** (once `vercel login` is done on your machine):
```bash
cd frontend
vercel link
vercel env add VITE_API_BASE production   # paste the Railway URL when prompted
vercel --prod
```

## 3. Sanity check after both are live

Open the Vercel URL in a browser:
- The hierarchy graph should render (Cabinet Secretary at top).
- Open the browser devtools console -- there should be no CORS or network
  errors. If you see `Failed to fetch` or a CORS error, double check
  `VITE_API_BASE` (Vercel) and `CORS_ORIGINS` (Railway) match exactly,
  including `https://` and no trailing slash, then redeploy the frontend
  (env var changes require a redeploy on Vercel, not just a save).

## Notes / limitations of this deployment shape

- This ships the bundled `[SAMPLE]`-placeholder dataset described in the
  main README -- deploying doesn't change that; it just puts the same demo
  data on the public internet instead of localhost. Don't present the
  deployed URL as containing real officeholder data.
- SQLite + no attached volume means every Railway redeploy resets the
  database to the seed data. That's fine for this demo (nothing but the
  seed/fixture data lives in it) but would lose any real correction-request
  submissions -- attach a Railway volume or switch to their Postgres plugin
  before relying on `POST /api/corrections` data surviving a redeploy.
- No custom domain, CDN caching strategy, or autoscaling is configured;
  both platforms' free/hobby tiers are enough for a low-traffic demo.
