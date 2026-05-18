"""Commit model."""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, Integer, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.db.base import Base


class Commit(Base):
    """A session/commit in the timeline."""

    __tablename__ = "commits"
    __table_args__ = (
        Index(
            "uq_commits_repo_branch_index",
            "repo_id",
            "branch_name",
            "commit_index",
            unique=True,
        ),
        Index(
            "idx_commits_repo_branch_time",
            "repo_id",
            "branch_name",
            "timestamp_start",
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
    branch_name: Mapped[str] = mapped_column(
        Text, nullable=False, default="main"
    )
    parent_commit_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("commits.id", ondelete="SET NULL"),
        nullable=True,
    )

    commit_index: Mapped[int] = mapped_column(Integer, nullable=False)
    start_message_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("raw_messages.id", ondelete="RESTRICT"),
        nullable=False,
    )
    end_message_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("raw_messages.id", ondelete="RESTRICT"),
        nullable=False,
    )

    timestamp_start: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    timestamp_end: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    ending_type: Mapped[str] = mapped_column(Text, nullable=False)
    title: Mapped[str | None] = mapped_column(Text, nullable=True)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    meta: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    repo = relationship("Repo", back_populates="commits")
    snapshot = relationship("Snapshot", back_populates="commit", uselist=False)
