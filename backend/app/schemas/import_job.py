"""Import schemas."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ImportSummary(BaseModel):
    """Import summary statistics."""

    model_config = ConfigDict(from_attributes=True)

    message_count: int
    commit_count: int
    snapshot_count: int


class ImportResponse(BaseModel):
    """Import response."""

    model_config = ConfigDict(from_attributes=True)

    repo_id: uuid.UUID
    repo_name: str
    friend_name: str
    import_summary: ImportSummary


class ImportStatus(BaseModel):
    """Import job status."""

    model_config = ConfigDict(from_attributes=True)

    job_id: uuid.UUID
    status: str  # pending, running, success, failed
    progress: int  # 0-100
    created_at: datetime
    updated_at: datetime | None
    error_message: str | None
