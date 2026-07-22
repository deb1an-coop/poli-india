from sqlalchemy import String, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base


class PincodeMapping(Base):
    """Maps an Indian PIN code to the jurisdictions a citizen there falls
    under, so a user's location resolves to "their" officials. A pincode can
    span more than one ward/panchayat in reality; this table holds the
    primary/representative mapping used for search, sourced from the
    India Post PIN code directory (data.gov.in) and the Delimitation
    Commission's constituency maps.
    """

    __tablename__ = "pincode_mappings"

    id: Mapped[int] = mapped_column(primary_key=True)
    pincode: Mapped[str] = mapped_column(String(6), index=True)
    district_name: Mapped[str] = mapped_column(String(255))
    state_name: Mapped[str] = mapped_column(String(255))

    jurisdiction_id: Mapped[int] = mapped_column(ForeignKey("jurisdictions.id"), index=True)
    jurisdiction: Mapped["Jurisdiction"] = relationship()  # noqa: F821
