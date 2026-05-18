"""Repo service."""

import uuid

from sqlalchemy.orm import Session

from app.models.repo import Repo
from app.schemas.repo import RepoCreate


class RepoService:
    """Service for repo CRUD operations."""

    def __init__(self, db: Session):
        self.db = db

    def create_repo(self, data: RepoCreate) -> Repo:
        """Create a new repo."""
        repo = Repo(
            name=data.name,
            friend_name=data.friend_name,
            description=data.description,
        )
        self.db.add(repo)
        self.db.commit()
        self.db.refresh(repo)
        return repo

    def get_repo_by_id(self, repo_id: uuid.UUID) -> Repo | None:
        """Get repo by ID."""
        return self.db.query(Repo).filter(Repo.id == repo_id).first()

    def list_repos(self) -> list[Repo]:
        """List all repos."""
        return self.db.query(Repo).order_by(Repo.created_at.desc()).all()

    def get_repo_stats(self, repo_id: uuid.UUID) -> dict:
        """Get repo statistics."""
        repo = self.get_repo_by_id(repo_id)
        if not repo:
            return {}

        return {
            "message_count": len(repo.raw_messages) if hasattr(repo, "raw_messages") else 0,
            "commit_count": len(repo.commits) if hasattr(repo, "commits") else 0,
            "snapshot_count": len(repo.snapshots) if hasattr(repo, "snapshots") else 0,
            "branch_count": len(repo.branches) if hasattr(repo, "branches") else 0,
        }

    def rename_repo(self, repo_id: uuid.UUID, name: str) -> Repo | None:
        """Rename a repo."""
        repo = self.get_repo_by_id(repo_id)
        if not repo:
            return None
        repo.name = name
        self.db.commit()
        self.db.refresh(repo)
        return repo

    def delete_repo(self, repo_id: uuid.UUID) -> bool:
        """Delete a repo and all associated data (manual order to avoid FK violations)."""
        repo = self.get_repo_by_id(repo_id)
        if not repo:
            return False

        from app.models.branch import Branch
        from app.models.branch_message import BranchMessage
        from app.models.snapshot import Snapshot
        from app.models.commit import Commit
        from app.models.raw_message import RawMessage
        from app.models.upload_file import UploadFile
        from app.models.diff_report import DiffReport

        # Delete leaf tables first, working inward to avoid FK violations.
        # 1. Diff reports
        self.db.query(DiffReport).filter(DiffReport.repo_id == repo_id).delete()
        # 2. Branch messages → branches
        branches = self.db.query(Branch).filter(Branch.repo_id == repo_id).all()
        for b in branches:
            self.db.query(BranchMessage).filter(BranchMessage.branch_id == b.id).delete()
        self.db.query(Branch).filter(Branch.repo_id == repo_id).delete()
        # 3. Snapshots
        self.db.query(Snapshot).filter(Snapshot.repo_id == repo_id).delete()
        # 4. Commits — break self-references first
        self.db.query(Commit).filter(Commit.repo_id == repo_id).update(
            {Commit.parent_commit_id: None}, synchronize_session="fetch"
        )
        self.db.query(Commit).filter(Commit.repo_id == repo_id).delete()
        # 5. Raw messages
        self.db.query(RawMessage).filter(RawMessage.repo_id == repo_id).delete()
        # 6. Upload files
        self.db.query(UploadFile).filter(UploadFile.repo_id == repo_id).delete()
        # 7. Finally the repo itself
        self.db.delete(repo)
        self.db.commit()
        return True
