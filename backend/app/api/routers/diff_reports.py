"""Diff reports API router."""

import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas.common import SuccessResponse
from app.services.diff_service import DiffService

router = APIRouter(tags=["diff_reports"])


@router.get("/{report_id}", response_model=dict)
def get_diff_report(
    report_id: uuid.UUID,
    db: Session = Depends(get_db),
):
    """Get diff report by ID."""
    diff_service = DiffService(db)
    report = diff_service.get_diff_report_by_id(report_id)

    if not report:
        raise HTTPException(
            status_code=404,
            detail={"error": {"code": "not_found", "message": f"Diff report {report_id} not found"}}
        )

    # Build response
    response_data = {
        "id": report.id,
        "repo_id": report.repo_id,
        "branch_id": report.branch_id,
        "base_snapshot_id": report.base_snapshot_id,
        "report_summary": report.report_summary,
        "trajectory_diff": report.trajectory_diff,
        "key_divergence_points": report.key_divergence_points,
        "communication_biases": report.communication_biases,
        "repair_suggestions": report.repair_suggestions,
        "full_report": report.full_report,
        "created_at": report.created_at.isoformat() if report.created_at else None,
    }

    return {"data": response_data}
