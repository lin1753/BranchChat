"""Commit service."""

import uuid
from datetime import datetime

from sqlalchemy.orm import Session

from app.models.commit import Commit
from app.models.raw_message import RawMessage


class CommitService:
    """Service for commit CRUD operations."""

    def __init__(self, db: Session):
        self.db = db

    def create_commit(
        self,
        repo_id: uuid.UUID,
        branch_name: str,
        commit_index: int,
        start_message_id: uuid.UUID,
        end_message_id: uuid.UUID,
        timestamp_start: datetime,
        timestamp_end: datetime,
        ending_type: str,
        title: str | None = None,
        summary: str | None = None,
        parent_commit_id: uuid.UUID | None = None,
        meta: dict | None = None,
    ) -> Commit:
        """Create a new commit.

        Args:
            repo_id: Repository ID
            branch_name: Branch name (e.g., 'main')
            commit_index: Sequential index in branch
            start_message_id: First message ID in commit
            end_message_id: Last message ID in commit
            timestamp_start: Start timestamp
            timestamp_end: End timestamp
            ending_type: natural_end, weak_end, or unfinished_interrupt
            title: Optional commit title
            summary: Optional commit summary
            parent_commit_id: Optional parent commit ID
            meta: Optional metadata dict

        Returns:
            Created Commit object
        """
        commit = Commit(
            repo_id=repo_id,
            branch_name=branch_name,
            commit_index=commit_index,
            start_message_id=start_message_id,
            end_message_id=end_message_id,
            timestamp_start=timestamp_start,
            timestamp_end=timestamp_end,
            ending_type=ending_type,
            title=title,
            summary=summary,
            parent_commit_id=parent_commit_id,
            meta=meta or {},
        )
        self.db.add(commit)
        self.db.commit()
        self.db.refresh(commit)
        return commit

    def get_commit_by_id(self, commit_id: uuid.UUID) -> Commit | None:
        """Get commit by ID."""
        return self.db.query(Commit).filter(Commit.id == commit_id).first()

    def get_commits_by_repo(
        self,
        repo_id: uuid.UUID,
        branch_name: str = "main",
        limit: int = 100,
        offset: int = 0,
    ) -> list[Commit]:
        """Get commits by repo and branch.

        Args:
            repo_id: Repository ID
            branch_name: Branch name (default 'main')
            limit: Query limit
            offset: Query offset

        Returns:
            List of Commit objects ordered by commit_index
        """
        return (
            self.db.query(Commit)
            .filter(Commit.repo_id == repo_id, Commit.branch_name == branch_name)
            .order_by(Commit.commit_index.asc())
            .offset(offset)
            .limit(limit)
            .all()
        )

    def get_commit_count(self, repo_id: uuid.UUID, branch_name: str = "main") -> int:
        """Get total commit count for repo and branch."""
        return (
            self.db.query(Commit)
            .filter(Commit.repo_id == repo_id, Commit.branch_name == branch_name)
            .count()
        )

    def get_next_commit_index(self, repo_id: uuid.UUID, branch_name: str = "main") -> int:
        """Get next commit index for repo/branch."""
        max_index = (
            self.db.query(Commit.commit_index)
            .filter(Commit.repo_id == repo_id, Commit.branch_name == branch_name)
            .order_by(Commit.commit_index.desc())
            .first()
        )
        return (max_index[0] + 1) if max_index else 0

    def get_commit_messages(self, commit_id: uuid.UUID) -> list[RawMessage]:
        """Get all messages belonging to a commit.

        Uses message IDs to find the sequence_no range, then filters by sequence_no
        to avoid UUID vs integer comparison errors.

        Args:
            commit_id: Commit ID

        Returns:
            List of RawMessage objects in sequence order
        """
        commit = self.get_commit_by_id(commit_id)
        if not commit:
            return []

        # Resolve UUID message IDs to their sequence_no values
        start_msg = self.db.query(RawMessage).filter(
            RawMessage.id == commit.start_message_id
        ).first()
        end_msg = self.db.query(RawMessage).filter(
            RawMessage.id == commit.end_message_id
        ).first()
        if not start_msg or not end_msg:
            return []

        return (
            self.db.query(RawMessage)
            .filter(
                RawMessage.repo_id == commit.repo_id,
                RawMessage.sequence_no >= start_msg.sequence_no,
                RawMessage.sequence_no <= end_msg.sequence_no,
            )
            .order_by(RawMessage.sequence_no.asc())
            .all()
        )

    def update_commit_summary(
        self,
        commit_id: uuid.UUID,
        title: str | None = None,
        summary: str | None = None,
    ) -> Commit | None:
        """Update commit title and summary."""
        commit = self.get_commit_by_id(commit_id)
        if not commit:
            return None

        if title is not None:
            commit.title = title
        if summary is not None:
            commit.summary = summary

        self.db.commit()
        self.db.refresh(commit)
        return commit
