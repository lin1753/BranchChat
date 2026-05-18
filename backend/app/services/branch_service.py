"""Branch service."""

import uuid
from datetime import datetime

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.logging import logger
from app.models.branch import Branch
from app.models.snapshot import Snapshot
from app.services.snapshot_service import SnapshotService


class BranchService:
    """Service for branch CRUD operations."""

    def __init__(self, db: Session):
        self.db = db

    def create_branch(
        self,
        repo_id: uuid.UUID,
        base_snapshot_id: uuid.UUID,
        name: str | None = None,
    ) -> Branch:
        """Create a new branch from a snapshot.

        Args:
            repo_id: Repository ID
            base_snapshot_id: Base snapshot ID to branch from
            name: Optional branch name (auto-generated if not provided)

        Returns:
            Created Branch object
        """
        # Get snapshot to extract base_commit_id
        snapshot_service = SnapshotService(self.db)
        snapshot = snapshot_service.get_snapshot_by_id(base_snapshot_id)

        if not snapshot:
            raise ValueError(f"Snapshot {base_snapshot_id} not found")

        # Auto-generate branch name if not provided
        if not name:
            name = self._generate_branch_name(repo_id)

        branch = Branch(
            repo_id=repo_id,
            name=name,
            base_snapshot_id=base_snapshot_id,
            base_commit_id=snapshot.commit_id,
            status="active",
            meta={},
        )
        self.db.add(branch)
        self.db.commit()
        self.db.refresh(branch)

        logger.info(f"Created branch: {branch.id} ({name}) from snapshot {base_snapshot_id}")
        return branch

    def _generate_branch_name(self, repo_id: uuid.UUID) -> str:
        """Generate a unique branch name for the repo."""
        count = (
            self.db.query(func.count(Branch.id))
            .filter(Branch.repo_id == repo_id)
            .scalar()
        )
        return f"branch_{count + 1:03d}"

    def get_branch_by_id(self, branch_id: uuid.UUID) -> Branch | None:
        """Get branch by ID."""
        return self.db.query(Branch).filter(Branch.id == branch_id).first()

    def get_branches_by_repo(
        self,
        repo_id: uuid.UUID,
        limit: int = 100,
        offset: int = 0,
    ) -> list[Branch]:
        """Get branches by repo.

        Args:
            repo_id: Repository ID
            limit: Query limit
            offset: Query offset

        Returns:
            List of Branch objects ordered by created_at desc
        """
        return (
            self.db.query(Branch)
            .filter(Branch.repo_id == repo_id)
            .order_by(Branch.created_at.desc())
            .offset(offset)
            .limit(limit)
            .all()
        )

    def get_branch_count(self, repo_id: uuid.UUID) -> int:
        """Get total branch count for repo."""
        return self.db.query(Branch).filter(Branch.repo_id == repo_id).count()

    def update_branch_status(
        self,
        branch_id: uuid.UUID,
        status: str,
        ended_at: datetime | None = None,
        ending_reason: str | None = None,
        ending_summary: str | None = None,
    ) -> Branch | None:
        """Update branch status.

        Args:
            branch_id: Branch ID
            status: New status (active/ended)
            ended_at: Optional ended timestamp
            ending_reason: Optional ending reason
            ending_summary: Optional ending summary

        Returns:
            Updated Branch or None
        """
        branch = self.get_branch_by_id(branch_id)
        if not branch:
            return None

        branch.status = status
        if ended_at:
            branch.ended_at = ended_at
        if ending_reason:
            branch.ending_reason = ending_reason
        if ending_summary:
            branch.ending_summary = ending_summary

        self.db.commit()
        self.db.refresh(branch)

        logger.info(f"Updated branch {branch_id} status to {status}")
        return branch

    def end_branch(
        self,
        branch_id: uuid.UUID,
        ending_reason: str,
        ending_summary: str,
    ) -> Branch | None:
        """End a branch.

        Args:
            branch_id: Branch ID
            ending_reason: Reason for ending
            ending_summary: Summary of the branch

        Returns:
            Updated Branch or None
        """
        return self.update_branch_status(
            branch_id=branch_id,
            status="ended",
            ended_at=datetime.utcnow(),
            ending_reason=ending_reason,
            ending_summary=ending_summary,
        )
