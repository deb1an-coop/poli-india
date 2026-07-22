from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import CORS_ORIGINS
from app.core.db import Base, engine
import app.models  # noqa: F401 -- registers models on Base.metadata before create_all
from app.api import jurisdictions, posts, people, search, geo, corrections, ingestion

app = FastAPI(
    title="Poli-India: Indian Government Hierarchy API",
    description=(
        "Public-interest civic transparency API aggregating publicly available "
        "Indian government personnel data. Informational only, not authoritative -- "
        "see /api/about for the full disclaimer and provenance policy."
    ),
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup():
    Base.metadata.create_all(bind=engine)


@app.get("/api/about")
def about():
    return {
        "name": "Poli-India Government Hierarchy Tool",
        "disclaimer": (
            "This tool aggregates publicly available data about Indian government "
            "officials (bureaucrats and elected representatives) from official public "
            "sources. It is informational only and is NOT an authoritative record. "
            "Data may be outdated or incomplete -- always verify against the cited "
            "primary source before relying on any fact shown here."
        ),
        "guardrails": [
            "Only public, official data is ingested -- no home addresses, personal "
            "phone numbers, family details, or other non-public personal information.",
            "Every displayed fact is traceable to a cited public source and fetch date.",
            "Elected officials' education/assets/criminal-case data is ECI-affidavit "
            "self-declared and is always labeled as such, never presented as verified fact.",
            "Career civil servants are politically neutral by service rule; political "
            "affiliation is not applicable to them and is shown as such, not left blank.",
            "A correction/removal request can be filed via POST /api/corrections.",
        ],
        "sandbox_note": (
            "This deployment was built in a network-restricted development sandbox with "
            "no outbound access to data.gov.in / sansad.in / eci.gov.in. All records are "
            "bundled offline fixtures clearly marked confidence=seed_demo with placeholder "
            "[SAMPLE] names, demonstrating the full pipeline shape rather than live data. "
            "Point OFFLINE_MODE=false at a deployment with real network access and API keys "
            "to ingest live records."
        ),
    }


app.include_router(jurisdictions.router)
app.include_router(posts.router)
app.include_router(people.router)
app.include_router(search.router)
app.include_router(geo.router)
app.include_router(corrections.router)
app.include_router(ingestion.router)
