import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DATA_DIR = BASE_DIR / "data"
CACHE_DIR = BASE_DIR / "data" / "cache"
DATA_DIR.mkdir(parents=True, exist_ok=True)
CACHE_DIR.mkdir(parents=True, exist_ok=True)

load_dotenv(BASE_DIR / ".env")

DATABASE_URL = os.environ.get("DATABASE_URL", f"sqlite:///{DATA_DIR / 'poli_india.db'}")

# data.gov.in API key. Get one at https://data.gov.in/user/register then
# https://data.gov.in/user/myapi -- required for the OGD connector to do live
# fetches. Not set in this environment: connectors fall back to bundled
# offline fixtures (see app/fixtures/) so the pipeline is runnable end-to-end
# without network access.
DATA_GOV_IN_API_KEY = os.environ.get("DATA_GOV_IN_API_KEY", "")

# When true, connectors read from app/fixtures/*.json instead of making HTTP
# calls. Real deployments should set this to "false" and provide network
# access + API keys.
OFFLINE_MODE = os.environ.get("OFFLINE_MODE", "true").lower() == "true"

# Minimum seconds between requests to a single host, per connector's own
# published rate-limit guidance (see each connector module docstring).
DEFAULT_RATE_LIMIT_SECONDS = float(os.environ.get("DEFAULT_RATE_LIMIT_SECONDS", "1.0"))

CORS_ORIGINS = os.environ.get("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")
