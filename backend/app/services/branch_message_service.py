"""Branch message service."""

import uuid
from datetime import datetime

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.logging import logger
from app.models.branch_message import BranchMessage


class BranchMessageService:
    """Service for branch message CRUD operations."""

    def __init__(self, db: Session):
        self.db = db

    def create_message(
        self,
        branch_id: uuid.UUID,
        sender_role: str,
        message_text: str,
        sequence_no: int | None = None,
    ) -> BranchMessage:
        """Create a new message in a branch.

        Args:
            branch_id: Branch ID
            sender_role: Sender role (user/agent)
            message_text: Message content
            sequence_no: Optional sequence number (auto-generated if not provided)

        Returns:
            Created BranchMessage object
        """
        if sequence_no is None:
            sequence_no = self.get_next_sequence_no(branch_id)

        message = BranchMessage(
            branch_id=branch_id,
            sender_role=sender_role,
            message_text=message_text,
            sequence_no=sequence_no,
            sent_at=datetime.utcnow(),
            meta={},
        )
        self.db.add(message)
        self.db.commit()
        self.db.refresh(message)

        logger.info(f"Created branch message: {message.id} in branch {branch_id}")
        return message

    def get_message_by_id(self, message_id: uuid.UUID) -> BranchMessage | None:
        """Get message by ID."""
        return self.db.query(BranchMessage).filter(BranchMessage.id == message_id).first()

    def get_messages_by_branch(
        self,
        branch_id: uuid.UUID,
        limit: int = 100,
        offset: int = 0,
    ) -> list[BranchMessage]:
        """Get messages by branch.

        Args:
            branch_id: Branch ID
            limit: Query limit
            offset: Query offset

        Returns:
            List of BranchMessage objects ordered by sequence_no
        """
        return (
            self.db.query(BranchMessage)
            .filter(BranchMessage.branch_id == branch_id)
            .order_by(BranchMessage.sequence_no.asc())
            .offset(offset)
            .limit(limit)
            .all()
        )

    def get_next_sequence_no(self, branch_id: uuid.UUID) -> int:
        """Get the next sequence number for a branch.

        Args:
            branch_id: Branch ID

        Returns:
            Next sequence number (1-based)
        """
        max_seq = (
            self.db.query(func.max(BranchMessage.sequence_no))
            .filter(BranchMessage.branch_id == branch_id)
            .scalar()
        )
        return (max_seq or 0) + 1

    def get_message_count(self, branch_id: uuid.UUID) -> int:
        """Get total message count for branch."""
        return (
            self.db.query(BranchMessage)
            .filter(BranchMessage.branch_id == branch_id)
            .count()
        )

    def get_latest_messages(
        self,
        branch_id: uuid.UUID,
        limit: int = 10,
    ) -> list[BranchMessage]:
        """Get latest messages for context.

        Args:
            branch_id: Branch ID
            limit: Number of messages to retrieve

        Returns:
            List of recent BranchMessage objects ordered by sequence_no desc
        """
        return (
            self.db.query(BranchMessage)
            .filter(BranchMessage.branch_id == branch_id)
            .order_by(BranchMessage.sequence_no.desc())
            .limit(limit)
            .all()
        )

    def delete_message(self, message_id: uuid.UUID) -> bool:
        """Delete a message by ID.

        Args:
            message_id: Message ID

        Returns:
            True if deleted, False if not found
        """
        message = self.get_message_by_id(message_id)
        if not message:
            return False

        self.db.delete(message)
        self.db.commit()

        logger.info(f"Deleted branch message: {message_id}")
        return True
