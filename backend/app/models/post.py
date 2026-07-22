from sqlalchemy import String, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base


class Post(Base):
    """A structural office/role (e.g. "District Collector, Pune", "Member of
    Parliament, Pune constituency"). Posts -- not people -- form the
    reporting-chain skeleton, since the chain of command exists independently
    of whoever currently holds the seat. Administrative and political posts
    are kept in separate parallel trees via `tree_type`; a post only ever
    reports to another post of the same tree_type.
    """

    __tablename__ = "posts"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(255), index=True)
    tree_type: Mapped[str] = mapped_column(String(32), index=True)  # administrative | political
    cadre: Mapped[str | None] = mapped_column(String(64), nullable=True)

    jurisdiction_id: Mapped[int] = mapped_column(ForeignKey("jurisdictions.id"), index=True)
    reports_to_post_id: Mapped[int | None] = mapped_column(ForeignKey("posts.id"), nullable=True, index=True)
    # Honest description of the edge above, since not every political-tree
    # link is a real chain-of-command (e.g. an MLA does not "report to" the
    # Chief Minister the way a District Collector reports to the Chief
    # Secretary). Examples: "administrative_superior", "cabinet_head",
    # "presiding_officer", "represents_within". Null defaults to
    # "administrative_superior" for the administrative tree.
    edge_label: Mapped[str | None] = mapped_column(String(64), nullable=True)

    jurisdiction: Mapped["Jurisdiction"] = relationship()  # noqa: F821
    reports_to: Mapped["Post | None"] = relationship(remote_side=[id], backref="direct_reports")

    def __repr__(self) -> str:
        return f"<Post {self.title} ({self.tree_type})>"
