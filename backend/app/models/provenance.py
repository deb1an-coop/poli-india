import datetime
from sqlalchemy import String, Integer, DateTime
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class ProvenanceRecord(Base):
    """Source citation for a single fact. `field_name` is null when the
    record applies to the whole entity (e.g. "this Person row came from the
    Civil List 2024 edition"); set when it applies to one field only (e.g.
    photo_url has a different license than the rest of the profile).

    This table is the backbone of the "every displayed fact must be
    traceable to a cited public source" guardrail: the API joins against it
    for every entity it returns, and the frontend renders source+date next
    to each field rather than only at the bottom of the page.
    """

    __tablename__ = "provenance_records"

    id: Mapped[int] = mapped_column(primary_key=True)
    entity_type: Mapped[str] = mapped_column(String(64), index=True)  # "person" | "post" | "tenure" | "elected_declaration" | ...
    entity_id: Mapped[int] = mapped_column(Integer, index=True)
    field_name: Mapped[str | None] = mapped_column(String(128), nullable=True)

    source_name: Mapped[str] = mapped_column(String(255))
    source_url: Mapped[str] = mapped_column(String(1024))
    license: Mapped[str] = mapped_column(String(255))  # e.g. "Government Open Data License - India (GODL)"
    fetched_at: Mapped[datetime.datetime] = mapped_column(DateTime)
    confidence: Mapped[str] = mapped_column(String(32), index=True)  # ConfidenceFlag value
    notes: Mapped[str | None] = mapped_column(String(1024), nullable=True)

    def __repr__(self) -> str:
        return f"<Provenance {self.entity_type}:{self.entity_id}.{self.field_name} <- {self.source_name}>"
