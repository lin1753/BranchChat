"""Branches router."""

import uuid

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.core.exceptions import AppException
from app.pipelines.branch_reply_pipeline import BranchReplyPipeline
from app.schemas.branch import (
    BranchCreate,
    BranchMessageItem,
    BranchMessageResponse,
    BranchMessagesResponse,
    BranchResponse,
    SendBranchMessage,
)
from app.services.branch_service import BranchService
from app.services.snapshot_service import SnapshotService

router = APIRouter(tags=["branches"])


@router.post("", response_model=dict)
def create_branch(
    request: BranchCreate,
    db: Session = Depends(get_db),
):
    """Create a new branch from a snapshot."""
    try:
        # Validate snapshot exists
        snapshot_service = SnapshotService(db)
        snapshot = snapshot_service.get_snapshot_by_id(request.base_snapshot_id)
        if not snapshot:
            raise AppException("not_found", f"Snapshot {request.base_snapshot_id} not found")

        # Create branch
        branch_service = BranchService(db)
        branch = branch_service.create_branch(
            repo_id=request.repo_id,
            base_snapshot_id=request.base_snapshot_id,
        )

        return {
            "data": BranchResponse(
                id=branch.id,
                repo_id=branch.repo_id,
                name=branch.name,
                base_snapshot_id=branch.base_snapshot_id,
                base_commit_id=branch.base_commit_id,
                status=branch.status,
                created_at=branch.created_at,
                ended_at=branch.ended_at,
                ending_reason=branch.ending_reason,
                ending_summary=branch.ending_summary,
            )
        }
    except AppException as e:
        raise HTTPException(status_code=400, detail={"error": {"code": e.code, "message": e.message}})
    except Exception as e:
        raise HTTPException(status_code=500, detail={"error": {"code": "internal_error", "message": str(e)}})


@router.get("/{branch_id}", response_model=dict)
def get_branch(
    branch_id: uuid.UUID,
    db: Session = Depends(get_db),
):
    """Get branch details."""
    try:
        branch_service = BranchService(db)
        branch = branch_service.get_branch_by_id(branch_id)

        if not branch:
            raise HTTPException(
                status_code=404,
                detail={"error": {"code": "not_found", "message": f"Branch {branch_id} not found"}}
            )

        # Get base snapshot for context
        snapshot_service = SnapshotService(db)
        snapshot = snapshot_service.get_snapshot_by_id(branch.base_snapshot_id)

        base_snapshot = None
        if snapshot:
            base_snapshot = {
                "id": snapshot.id,
                "session_title": snapshot.session_summary.get("title", ""),
                "timestamp_end": snapshot.timestamp_end.isoformat(),
                "relationship_state": snapshot.relationship_state,
                "unresolved_state": snapshot.unresolved_state,
            }

        response_data = {
            "id": branch.id,
            "repo_id": branch.repo_id,
            "name": branch.name,
            "status": branch.status,
            "created_at": branch.created_at.isoformat() if branch.created_at else None,
            "ended_at": branch.ended_at.isoformat() if branch.ended_at else None,
            "ending_reason": branch.ending_reason,
            "ending_summary": branch.ending_summary,
            "base_snapshot": base_snapshot,
        }

        return {"data": response_data}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail={"error": {"code": "internal_error", "message": str(e)}})


@router.get("/{branch_id}/messages", response_model=dict)
def get_branch_messages(
    branch_id: uuid.UUID,
    limit: int = 100,
    offset: int = 0,
    db: Session = Depends(get_db),
):
    """Get messages in a branch."""
    try:
        pipeline = BranchReplyPipeline(db)
        result = pipeline.get_messages(branch_id, limit=limit, offset=offset)

        messages = [
            BranchMessageItem(
                id=m.id,
                sender_role=m.sender_role,
                message_text=m.message_text,
                sequence_no=m.sequence_no,
                sent_at=m.sent_at,
            )
            for m in result["messages"]
        ]

        return {
            "data": BranchMessagesResponse(
                branch_id=branch_id,
                messages=messages,
            )
        }
    except AppException as e:
        raise HTTPException(status_code=400, detail={"error": {"code": e.code, "message": e.message}})
    except Exception as e:
        raise HTTPException(status_code=500, detail={"error": {"code": "internal_error", "message": str(e)}})


@router.post("/{branch_id}/messages", response_model=dict)
def send_branch_message(
    branch_id: uuid.UUID,
    request: SendBranchMessage,
    db: Session = Depends(get_db),
):
    """Send a message to branch and get agent reply."""
    try:
        pipeline = BranchReplyPipeline(db)
        result = pipeline.send_message(
            branch_id=branch_id,
            user_message=request.message,
        )

        user_msg = result["user_message"]
        agent_msg = result["agent_message"]
        branch_state = result["branch_state"]

        # Get diff_report_id from branch_state if branch ended
        diff_report_id = branch_state.get("diff_report_id")

        return {
            "data": BranchMessageResponse(
                branch_id=branch_id,
                user_message=BranchMessageItem(
                    id=user_msg.id,
                    sender_role=user_msg.sender_role,
                    message_text=user_msg.message_text,
                    sequence_no=user_msg.sequence_no,
                    sent_at=user_msg.sent_at,
                ),
                agent_message=BranchMessageItem(
                    id=agent_msg.id,
                    sender_role=agent_msg.sender_role,
                    message_text=agent_msg.message_text,
                    sequence_no=agent_msg.sequence_no,
                    sent_at=agent_msg.sent_at,
                ),
                branch_state=branch_state,
                diff_report_id=diff_report_id,
            )
        }
    except AppException as e:
        if e.code == "not_found":
            raise HTTPException(status_code=404, detail={"error": {"code": e.code, "message": e.message}})
        elif e.code == "conflict":
            raise HTTPException(status_code=409, detail={"error": {"code": e.code, "message": e.message}})
        else:
            raise HTTPException(status_code=400, detail={"error": {"code": e.code, "message": e.message}})
    except Exception as e:
        raise HTTPException(status_code=500, detail={"error": {"code": "internal_error", "message": str(e)}})


@router.post("/{branch_id}/messages/stream")
def send_branch_message_stream(
    branch_id: uuid.UUID,
    request: SendBranchMessage,
    db: Session = Depends(get_db),
):
    """Send a message to branch and stream agent reply via SSE.

    Returns a Server-Sent Events stream with the following event types:
    - user_message: The saved user message
    - chunk: Partial text from LLM stream
    - reply_complete: A single reply message is complete
    - branch_state: Branch state change (ended/active)
    - done: All processing finished
    - error: Error occurred
    """
    pipeline = BranchReplyPipeline(db)
    return StreamingResponse(
        pipeline.stream_send_message(
            branch_id=branch_id,
            user_message=request.message,
        ),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
