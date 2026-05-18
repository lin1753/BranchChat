"""Snapshot schemas."""

import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class SessionSummary(BaseModel):
    """Session summary structure."""

    title: str
    summary: str


class RelationshipState(BaseModel):
    """Relationship state structure."""

    intimacy: str | None = None
    initiative_balance: str | None = None
    tension: str | None = None
    reply_heat: str | None = None
    intimacy_score: float | None = None
    initiative_balance_score: float | None = None
    tension_score: float | None = None
    reply_heat_score: float | None = None


class SnapshotDetail(BaseModel):
    """Snapshot detail response."""

    id: uuid.UUID
    repo_id: uuid.UUID
    commit_id: uuid.UUID
    branch_name: str
    timestamp_start: datetime
    timestamp_end: datetime
    source_type: str

    session_summary: SessionSummary | None = None
    relationship_state: RelationshipState | None = None
    persona_state: dict = Field(default_factory=dict)
    shared_memory: dict = Field(default_factory=dict)
    unresolved_state: dict = Field(default_factory=dict)
    world_boundary: dict = Field(default_factory=dict)
    evidence_refs: dict = Field(default_factory=dict)

    created_at: datetime
