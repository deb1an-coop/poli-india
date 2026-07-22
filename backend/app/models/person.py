from sqlalchemy import String, JSON, Date
from sqlalchemy.orm import Mapped, mapped_column
import datetime

from app.core.db import Base


class Person(Base):
    """A unique individual, after entity resolution/deduplication across
    sources. Only public-facing professional attributes are stored -- no home
    address, personal phone number, or family details (see docs/GUARDRAILS.md).
    """

    __tablename__ = "people"

    id: Mapped[int] = mapped_column(primary_key=True)
    canonical_name: Mapped[str] = mapped_column(String(255), index=True)
    # Alternate spellings / transliterations seen across sources, used by the
    # entity-resolution step and kept so search matches any known variant.
    name_variants: Mapped[list] = mapped_column(JSON, default=list)

    photo_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    photo_license: Mapped[str | None] = mapped_column(String(255), nullable=True)

    date_of_birth: Mapped[datetime.date | None] = mapped_column(Date, nullable=True)
    gender: Mapped[str | None] = mapped_column(String(32), nullable=True)

    # Free-text education summary for career civil servants (from ministry
    # directories/Civil List). Elected officials' self-declared education is
    # kept separately in ElectedDeclaration, since it has different provenance.
    education_summary: Mapped[str | None] = mapped_column(String(2048), nullable=True)

    def __repr__(self) -> str:
        return f"<Person {self.canonical_name}>"
