"""Repo model."""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.db.base import Base


class Repo(Base):
    """Repository for a friend chat history."""

    __tablename__ = "repos"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(Text, nullable=False)
    friend_name: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_type: Mapped[str] = mapped_column(
        Text, nullable=False, default="imported_chat"
    )
    default_branch_name: Mapped[str] = mapped_column(
        Text, nullable=False, default="main"
    )
    status: Mapped[str] = mapped_column(Text, nullable=False, default="active")

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Relationships
    upload_files = relationship("UploadFile", back_populates="repo", cascade="all, delete-orphan")
    raw_messages = relationship("RawMessage", back_populates="repo", cascade="all, delete-orphan")
    commits = relationship("Commit", back_populates="repo", cascade="all, delete-orphan")
    snapshots = relationship("Snapshot", back_populates="repo", cascade="all, delete-orphan")
    branches = relationship("Branch", back_populates="repo", cascade="all, delete-orphan")
    diff_reports = relationship("DiffReport", back_populates="repo", cascade="all, delete-orphan")
    memory_chunks = relationship("MemoryChunk", back_populates="repo", cascade="all, delete-orphan")
