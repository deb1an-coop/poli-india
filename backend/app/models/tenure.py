import datetime
from sqlalchemy import String, ForeignKey, Date, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base


class Tenure(Base):
    """A person's occupancy of a post over a date range. Kept distinct from
    Post so posting history (past tenures) is preserved rather than
    overwritten -- this is what "prior postings / tenure dates" in the spec
    refers to.
    """

    __tablename__ = "tenures"

    id: Mapped[int] = mapped_column(primary_key=True)
    person_id: Mapped[int] = mapped_column(ForeignKey("people.id"), index=True)
    post_id: Mapped[int] = mapped_column(ForeignKey("posts.id"), index=True)

    start_date: Mapped[datetime.date | None] = mapped_column(Date, nullable=True)
    end_date: Mapped[datetime.date | None] = mapped_column(Date, nullable=True)
    is_current: Mapped[bool] = mapped_column(Boolean, default=False, index=True)

    person: Mapped["Person"] = relationship()  # noqa: F821
    post: Mapped["Post"] = relationship()


class PoliticalAffiliation(Base):
    """Party affiliation for an elected official's tenure. Deliberately absent
    for career civil servants, who are politically neutral by service rule --
    the API returns null with an explicit "not_applicable_career_civil_servant"
    marker rather than omitting the field, so the UI can show *why* it's
    blank instead of looking like missing data.
    """

    __tablename__ = "political_affiliations"

    id: Mapped[int] = mapped_column(primary_key=True)
    tenure_id: Mapped[int] = mapped_column(ForeignKey("tenures.id"), index=True)
    party_name: Mapped[str] = mapped_column(String(255))
    party_abbreviation: Mapped[str | None] = mapped_column(String(32), nullable=True)
    as_of_date: Mapped[datetime.date | None] = mapped_column(Date, nullable=True)

    tenure: Mapped["Tenure"] = relationship()


class CareerEvent(Base):
    """A single prior-posting entry in a person's career history, independent
    of the Tenure table so it can capture postings that predate this tool's
    jurisdiction/post catalogue (e.g. a posting in a since-renamed district).
    """

    __tablename__ = "career_events"

    id: Mapped[int] = mapped_column(primary_key=True)
    person_id: Mapped[int] = mapped_column(ForeignKey("people.id"), index=True)
    title: Mapped[str] = mapped_column(String(255))
    organization: Mapped[str | None] = mapped_column(String(255), nullable=True)
    start_date: Mapped[datetime.date | None] = mapped_column(Date, nullable=True)
    end_date: Mapped[datetime.date | None] = mapped_column(Date, nullable=True)

    person: Mapped["Person"] = relationship()
