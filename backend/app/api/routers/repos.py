"""Repos API router."""

import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas.commit import TimelineItem, TimelineResponse
from app.schemas.common import SuccessResponse
from app.schemas.repo import RepoDetail, RepoListItem
from app.services.commit_service import CommitService
from app.services.repo_service import RepoService
from app.services.snapshot_service import SnapshotService

router = APIRouter(tags=["repos"])


class RenameRepoBody(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)


@router.get("", response_model=SuccessResponse[list[RepoListItem]])
def list_repos(db: Session = Depends(get_db)) -> dict:
    """List all repositories."""
    repo_service = RepoService(db)
    repos = repo_service.list_repos()

    items = []
    for repo in repos:
        stats = repo_service.get_repo_stats(repo.id)
        items.append(
            RepoListItem(
                id=repo.id,
                name=repo.name,
                friend_name=repo.friend_name,
                status=repo.status,
                created_at=repo.created_at,
                updated_at=getattr(repo, 'updated_at', None),
                stats=stats,
            )
        )

    return {"data": items}


@router.patch("/{repo_id}", response_model=SuccessResponse[RepoListItem])
def rename_repo(repo_id: uuid.UUID, body: RenameRepoBody, db: Session = Depends(get_db)) -> dict:
    """Rename a repository."""
    repo_service = RepoService(db)
    repo = repo_service.rename_repo(repo_id, body.name)

    if not repo:
        raise HTTPException(
            status_code=404,
            detail={"error": {"code": "not_found", "message": "Repository not found"}}
        )

    stats = repo_service.get_repo_stats(repo.id) if repo else {}
    return {
        "data": RepoListItem(
            id=repo.id,
            name=repo.name,
            friend_name=repo.friend_name,
            status=repo.status,
            created_at=repo.created_at,
            updated_at=getattr(repo, 'updated_at', None),
            stats=stats,
        )
    }


@router.delete("/{repo_id}", response_model=SuccessResponse[dict])
def delete_repo(repo_id: uuid.UUID, db: Session = Depends(get_db)) -> dict:
    """Delete a repository."""
    repo_service = RepoService(db)
    if not repo_service.delete_repo(repo_id):
        raise HTTPException(
            status_code=404,
            detail={"error": {"code": "not_found", "message": "Repository not found"}}
        )
    return {"data": {"deleted": True}}


@router.get("/{repo_id}", response_model=SuccessResponse[RepoDetail])
def get_repo(repo_id: uuid.UUID, db: Session = Depends(get_db)) -> dict:
    """Get repository by ID."""
    repo_service = RepoService(db)
    repo = repo_service.get_repo_by_id(repo_id)

    if not repo:
        raise HTTPException(
            status_code=404,
            detail={"error": {"code": "not_found", "message": "Repository not found"}}
        )

    stats = repo_service.get_repo_stats(repo_id)

    detail = RepoDetail(
        id=repo.id,
        name=repo.name,
        friend_name=repo.friend_name,
        description=repo.description,
        status=repo.status,
        created_at=repo.created_at,
        updated_at=getattr(repo, 'updated_at', None),
        stats=stats,
    )

    return {"data": detail}


@router.get("/{repo_id}/timeline", response_model=SuccessResponse[TimelineResponse])
def get_repo_timeline(repo_id: uuid.UUID, db: Session = Depends(get_db)) -> dict:
    """Get repository timeline (commits + snapshots)."""
    repo_service = RepoService(db)
    commit_service = CommitService(db)
    snapshot_service = SnapshotService(db)

    # Check repo exists
    repo = repo_service.get_repo_by_id(repo_id)
    if not repo:
        raise HTTPException(
            status_code=404,
            detail={"error": {"code": "not_found", "message": "Repository not found"}}
        )

    # Get commits
    commits = commit_service.get_commits_by_repo(repo_id, branch_name="main")

    # Build timeline items
    timeline = []
    for commit in commits:
        # Get snapshot for commit
        snapshot = snapshot_service.get_snapshot_by_commit(commit.id)
        snapshot_id = snapshot.id if snapshot else uuid.uuid4()  # Fallback

        relationship_state = {}
        if snapshot and snapshot.relationship_state:
            relationship_state = snapshot.relationship_state

        item = TimelineItem(
            commit_id=commit.id,
            snapshot_id=snapshot_id,
            commit_index=commit.commit_index,
            title=commit.title or f"会话 {commit.commit_index}",
            summary=commit.summary,
            timestamp_start=commit.timestamp_start,
            timestamp_end=commit.timestamp_end,
            ending_type=commit.ending_type,
            relationship_state=relationship_state,
        )
        timeline.append(item)

    return {
        "data": TimelineResponse(
            repo={
                "id": repo.id,
                "name": repo.name,
                "friend_name": repo.friend_name,
            },
            timeline=timeline,
        )
    }
