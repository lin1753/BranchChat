"""Repo schemas."""

import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class RepoListItem(BaseModel):
    """Repo list item response."""

    id: uuid.UUID
    name: str
    friend_name: str
    status: str
    created_at: datetime
    updated_at: datetime | None = None
    stats: dict = Field(default_factory=dict)


class RepoDetail(BaseModel):
    """Repo detail response."""

    id: uuid.UUID
    name: str
    friend_name: str
    description: str | None = None
    source_type: str = "weflow"
    default_branch_name: str = "main"
    status: str
    created_at: datetime
    updated_at: datetime | None = None
    stats: dict = Field(default_factory=dict)


class RepoCreate(BaseModel):
    """Repo creation request."""

    name: str
    friend_name: str
    description: str | None = None
