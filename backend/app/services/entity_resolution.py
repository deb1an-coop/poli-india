"""Entity resolution: normalizes officer/politician names across sources and
matches them to an existing Person record (or creates a new one), so the
same individual appearing in e.g. both the Civil List and a ministry
directory collapses to one node instead of two.

Approach: cheap normalization (strip honorifics/suffixes, collapse
whitespace/case) followed by fuzzy string matching (rapidfuzz) against
known canonical names and previously recorded variants. This is a pragmatic
baseline -- it will not correctly split two different people who
legitimately share a normalized name (a known limitation of name-only
matching, see docs/DATA_SCHEMA.md); production use should add a secondary
signal such as date of birth, cadre + allotment year, or an external persistent
ID (e.g. an ECI candidate ID) wherever the source provides one.
"""

from __future__ import annotations

import re

from rapidfuzz import fuzz
from sqlalchemy.orm import Session

from app.models.person import Person

_HONORIFICS = re.compile(
    r"^(shri|smt|dr|prof|mr|mrs|ms|kum|major|col|capt|justice)\.?\s+",
    re.IGNORECASE,
)
_SUFFIXES = re.compile(
    r"\s*[,(]?\s*\b(ias|ips|ifs|retd\.?|rtd\.?)\b\.?\)?\s*$",
    re.IGNORECASE,
)
_WHITESPACE = re.compile(r"\s+")

FUZZY_MATCH_THRESHOLD = 92.0


def normalize_name(raw_name: str) -> str:
    name = raw_name.strip()
    name = _HONORIFICS.sub("", name)
    name = _SUFFIXES.sub("", name)
    name = _WHITESPACE.sub(" ", name).strip()
    return name.title()


def find_or_create_person(db: Session, raw_name: str) -> tuple[Person, bool]:
    """Returns (person, created). Matching order:
    1. Exact match on canonical_name (post-normalization).
    2. Exact match against any recorded name_variant.
    3. Fuzzy match (token-sort ratio >= FUZZY_MATCH_THRESHOLD) against all
       existing canonical names -- catches transliteration/spelling drift
       (e.g. "Mohd." vs "Mohammed", extra/missing middle initials).
    Otherwise creates a new Person.
    """
    normalized = normalize_name(raw_name)

    exact = db.query(Person).filter(Person.canonical_name == normalized).first()
    if exact:
        return exact, False

    for candidate in db.query(Person).all():
        if normalized in (candidate.name_variants or []):
            return candidate, False
        score = fuzz.token_sort_ratio(normalized, candidate.canonical_name)
        if score >= FUZZY_MATCH_THRESHOLD:
            variants = list(candidate.name_variants or [])
            if normalized not in variants:
                variants.append(normalized)
                candidate.name_variants = variants
            return candidate, False

    person = Person(canonical_name=normalized, name_variants=[])
    db.add(person)
    db.flush()
    return person, True
