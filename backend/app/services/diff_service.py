"""Diff report service."""

import uuid
from datetime import datetime

from sqlalchemy.orm import Session

from app.models.diff_report import DiffReport


class DiffService:
    """Service for diff report CRUD operations."""

    def __init__(self, db: Session):
        self.db = db

    def create_diff_report(
        self,
        repo_id: uuid.UUID,
        branch_id: uuid.UUID,
        base_snapshot_id: uuid.UUID,
        report_summary: str,
        trajectory_diff: dict,
        key_divergence_points: list,
        communication_biases: list,
        repair_suggestions: list,
        full_report: dict | None = None,
    ) -> DiffReport:
        """Create a new diff report.

        Args:
            repo_id: Repository ID
            branch_id: Associated branch ID
            base_snapshot_id: Base snapshot ID
            report_summary: Brief summary of the report
            trajectory_diff: Trajectory comparison dict
            key_divergence_points: Key divergence points list
            communication_biases: Communication biases list
            repair_suggestions: Repair suggestions list
            full_report: Optional full report dict

        Returns:
            Created DiffReport object
        """
        diff_report = DiffReport(
            repo_id=repo_id,
            branch_id=branch_id,
            base_snapshot_id=base_snapshot_id,
            report_summary=report_summary,
            trajectory_diff=trajectory_diff,
            key_divergence_points=key_divergence_points,
            communication_biases=communication_biases,
            repair_suggestions=repair_suggestions,
            full_report=full_report or {},
        )
        self.db.add(diff_report)
        self.db.commit()
        self.db.refresh(diff_report)
        return diff_report

    def get_diff_report_by_id(self, report_id: uuid.UUID) -> DiffReport | None:
        """Get diff report by ID."""
        return self.db.query(DiffReport).filter(DiffReport.id == report_id).first()

    def get_diff_report_by_branch(self, branch_id: uuid.UUID) -> DiffReport | None:
        """Get diff report by branch ID."""
        return (
            self.db.query(DiffReport)
            .filter(DiffReport.branch_id == branch_id)
            .first()
        )

    def get_diff_reports_by_repo(
        self,
        repo_id: uuid.UUID,
        limit: int = 100,
        offset: int = 0,
    ) -> list[DiffReport]:
        """Get diff reports by repo.

        Args:
            repo_id: Repository ID
            limit: Query limit
            offset: Query offset

        Returns:
            List of DiffReport objects ordered by created_at desc
        """
        return (
            self.db.query(DiffReport)
            .filter(DiffReport.repo_id == repo_id)
            .order_by(DiffReport.created_at.desc())
            .offset(offset)
            .limit(limit)
            .all()
        )

    def delete_diff_report(self, report_id: uuid.UUID) -> bool:
        """Delete diff report by ID.

        Args:
            report_id: Report ID

        Returns:
            True if deleted, False if not found
        """
        report = self.get_diff_report_by_id(report_id)
        if not report:
            return False

        self.db.delete(report)
        self.db.commit()
        return True
