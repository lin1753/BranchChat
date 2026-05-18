"""Branch schemas."""

import uuid
from datetime import datetime

from pydantic import BaseModel


class BranchCreate(BaseModel):
    """Create branch request."""

    repo_id: uuid.UUID
    base_snapshot_id: uuid.UUID


class BranchResponse(BaseModel):
    """Branch response."""

    id: uuid.UUID
    repo_id: uuid.UUID
    name: str
    base_snapshot_id: uuid.UUID
    base_commit_id: uuid.UUID
    status: str
    created_at: datetime
    ended_at: datetime | None
    ending_reason: str | None
    ending_summary: str | None


class BranchMessageItem(BaseModel):
    """Branch message item."""

    id: uuid.UUID
    sender_role: str
    message_text: str
    sequence_no: int
    sent_at: datetime


class BranchMessagesResponse(BaseModel):
    """Branch messages list."""

    branch_id: uuid.UUID
    messages: list[BranchMessageItem]


class SendBranchMessage(BaseModel):
    """Send message to branch request."""

    message: str


class StreamBranchMessageRequest(BaseModel):
    """Send message to branch via SSE stream request."""

    message: str


class BranchMessageResponse(BaseModel):
    """Branch message response (includes agent reply)."""

    branch_id: uuid.UUID
    user_message: BranchMessageItem
    agent_message: BranchMessageItem
    branch_state: dict
    diff_report_id: uuid.UUID | None = None


class SSEEventBase(BaseModel):
    """Base schema for SSE event data."""

    type: str  # chunk, reply_complete, branch_state, done, error, user_message


class SSEChunkEvent(BaseModel):
    """SSE chunk event — partial text from LLM stream."""

    type: str = "chunk"
    text: str


class SSEReplyCompleteEvent(BaseModel):
    """SSE reply_complete event — a single reply message is fully generated."""

    type: str = "reply_complete"
    index: int
    id: uuid.UUID
    sender_role: str
    message_text: str
    sequence_no: int
    sent_at: str | None


class SSEBranchStateEvent(BaseModel):
    """SSE branch_state event — branch status change."""

    type: str = "branch_state"
    status: str  # active or ended
    ended: bool
    ending_reason: str | None = None
    ending_summary: str | None = None
    diff_report_id: str | None = None


class SSEDoneEvent(BaseModel):
    """SSE done event — all processing finished."""

    type: str = "done"


class SSEErrorEvent(BaseModel):
    """SSE error event."""

    type: str = "error"
    code: str
    message: str
