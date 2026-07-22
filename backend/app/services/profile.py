"""Assembles the API-facing views (post summaries, person profiles, subtrees)
from the ORM models. Kept separate from the routers so the assembly logic
(e.g. "how do we decide who currently holds a post") is unit-testable
without spinning up FastAPI.
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.post import Post
from app.models.person import Person
from app.models.tenure import Tenure, PoliticalAffiliation, CareerEvent
from app.models.elected import ElectedDeclaration
from app.models.enums import Cadre
from app.services.hierarchy import get_chain_of_command, get_direct_reports
from app.services.provenance import get_provenance
from app.schemas.schemas import (
    PostSummary,
    TenureOut,
    PoliticalAffiliationOut,
    CareerEventOut,
    ElectedDeclarationOut,
    ChainOfCommandEntry,
    PersonProfileOut,
    ProvenanceOut,
    SubtreeNode,
)


def _current_tenure(db: Session, post_id: int) -> Tenure | None:
    return (
        db.query(Tenure)
        .filter(Tenure.post_id == post_id, Tenure.is_current == True)  # noqa: E712
        .order_by(Tenure.start_date.desc())
        .first()
    )


def post_summary(db: Session, post: Post) -> PostSummary:
    tenure = _current_tenure(db, post.id)
    person = db.get(Person, tenure.person_id) if tenure else None
    return PostSummary(
        id=post.id,
        title=post.title,
        tree_type=post.tree_type,
        cadre=post.cadre,
        jurisdiction_id=post.jurisdiction_id,
        current_person_id=person.id if person else None,
        current_person_name=person.canonical_name if person else None,
    )


def _tenure_out(db: Session, tenure: Tenure, post: Post) -> TenureOut:
    affiliation = (
        db.query(PoliticalAffiliation).filter(PoliticalAffiliation.tenure_id == tenure.id).first()
    )
    return TenureOut(
        id=tenure.id,
        person_id=tenure.person_id,
        post_id=tenure.post_id,
        post_title=post.title,
        start_date=tenure.start_date,
        end_date=tenure.end_date,
        is_current=tenure.is_current,
        political_affiliation=PoliticalAffiliationOut.model_validate(affiliation) if affiliation else None,
        provenance=[ProvenanceOut.model_validate(p) for p in get_provenance(db, "tenure", tenure.id)],
    )


def person_profile(db: Session, person_id: int) -> PersonProfileOut | None:
    person = db.get(Person, person_id)
    if person is None:
        return None

    current_tenures = db.query(Tenure).filter(Tenure.person_id == person.id, Tenure.is_current == True).all()  # noqa: E712
    current_posts = []
    chain: list[ChainOfCommandEntry] = []
    is_career_civil_servant = False
    for tenure in current_tenures:
        post = db.get(Post, tenure.post_id)
        current_posts.append(_tenure_out(db, tenure, post))
        if post.tree_type == "administrative":
            is_career_civil_servant = True
        for ancestor in get_chain_of_command(db, post.id):
            ancestor_tenure = _current_tenure(db, ancestor.id)
            ancestor_person = db.get(Person, ancestor_tenure.person_id) if ancestor_tenure else None
            chain.append(
                ChainOfCommandEntry(
                    post_id=ancestor.id,
                    title=ancestor.title,
                    edge_label=ancestor.edge_label,
                    current_person_id=ancestor_person.id if ancestor_person else None,
                    current_person_name=ancestor_person.canonical_name if ancestor_person else None,
                )
            )

    career_events = (
        db.query(CareerEvent)
        .filter(CareerEvent.person_id == person.id)
        .order_by(CareerEvent.start_date.desc())
        .all()
    )
    declarations = (
        db.query(ElectedDeclaration)
        .filter(ElectedDeclaration.person_id == person.id)
        .order_by(ElectedDeclaration.election_year.desc())
        .all()
    )

    political_note = None
    if is_career_civil_servant and not declarations:
        political_note = (
            "Not applicable: career civil servants are politically neutral by service rule "
            "(All India Services Conduct Rules) and do not hold or declare party affiliation."
        )

    return PersonProfileOut(
        id=person.id,
        canonical_name=person.canonical_name,
        name_variants=person.name_variants or [],
        photo_url=person.photo_url,
        photo_license=person.photo_license,
        date_of_birth=person.date_of_birth,
        gender=person.gender,
        education_summary=person.education_summary,
        current_posts=current_posts,
        career_history=[CareerEventOut.model_validate(c) for c in career_events],
        elected_declarations=[ElectedDeclarationOut.model_validate(d) for d in declarations],
        political_affiliation_note=political_note,
        chain_of_command=chain,
        provenance=[ProvenanceOut.model_validate(p) for p in get_provenance(db, "person", person.id)],
    )


def subtree(db: Session, post_id: int, max_depth: int = 6) -> SubtreeNode | None:
    post = db.get(Post, post_id)
    if post is None:
        return None

    def build(p, depth: int) -> SubtreeNode:
        summary = post_summary(db, p)
        node = SubtreeNode(
            post_id=p.id,
            title=p.title,
            tree_type=p.tree_type,
            cadre=p.cadre,
            jurisdiction_id=p.jurisdiction_id,
            edge_label=p.edge_label,
            current_person_id=summary.current_person_id,
            current_person_name=summary.current_person_name,
        )
        if depth >= max_depth:
            node.has_more_children = bool(get_direct_reports(db, p.id))
            return node
        node.children = [build(child, depth + 1) for child in get_direct_reports(db, p.id)]
        return node

    return build(post, 0)
