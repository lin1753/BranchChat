"""Snapshots API router."""

import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas.common import SuccessResponse
from app.schemas.snapshot import SnapshotDetail
from app.services.snapshot_service import SnapshotService

router = APIRouter(tags=["snapshots"])


@router.get("/{snapshot_id}", response_model=SuccessResponse[SnapshotDetail])
def get_snapshot(snapshot_id: uuid.UUID, db: Session = Depends(get_db)) -> dict:
    """Get snapshot by ID."""
    snapshot_service = SnapshotService(db)
    snapshot = snapshot_service.get_snapshot_by_id(snapshot_id)

    if not snapshot:
        raise HTTPException(
            status_code=404,
            detail={"error": {"code": "not_found", "message": "Snapshot not found"}}
        )

    from app.schemas.snapshot import SessionSummary, RelationshipState

    session_summary = None
    if snapshot.session_summary:
        session_summary = SessionSummary(
            title=snapshot.session_summary.get("title", ""),
            summary=snapshot.session_summary.get("summary", ""),
        )

    relationship_state = None
    if snapshot.relationship_state:
        rel = snapshot.relationship_state
        relationship_state = RelationshipState(
            intimacy=rel.get("intimacy"),
            initiative_balance=rel.get("initiative_balance"),
            tension=rel.get("tension"),
            reply_heat=rel.get("reply_heat"),
            intimacy_score=rel.get("intimacy_score"),
            initiative_balance_score=rel.get("initiative_balance_score"),
            tension_score=rel.get("tension_score"),
            reply_heat_score=rel.get("reply_heat_score"),
        )

    detail = SnapshotDetail(
        id=snapshot.id,
        repo_id=snapshot.repo_id,
        commit_id=snapshot.commit_id,
        branch_name=snapshot.branch_name,
        timestamp_start=snapshot.timestamp_start,
        timestamp_end=snapshot.timestamp_end,
        source_type=snapshot.source_type,
        session_summary=session_summary,
        relationship_state=relationship_state,
        persona_state=snapshot.persona_state,
        shared_memory=snapshot.shared_memory,
        unresolved_state=snapshot.unresolved_state,
        world_boundary=snapshot.world_boundary,
        evidence_refs=snapshot.evidence_refs,
        created_at=snapshot.created_at,
    )

    return {"data": detail}
