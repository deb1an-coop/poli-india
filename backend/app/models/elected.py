import datetime
from sqlalchemy import String, ForeignKey, Integer, JSON, Date
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base


class ElectedDeclaration(Base):
    """ECI-style self-declaration data attached to an election affidavit
    (Form 26). Every field here is self-declared by the candidate, not
    independently verified by this tool or by ECI -- the API always returns
    these tagged `self_declared: true` per the spec's non-negotiable
    guardrail, and the UI must render that tag next to the data, not just in
    a tooltip.
    """

    __tablename__ = "elected_declarations"

    id: Mapped[int] = mapped_column(primary_key=True)
    person_id: Mapped[int] = mapped_column(ForeignKey("people.id"), index=True)
    election_year: Mapped[int] = mapped_column(Integer, index=True)
    election_type: Mapped[str] = mapped_column(String(64))  # e.g. "Lok Sabha General Election", "State Assembly Election"
    constituency_name: Mapped[str | None] = mapped_column(String(255), nullable=True)

    education_declared: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    total_assets_declared: Mapped[str | None] = mapped_column(String(128), nullable=True)  # kept as declared string (e.g. "Rs 4,50,00,000") to avoid implying a normalized/verified figure
    total_liabilities_declared: Mapped[str | None] = mapped_column(String(128), nullable=True)
    criminal_cases_declared: Mapped[list] = mapped_column(JSON, default=list)  # list of {case_description, ipc_sections, court, status}

    affidavit_source_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)

    person: Mapped["Person"] = relationship()  # noqa: F821
