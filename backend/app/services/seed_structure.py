"""Builds the static jurisdiction tree and the Post skeleton (administrative
+ political) for the demo dataset. Institutional structure -- office titles,
jurisdiction names/nesting, cadres, and reporting edges -- reflects India's
real constitutional/administrative setup and is stable regardless of who
currently holds a given post. Two states (Maharashtra, Karnataka) and one
district's full depth (Pune, down to ward/panchayat/constituency level) are
seeded to keep the demo dataset a manageable size while still exercising
every JurisdictionLevel and both Post tree types end-to-end; a real
deployment runs this once and then extends it to all 28 states/8 UTs and
their districts using the same `ensure_*` helpers.

IMPORTANT: this module only creates the *structural skeleton*
(jurisdictions + posts). It deliberately does NOT assign any person to a
post -- that is the connectors' job (see app/connectors/*.py and
app/fixtures/*.json), so every named individual in this tool is traceable to
a provenance record rather than hardcoded here.
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.connectors.nationwide_synthetic import UT_HEAD_TITLES
from app.models.jurisdiction import Jurisdiction
from app.models.post import Post
from app.services.hierarchy import ensure_jurisdiction, ensure_post


def build_structure(db: Session) -> None:
    india = ensure_jurisdiction(db, "India", "national")

    maharashtra = ensure_jurisdiction(db, "Maharashtra", "state", parent=india, state_code="MH")
    karnataka = ensure_jurisdiction(db, "Karnataka", "state", parent=india, state_code="KA")

    pune = ensure_jurisdiction(db, "Pune", "district", parent=maharashtra)
    bengaluru_urban = ensure_jurisdiction(db, "Bengaluru Urban", "district", parent=karnataka)

    haveli = ensure_jurisdiction(db, "Haveli Taluka", "block", parent=pune)
    pmc = ensure_jurisdiction(db, "Pune Municipal Corporation", "municipality", parent=pune)
    ward5 = ensure_jurisdiction(db, "Ward 5, Pune Municipal Corporation", "ward", parent=pmc)
    gram_panchayat = ensure_jurisdiction(db, "Mann Gram Panchayat", "panchayat", parent=haveli)

    pune_ls = ensure_jurisdiction(db, "Pune Lok Sabha Constituency", "constituency_ls", parent=maharashtra)
    kothrud_ac = ensure_jurisdiction(db, "Kothrud Assembly Constituency", "constituency_assembly", parent=pune)

    # ---------------------------------------------------------------- #
    # Administrative (bureaucratic) tree -- civil service chain of command
    # ---------------------------------------------------------------- #
    cabinet_secretary = ensure_post(
        db, "Cabinet Secretary, Government of India", "administrative", india, cadre="IAS"
    )

    cs_maharashtra = ensure_post(
        db, "Chief Secretary, Maharashtra", "administrative", maharashtra, cadre="IAS",
        reports_to=cabinet_secretary,
    )
    cs_karnataka = ensure_post(
        db, "Chief Secretary, Karnataka", "administrative", karnataka, cadre="IAS",
        reports_to=cabinet_secretary,
    )

    dm_pune = ensure_post(
        db, "District Magistrate & Collector, Pune", "administrative", pune, cadre="IAS",
        reports_to=cs_maharashtra,
    )
    dm_bengaluru_urban = ensure_post(
        db, "Deputy Commissioner, Bengaluru Urban", "administrative", bengaluru_urban, cadre="IAS",
        reports_to=cs_karnataka,
    )

    ensure_post(
        db, "Sub-Divisional Magistrate, Haveli", "administrative", haveli, cadre="IAS",
        reports_to=dm_pune,
    )
    ensure_post(
        db, "Block Development Officer, Mann Gram Panchayat", "administrative", gram_panchayat,
        cadre="state_civil_service", reports_to=dm_pune,
    )
    municipal_commissioner = ensure_post(
        db, "Municipal Commissioner, Pune Municipal Corporation", "administrative", pmc, cadre="IAS",
        reports_to=dm_pune, edge_label="coordinates_with",
    )
    ensure_post(
        db, "Ward Officer, Ward 5 PMC", "administrative", ward5, cadre="state_civil_service",
        reports_to=municipal_commissioner,
    )

    # Police chain -- IPS cadre, same administrative tree, distinct branch.
    dgp_maharashtra = ensure_post(
        db, "Director General of Police, Maharashtra", "administrative", maharashtra, cadre="IPS",
        reports_to=cs_maharashtra, edge_label="coordinates_with",
    )
    ensure_post(
        db, "Superintendent of Police, Pune (Rural)", "administrative", pune, cadre="IPS",
        reports_to=dgp_maharashtra,
    )

    # ---------------------------------------------------------------- #
    # Political (elected) tree -- kept structurally separate from the
    # administrative tree. Not every edge here is a command relationship;
    # see edge_label on each (cabinet_head = ministerial subordination,
    # represents_within = jurisdictional grouping only, no authority implied).
    # ---------------------------------------------------------------- #
    pm = ensure_post(db, "Prime Minister of India", "political", india)
    ensure_post(
        db, "Union Minister of Home Affairs", "political", india, reports_to=pm, edge_label="cabinet_head",
    )
    ensure_post(
        db, "Member of Parliament (Lok Sabha), Pune", "political", pune_ls, reports_to=None,
    )

    cm_maharashtra = ensure_post(db, "Chief Minister, Maharashtra", "political", maharashtra)
    ensure_post(
        db, "Maharashtra Minister of Revenue", "political", maharashtra,
        reports_to=cm_maharashtra, edge_label="cabinet_head",
    )
    ensure_post(
        db, "Member of Legislative Assembly, Kothrud", "political", kothrud_ac, reports_to=None,
    )

    cm_karnataka = ensure_post(db, "Chief Minister, Karnataka", "political", karnataka)

    mayor_pmc = ensure_post(db, "Mayor, Pune Municipal Corporation", "political", pmc)
    ensure_post(
        db, "Corporator, Ward 5 PMC", "political", ward5,
        reports_to=mayor_pmc, edge_label="represents_within",
    )
    ensure_post(db, "Sarpanch, Mann Gram Panchayat", "political", gram_panchayat, reports_to=None)

    db.commit()


def build_nationwide_structure(db: Session) -> None:
    """Extends the administrative + political Post skeleton to every
    state/UT and district, beyond the Maharashtra/Karnataka/Pune/Bengaluru
    Urban demo above. Must run after app.services.seed_geo.load_all_districts
    (which creates the state/district Jurisdiction rows this reads) and after
    build_structure (whose Cabinet Secretary/Chief Secretary/DGP posts this
    reuses via ensure_post's title-based dedupe rather than duplicating them).

    Skips creating a generic "District Collector"/"Superintendent of Police"
    post for any district that already has a hand-authored post of that
    cadre -- so Pune keeps "District Magistrate & Collector, Pune" and
    Bengaluru Urban keeps "Deputy Commissioner, Bengaluru Urban" instead of
    getting a second, differently-titled admin head.
    """
    india = ensure_jurisdiction(db, "India", "national")
    cabinet_secretary = ensure_post(db, "Cabinet Secretary, Government of India", "administrative", india, cadre="IAS")

    states = db.query(Jurisdiction).filter(Jurisdiction.level == "state").order_by(Jurisdiction.name).all()

    for state in states:
        head_title = UT_HEAD_TITLES.get(state.name)

        chief_secretary = ensure_post(
            db, f"Chief Secretary, {state.name}", "administrative", state, cadre="IAS",
            reports_to=cabinet_secretary,
        )
        ensure_post(
            db, f"Director General of Police, {state.name}", "administrative", state, cadre="IPS",
            reports_to=chief_secretary, edge_label="coordinates_with",
        )
        if head_title:
            ensure_post(
                db, f"{head_title}, {state.name}", "administrative", state, cadre="not_applicable",
                reports_to=cabinet_secretary, edge_label="coordinates_with",
            )
        else:
            ensure_post(db, f"Chief Minister, {state.name}", "political", state)

        districts = (
            db.query(Jurisdiction)
            .filter(Jurisdiction.level == "district", Jurisdiction.parent_id == state.id)
            .order_by(Jurisdiction.name)
            .all()
        )
        for district in districts:
            has_ias_post = (
                db.query(Post)
                .filter(Post.jurisdiction_id == district.id, Post.tree_type == "administrative", Post.cadre == "IAS")
                .first()
            )
            if not has_ias_post:
                ensure_post(
                    db, f"District Collector, {district.name}", "administrative", district, cadre="IAS",
                    reports_to=chief_secretary,
                )
            has_ips_post = (
                db.query(Post)
                .filter(Post.jurisdiction_id == district.id, Post.tree_type == "administrative", Post.cadre == "IPS")
                .first()
            )
            if not has_ips_post:
                dgp = (
                    db.query(Post)
                    .filter(Post.title == f"Director General of Police, {state.name}", Post.tree_type == "administrative")
                    .first()
                )
                ensure_post(
                    db, f"Superintendent of Police, {district.name}", "administrative", district, cadre="IPS",
                    reports_to=dgp,
                )

    db.commit()
