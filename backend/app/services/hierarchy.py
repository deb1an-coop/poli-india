"""Hierarchy builder: idempotent helpers to construct the jurisdiction tree
and the two parallel Post trees (administrative, political), plus read-side
helpers the API uses to serve drill-down subtrees and "chain of command"
lookups.

The administrative and political trees are kept structurally separate (see
Post.tree_type): a post in one tree never has `reports_to_post_id` pointing
into the other. Where the two trees interact in reality (e.g. a Collector
executes state government policy set by the political executive), that is
out of scope for a single reporting edge and is instead surfaced as plain
text context on the profile, not as a graph edge -- conflating the two would
misrepresent India's constitutional separation between the politically
neutral civil service and elected office.
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.jurisdiction import Jurisdiction
from app.models.post import Post


def ensure_jurisdiction(
    db: Session,
    name: str,
    level: str,
    parent: Jurisdiction | None = None,
    **kwargs,
) -> Jurisdiction:
    query = db.query(Jurisdiction).filter(Jurisdiction.name == name, Jurisdiction.level == level)
    if parent is not None:
        query = query.filter(Jurisdiction.parent_id == parent.id)
    existing = query.first()
    if existing:
        # Update any newly-supplied fields (e.g. geo enrichment running after the
        # narrative seed already created this row) rather than silently dropping them.
        for key, value in kwargs.items():
            if value is not None:
                setattr(existing, key, value)
        return existing
    jurisdiction = Jurisdiction(name=name, level=level, parent_id=parent.id if parent else None, **kwargs)
    db.add(jurisdiction)
    db.flush()
    return jurisdiction


def ensure_post(
    db: Session,
    title: str,
    tree_type: str,
    jurisdiction: Jurisdiction,
    cadre: str | None = None,
    reports_to: Post | None = None,
    edge_label: str | None = None,
) -> Post:
    existing = (
        db.query(Post)
        .filter(Post.title == title, Post.tree_type == tree_type, Post.jurisdiction_id == jurisdiction.id)
        .first()
    )
    if existing:
        return existing
    post = Post(
        title=title,
        tree_type=tree_type,
        jurisdiction_id=jurisdiction.id,
        cadre=cadre,
        reports_to_post_id=reports_to.id if reports_to else None,
        edge_label=edge_label or ("administrative_superior" if tree_type == "administrative" else None),
    )
    db.add(post)
    db.flush()
    return post


def get_chain_of_command(db: Session, post_id: int) -> list[Post]:
    """Root-first list of posts from the top of the tree down to (and
    including) `post_id`."""
    chain: list[Post] = []
    current = db.get(Post, post_id)
    while current is not None:
        chain.append(current)
        current = db.get(Post, current.reports_to_post_id) if current.reports_to_post_id else None
    return list(reversed(chain))


def get_direct_reports(db: Session, post_id: int) -> list[Post]:
    return db.query(Post).filter(Post.reports_to_post_id == post_id).order_by(Post.title).all()


def get_tree_roots(db: Session, tree_type: str) -> list[Post]:
    return (
        db.query(Post)
        .filter(Post.tree_type == tree_type, Post.reports_to_post_id.is_(None))
        .order_by(Post.title)
        .all()
    )


def get_subtree(db: Session, post_id: int, max_depth: int = 6) -> dict:
    """Nested dict rooted at `post_id`, suitable for feeding react-flow's
    layout on the frontend. Depth-limited so a single API call can't pull an
    unbounded tree for very deep jurisdictions -- the frontend requests
    further levels lazily as the user drills down.
    """
    post = db.get(Post, post_id)
    if post is None:
        return {}

    def build(p: Post, depth: int) -> dict:
        node = {
            "post_id": p.id,
            "title": p.title,
            "tree_type": p.tree_type,
            "cadre": p.cadre,
            "jurisdiction_id": p.jurisdiction_id,
            "edge_label": p.edge_label,
            "children": [],
            "has_more_children": False,
        }
        if depth >= max_depth:
            node["has_more_children"] = bool(get_direct_reports(db, p.id))
            return node
        for child in get_direct_reports(db, p.id):
            node["children"].append(build(child, depth + 1))
        return node

    return build(post, 0)
