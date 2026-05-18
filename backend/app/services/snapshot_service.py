"""Snapshot service."""

import uuid
from datetime import datetime

from sqlalchemy.orm import Session

from app.models.snapshot import Snapshot


class SnapshotService:
    """Service for snapshot CRUD operations."""

    def __init__(self, db: Session):
        self.db = db

    def create_snapshot(
        self,
        repo_id: uuid.UUID,
        commit_id: uuid.UUID,
        branch_name: str,
        timestamp_start: datetime,
        timestamp_end: datetime,
        session_summary: dict,
        relationship_state: dict,
        persona_state: dict | None = None,
        shared_memory: dict | None = None,
        unresolved_state: dict | None = None,
        world_boundary: dict | None = None,
        evidence_refs: dict | None = None,
    ) -> Snapshot:
        """Create a new snapshot.

        Args:
            repo_id: Repository ID
            commit_id: Associated commit ID
            branch_name: Branch name (default 'main')
            timestamp_start: Session start timestamp
            timestamp_end: Session end timestamp
            session_summary: Session summary dict with title and summary
            relationship_state: Relationship state dict
            persona_state: Optional persona state dict
            shared_memory: Optional shared memory dict
            unresolved_state: Optional unresolved state dict
            world_boundary: Optional world boundary dict
            evidence_refs: Optional evidence refs dict

        Returns:
            Created Snapshot object
        """
        snapshot = Snapshot(
            repo_id=repo_id,
            commit_id=commit_id,
            branch_name=branch_name,
            timestamp_start=timestamp_start,
            timestamp_end=timestamp_end,
            session_summary=session_summary,
            relationship_state=relationship_state,
            persona_state=persona_state or {},
            shared_memory=shared_memory or {},
            unresolved_state=unresolved_state or {},
            world_boundary=world_boundary or {},
            evidence_refs=evidence_refs or {},
        )
        self.db.add(snapshot)
        self.db.commit()
        self.db.refresh(snapshot)
        return snapshot

    def get_snapshot_by_id(self, snapshot_id: uuid.UUID) -> Snapshot | None:
        """Get snapshot by ID."""
        return self.db.query(Snapshot).filter(Snapshot.id == snapshot_id).first()

    def get_snapshot_by_commit(self, commit_id: uuid.UUID) -> Snapshot | None:
        """Get snapshot by commit ID."""
        return self.db.query(Snapshot).filter(Snapshot.commit_id == commit_id).first()

    def get_snapshots_by_repo(
        self,
        repo_id: uuid.UUID,
        branch_name: str = "main",
        limit: int = 100,
        offset: int = 0,
    ) -> list[Snapshot]:
        """Get snapshots by repo and branch.

        Args:
            repo_id: Repository ID
            branch_name: Branch name (default 'main')
            limit: Query limit
            offset: Query offset

        Returns:
            List of Snapshot objects ordered by timestamp_end
        """
        return (
            self.db.query(Snapshot)
            .filter(Snapshot.repo_id == repo_id, Snapshot.branch_name == branch_name)
            .order_by(Snapshot.timestamp_end.desc())
            .offset(offset)
            .limit(limit)
            .all()
        )

    def get_latest_snapshot(self, repo_id: uuid.UUID, branch_name: str = "main") -> Snapshot | None:
        """Get the latest snapshot for a repo/branch."""
        return (
            self.db.query(Snapshot)
            .filter(Snapshot.repo_id == repo_id, Snapshot.branch_name == branch_name)
            .order_by(Snapshot.timestamp_end.desc())
            .first()
        )

    def get_snapshot_count(self, repo_id: uuid.UUID, branch_name: str = "main") -> int:
        """Get total snapshot count for repo and branch."""
        return (
            self.db.query(Snapshot)
            .filter(Snapshot.repo_id == repo_id, Snapshot.branch_name == branch_name)
            .count()
        )

    def update_snapshot(
        self,
        snapshot_id: uuid.UUID,
        **kwargs,
    ) -> Snapshot | None:
        """Update snapshot fields.

        Args:
            snapshot_id: Snapshot ID
            **kwargs: Fields to update

        Returns:
            Updated Snapshot or None
        """
        snapshot = self.get_snapshot_by_id(snapshot_id)
        if not snapshot:
            return None

        allowed_fields = [
            "session_summary",
            "relationship_state",
            "persona_state",
            "shared_memory",
            "unresolved_state",
            "world_boundary",
            "evidence_refs",
        ]

        for field, value in kwargs.items():
            if field in allowed_fields and hasattr(snapshot, field):
                setattr(snapshot, field, value)

        self.db.commit()
        self.db.refresh(snapshot)
        return snapshot
