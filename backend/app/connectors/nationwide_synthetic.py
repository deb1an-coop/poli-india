"""Synthetic nationwide officeholder generator: fills in District Collector +
Superintendent of Police for every district, and Chief Secretary + DGP (plus
an elected Chief Minister, or an Administrator/Lieutenant Governor for
assembly-less UTs) for every state/UT, extending the two-state hand-authored
demo in app/services/seed_structure.py to the whole country.

Names are deterministically generated (seeded per state/district name, so
reruns are idempotent) from a placeholder name-part pool and always
[SAMPLE]-prefixed with confidence=seed_demo -- there is no real bulk data
source for this at nationwide scale. The real sources (DoPT Civil List, 28+
state assembly sites) are exactly what CivilListConnector/ElectedOfficeConnector
already model; this module reuses their upsert_record unchanged and only
supplies fetch_raw_records(), generating records from the same
app/fixtures/india_districts.geojson asset app/services/seed_geo.py loads,
instead of a static fixture file.
"""

from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Iterable

from app.connectors.civil_list import CivilListConnector
from app.connectors.elected_office import ElectedOfficeConnector

DISTRICTS_GEOJSON = Path(__file__).resolve().parent.parent / "fixtures" / "india_districts.geojson"

# UTs with no elected legislature -- centrally administered, real head-of-
# government title varies. The other 31 states/UTs (28 states + Delhi,
# Puducherry, Jammu and Kashmir) get an elected Chief Minister instead.
UT_HEAD_TITLES = {
    "Andaman and Nicobar Islands": "Lieutenant Governor",
    "Ladakh": "Lieutenant Governor",
    "Chandigarh": "Administrator",
    "Lakshadweep": "Administrator",
    "Dadra and Nagar Haveli and Daman and Diu": "Administrator",
}

_FIRST_NAMES = [
    "Aarav", "Vivek", "Sanjay", "Rohan", "Kavita", "Meera", "Anjali", "Suresh",
    "Rajesh", "Priya", "Deepa", "Manoj", "Kiran", "Anita", "Arjun", "Nisha",
    "Ravi", "Pooja", "Amit", "Sneha", "Vinod", "Geeta", "Sunil", "Rekha",
    "Naveen", "Shalini", "Ashok", "Divya", "Prakash", "Lata",
]
_LAST_NAMES = [
    "Sharma", "Verma", "Iyer", "Nair", "Reddy", "Rao", "Patel", "Shah",
    "Gupta", "Mehta", "Joshi", "Desai", "Kulkarni", "Menon", "Pillai",
    "Chatterjee", "Banerjee", "Singh", "Yadav", "Mishra", "Pandey", "Bose",
    "Saxena", "Kapoor", "Chauhan", "Naidu", "Gowda", "Hegde", "Deshmukh",
]
_PARTIES = [
    ("[Sample Party A]", "SPA"),
    ("[Sample Party B]", "SPB"),
    ("[Sample Party C]", "SPC"),
    ("[Sample Party D]", "SPD"),
]

SYNTHETIC_NOTE = (
    "SAMPLE DATA: procedurally-generated nationwide placeholder, not a real "
    "officeholder. Deterministic per jurisdiction so re-running the bootstrap "
    "pipeline does not change names; replace via a real data source to "
    "populate actual current officeholders."
)


def _synthetic_name(seed_key: str) -> str:
    rng = random.Random(seed_key)
    return f"[SAMPLE] {rng.choice(_FIRST_NAMES)} {rng.choice(_LAST_NAMES)}"


def _synthetic_party(seed_key: str) -> tuple[str, str]:
    rng = random.Random(seed_key)
    return rng.choice(_PARTIES)


def _states_and_districts() -> tuple[list[str], dict[str, list[str]]]:
    with open(DISTRICTS_GEOJSON, "r", encoding="utf-8") as f:
        features = json.load(f)["features"]
    by_state: dict[str, list[str]] = {}
    for feature in features:
        props = feature["properties"]
        by_state.setdefault(props["state"], []).append(props["district"])
    return sorted(by_state.keys()), by_state


class NationwideAdministrativeConnector(CivilListConnector):
    """Chief Secretary + DGP (or Administrator/Lieutenant Governor for
    assembly-less UTs) per state/UT, and District Collector + Superintendent
    of Police per district. Post skeleton is created by
    app.services.seed_structure.build_nationwide_structure() beforehand,
    which skips any jurisdiction that already has a hand-authored post of the
    same cadre -- so the Pune/Bengaluru Urban demo keeps its richer custom
    titles instead of getting a duplicate generic one.
    """

    name = "nationwide_administrative_skeleton"
    fixture_file = None  # generated from india_districts.geojson, not a static fixture

    def fetch_raw_records(self) -> Iterable[dict]:
        states, by_state = _states_and_districts()
        for state in states:
            head_title = UT_HEAD_TITLES.get(state)
            yield {
                "post_title": f"Chief Secretary, {state}",
                "jurisdiction_name": state,
                "officer_name": _synthetic_name(f"cs|{state}"),
                "confidence": "seed_demo",
                "provenance_notes": SYNTHETIC_NOTE,
            }
            yield {
                "post_title": f"Director General of Police, {state}",
                "jurisdiction_name": state,
                "officer_name": _synthetic_name(f"dgp|{state}"),
                "confidence": "seed_demo",
                "provenance_notes": SYNTHETIC_NOTE,
            }
            if head_title:
                yield {
                    "post_title": f"{head_title}, {state}",
                    "jurisdiction_name": state,
                    "officer_name": _synthetic_name(f"head|{state}"),
                    "confidence": "seed_demo",
                    "provenance_notes": SYNTHETIC_NOTE,
                }
            for district in by_state[state]:
                yield {
                    "post_title": f"District Collector, {district}",
                    "jurisdiction_name": district,
                    "officer_name": _synthetic_name(f"collector|{state}|{district}"),
                    "confidence": "seed_demo",
                    "provenance_notes": SYNTHETIC_NOTE,
                }
                yield {
                    "post_title": f"Superintendent of Police, {district}",
                    "jurisdiction_name": district,
                    "officer_name": _synthetic_name(f"sp|{state}|{district}"),
                    "confidence": "seed_demo",
                    "provenance_notes": SYNTHETIC_NOTE,
                }


class NationwideCMConnector(ElectedOfficeConnector):
    """Chief Minister per state/UT-with-assembly (28 states + Delhi,
    Puducherry, Jammu and Kashmir). Assembly-less UTs are skipped here --
    they get an Administrator/Lieutenant Governor post instead, via
    NationwideAdministrativeConnector.
    """

    name = "nationwide_cm_skeleton"
    source_name = "Synthetic nationwide demo data (no single real source for a nationwide CM directory)"
    default_license = "N/A -- synthetic demo record"
    fixture_file = None

    def fetch_raw_records(self) -> Iterable[dict]:
        states, _ = _states_and_districts()
        for state in states:
            if state in UT_HEAD_TITLES:
                continue
            party_name, party_abbr = _synthetic_party(f"party|{state}")
            yield {
                "post_title": f"Chief Minister, {state}",
                "jurisdiction_name": state,
                "member_name": _synthetic_name(f"cm|{state}"),
                "party_name": party_name,
                "party_abbreviation": party_abbr,
                "confidence": "seed_demo",
                "provenance_notes": SYNTHETIC_NOTE,
            }
