from sqlalchemy import ForeignKey, String, Float, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base
from app.models.enums import JurisdictionLevel


class Jurisdiction(Base):
    """A geographic/administrative unit: country, state, district, block, ward,
    or an electoral constituency. Both the administrative tree and the
    political tree are anchored to jurisdictions, but a constituency (e.g. a
    Lok Sabha seat) is a distinct jurisdiction from the revenue district it
    overlaps, since their boundaries are not the same thing.
    """

    __tablename__ = "jurisdictions"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255), index=True)
    level: Mapped[str] = mapped_column(String(32), index=True)
    parent_id: Mapped[int | None] = mapped_column(ForeignKey("jurisdictions.id"), nullable=True)

    state_code: Mapped[str | None] = mapped_column(String(8), nullable=True, index=True)
    lgd_code: Mapped[str | None] = mapped_column(String(32), nullable=True, index=True)  # Local Government Directory code (data.gov.in standard)
    census_code: Mapped[str | None] = mapped_column(String(32), nullable=True)

    centroid_lat: Mapped[float | None] = mapped_column(Float, nullable=True)
    centroid_lon: Mapped[float | None] = mapped_column(Float, nullable=True)
    # District-level boundary polygon (GeoJSON geometry, not a full Feature), stored as
    # text since SQLite has no native geometry type. Only populated for level="district".
    boundary_geojson: Mapped[str | None] = mapped_column(Text, nullable=True)

    parent: Mapped["Jurisdiction | None"] = relationship(remote_side=[id], backref="children")

    def __repr__(self) -> str:
        return f"<Jurisdiction {self.level}:{self.name}>"
