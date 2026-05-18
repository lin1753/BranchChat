"""Snapshot model."""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.db.base import Base


class Snapshot(Base):
    """Snapshot of session state after a commit."""

    __tablename__ = "snapshots"
    __table_args__ = (
        Index(
            "idx_snapshots_repo_branch_time",
            "repo_id",
            "branch_name",
            "timestamp_end",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    repo_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("repos.id", ondelete="CASCADE"),
        nullable=False,
    )
    commit_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("commits.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )

    branch_name: Mapped[str] = mapped_column(
        Text, nullable=False, default="main"
    )
    timestamp_start: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    timestamp_end: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    source_type: Mapped[str] = mapped_column(
        Text, nullable=False, default="real_chat"
    )

    # JSONB fields for flexible schema
    session_summary: Mapped[dict] = mapped_column(
        JSONB, nullable=False, default=dict
    )
    relationship_state: Mapped[dict] = mapped_column(
        JSONB, nullable=False, default=dict
    )
    persona_state: Mapped[dict] = mapped_column(
        JSONB, nullable=False, default=dict
    )
    shared_memory: Mapped[dict] = mapped_column(
        JSONB, nullable=False, default=dict
    )
    unresolved_state: Mapped[dict] = mapped_column(
        JSONB, nullable=False, default=dict
    )
    world_boundary: Mapped[dict] = mapped_column(
        JSONB, nullable=False, default=dict
    )
    evidence_refs: Mapped[dict] = mapped_column(
        JSONB, nullable=False, default=dict
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    repo = relationship("Repo", back_populates="snapshots")
    commit = relationship("Commit", back_populates="snapshot")
    branches = relationship("Branch", back_populates="base_snapshot")
