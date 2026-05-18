"""Commit schemas."""

import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class TimelineItem(BaseModel):
    """Timeline item for display."""

    commit_id: uuid.UUID
    snapshot_id: uuid.UUID
    commit_index: int
    title: str
    summary: str | None
    timestamp_start: datetime
    timestamp_end: datetime
    ending_type: str
    relationship_state: dict = Field(default_factory=dict)


class TimelineResponse(BaseModel):
    """Timeline response."""

    repo: dict  # Basic repo info
    timeline: list[TimelineItem]


class CommitDetail(BaseModel):
    """Commit detail."""

    id: uuid.UUID
    repo_id: uuid.UUID
    branch_name: str
    commit_index: int
    timestamp_start: datetime
    timestamp_end: datetime
    ending_type: str
    title: str | None
    summary: str | None
    created_at: datetime


class CommitMessageItem(BaseModel):
    """Single message in a commit."""

    id: uuid.UUID
    sender_role: str
    sender_name: str | None = None
    message_text: str
    message_type: str
    sent_at: datetime
    sequence_no: int


class CommitMessagesResponse(BaseModel):
    """Response for commit messages."""

    commit_id: uuid.UUID
    messages: list[CommitMessageItem]
