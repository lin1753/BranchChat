"""Diff report schemas."""

import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class TrajectoryDiff(BaseModel):
    """Trajectory diff comparison."""

    intimacy: dict = Field(default_factory=dict)
    initiative_balance: dict = Field(default_factory=dict)
    tension: dict = Field(default_factory=dict)
    reply_heat: dict = Field(default_factory=dict)


class DivergencePoint(BaseModel):
    """Key divergence point."""

    title: str
    description: str


class CommunicationBias(BaseModel):
    """Communication bias observation."""

    title: str
    description: str


class RepairSuggestion(BaseModel):
    """Repair suggestion."""

    title: str
    description: str


class DiffReportResponse(BaseModel):
    """Diff report response."""

    id: uuid.UUID
    repo_id: uuid.UUID
    branch_id: uuid.UUID
    base_snapshot_id: uuid.UUID
    report_summary: str
    trajectory_diff: TrajectoryDiff
    key_divergence_points: list[DivergencePoint]
    communication_biases: list[CommunicationBias]
    repair_suggestions: list[RepairSuggestion]
    full_report: dict = Field(default_factory=dict)
    created_at: datetime
