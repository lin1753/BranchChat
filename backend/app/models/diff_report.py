"""DiffReport model."""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.db.base import Base


class DiffReport(Base):
    """Diff report comparing branch to main timeline."""

    __tablename__ = "diff_reports"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    repo_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("repos.id", ondelete="CASCADE"),
        nullable=False,
    )
    branch_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("branches.id", ondelete="CASCADE"),
        nullable=False,
    )
    base_snapshot_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("snapshots.id", ondelete="RESTRICT"),
        nullable=False,
    )

    report_summary: Mapped[str] = mapped_column(Text, nullable=False)
    trajectory_diff: Mapped[dict] = mapped_column(
        JSONB, nullable=False, default=dict
    )
    key_divergence_points: Mapped[list] = mapped_column(
        JSONB, nullable=False, default=list
    )
    communication_biases: Mapped[list] = mapped_column(
        JSONB, nullable=False, default=list
    )
    repair_suggestions: Mapped[list] = mapped_column(
        JSONB, nullable=False, default=list
    )
    full_report: Mapped[dict] = mapped_column(
        JSONB, nullable=False, default=dict
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    repo = relationship("Repo", back_populates="diff_reports")
    branch = relationship("Branch", back_populates="diff_report")
