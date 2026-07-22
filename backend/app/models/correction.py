import datetime
from sqlalchemy import String, Integer, DateTime, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class CorrectionRequest(Base):
    """A user-submitted correction or removal request for a displayed fact.
    Required by the spec's "correction/removal request mechanism" guardrail.
    Contact info is optional and used only to follow up on the request --
    never displayed publicly.
    """

    __tablename__ = "correction_requests"

    id: Mapped[int] = mapped_column(primary_key=True)
    entity_type: Mapped[str] = mapped_column(String(64))
    entity_id: Mapped[int] = mapped_column(Integer)
    field_name: Mapped[str | None] = mapped_column(String(128), nullable=True)

    message: Mapped[str] = mapped_column(Text)
    requester_contact: Mapped[str | None] = mapped_column(String(255), nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="open", index=True)

    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, default=datetime.datetime.utcnow)
    resolved_at: Mapped[datetime.datetime | None] = mapped_column(DateTime, nullable=True)
    resolution_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
