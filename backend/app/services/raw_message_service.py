"""Raw message service."""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy.orm import Session

from app.models.raw_message import RawMessage


class RawMessageService:
    """Service for raw message operations."""

    def __init__(self, db: Session):
        self.db = db

    def create_raw_message(
        self,
        repo_id: uuid.UUID,
        sender_role: str,
        sender_name: str | None,
        message_text: str,
        message_type: str,
        sent_at: datetime,
        sequence_no: int,
        source_meta: dict | None = None,
    ) -> RawMessage:
        """Create a single raw message."""
        raw_message = RawMessage(
            repo_id=repo_id,
            sender_role=sender_role,
            sender_name=sender_name,
            message_text=message_text,
            message_type=message_type,
            sent_at=sent_at,
            sequence_no=sequence_no,
            source_meta=source_meta or {},
        )
        self.db.add(raw_message)
        return raw_message

    def bulk_insert_raw_messages(
        self,
        repo_id: uuid.UUID,
        messages: list[dict[str, Any]],
    ) -> list[RawMessage]:
        """Bulk insert raw messages from parsed import data.

        Args:
            repo_id: Target repo ID
            messages: List of parsed messages from WeFlow or other parser

        Returns:
            List of created RawMessage objects
        """
        from app.utils.weflow_parser import map_message_type, map_sender_role, parse_timestamp

        created_messages = []
        for idx, msg in enumerate(messages, start=1):
            # Map WeFlow fields to our model
            sender_role, sender_name = map_sender_role(
                msg.get("is_send", 0),
                msg.get("sender_username", ""),
            )

            # Parse timestamp
            sent_at = parse_timestamp(msg.get("create_time", 0))

            # Map message type
            message_type = map_message_type(
                msg.get("type", "文本消息"),
                msg.get("local_type", 1),
            )

            raw_msg = self.create_raw_message(
                repo_id=repo_id,
                sender_role=sender_role,
                sender_name=msg.get("sender_display_name") or sender_name,
                message_text=msg.get("content", ""),
                message_type=message_type,
                sent_at=sent_at,
                sequence_no=idx,
                source_meta={
                    "local_id": msg.get("local_id"),
                    "platform_message_id": msg.get("platform_message_id"),
                },
            )
            created_messages.append(raw_msg)

        self.db.commit()
        return created_messages

    def get_messages_by_repo(
        self,
        repo_id: uuid.UUID,
        limit: int = 100,
        offset: int = 0,
    ) -> list[RawMessage]:
        """Get messages by repo with pagination."""
        return (
            self.db.query(RawMessage)
            .filter(RawMessage.repo_id == repo_id)
            .order_by(RawMessage.sent_at)
            .offset(offset)
            .limit(limit)
            .all()
        )

    def get_message_count(self, repo_id: uuid.UUID) -> int:
        """Get total message count for repo."""
        return (
            self.db.query(RawMessage)
            .filter(RawMessage.repo_id == repo_id)
            .count()
        )
