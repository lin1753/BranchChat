"""Raw message schemas."""

import uuid
from datetime import datetime

from pydantic import BaseModel


class RawMessageItem(BaseModel):
    """Raw message item."""

    id: uuid.UUID
    sender_role: str
    sender_name: str | None
    message_text: str
    message_type: str
    sent_at: datetime
    sequence_no: int


class RawMessageList(BaseModel):
    """List of raw messages."""

    repo_id: uuid.UUID
    messages: list[RawMessageItem]
    total: int
