"""Diff pipeline for generating diff reports after branch ends."""

import uuid

from sqlalchemy.orm import Session

from app.core.logging import logger
from app.prompts.diff_analyzer import (
    build_diff_analyzer_prompt,
    get_diff_analyzer_schema,
)
from app.services.branch_message_service import BranchMessageService
from app.services.diff_service import DiffService
from app.services.llm_provider import init_llm_provider
from app.services.snapshot_service import SnapshotService


class DiffPipeline:
    """Pipeline for generating diff reports after branch ends."""

    def __init__(self, db: Session):
        self.db = db
        self.diff_service = DiffService(db)
        self.snapshot_service = SnapshotService(db)
        self.branch_message_service = BranchMessageService(db)

    def run(
        self,
        repo_id: uuid.UUID,
        branch_id: uuid.UUID,
        base_snapshot_id: uuid.UUID,
    ) -> dict:
        """Generate diff report for a completed branch.

        Args:
            repo_id: Repository ID
            branch_id: Branch ID
            base_snapshot_id: Base snapshot ID

        Returns:
            Diff report result
        """
        logger.info(f"Starting diff generation for branch {branch_id}")

        # Get base snapshot
        base_snapshot = self.snapshot_service.get_snapshot_by_id(base_snapshot_id)
        if not base_snapshot:
            raise ValueError(f"Base snapshot {base_snapshot_id} not found")

        # Get branch messages
        messages = self.branch_message_service.get_messages_by_branch(
            branch_id, limit=1000
        )
        if not messages:
            raise ValueError(f"No messages found for branch {branch_id}")

        # Get main timeline messages after base point (optional)
        # For now, we don't have an easy way to get "main continuation"
        # In Phase 6 MVP, we focus on branch vs base comparison

        # Prepare message context
        branch_msg_context = [
            {
                "sender_role": m.sender_role,
                "message_text": m.message_text,
                "sequence_no": m.sequence_no,
            }
            for m in messages
        ]

        # Build prompt
        prompt = build_diff_analyzer_prompt(
            base_snapshot={
                "session_summary": base_snapshot.session_summary,
                "relationship_state": base_snapshot.relationship_state,
                "unresolved_state": base_snapshot.unresolved_state,
            },
            branch_messages=branch_msg_context,
        )

        # Call LLM
        try:
            llm = init_llm_provider()
            schema = get_diff_analyzer_schema()
            result = llm.json_completion(prompt, schema, temperature=0.4)

            # Extract fields
            report_summary = result.get("report_summary", "No summary available")
            trajectory_diff_raw = result.get("trajectory_diff", [])
            key_divergence_points = result.get("key_divergence_points", [])
            communication_biases = result.get("communication_biases", [])
            repair_suggestions = result.get("repair_suggestions", [])

            # Convert trajectory_diff list to dict
            trajectory_diff = {}
            for item in trajectory_diff_raw:
                if isinstance(item, dict):
                    dim = item.get("dimension")
                    if dim:
                        trajectory_diff[dim] = {
                            "main": item.get("main_value", "unknown"),
                            "branch": item.get("branch_value", "unknown"),
                            "change": item.get("change_direction", "stable"),
                        }

            # Create diff report
            diff_report = self.diff_service.create_diff_report(
                repo_id=repo_id,
                branch_id=branch_id,
                base_snapshot_id=base_snapshot_id,
                report_summary=report_summary,
                trajectory_diff=trajectory_diff,
                key_divergence_points=key_divergence_points,
                communication_biases=communication_biases,
                repair_suggestions=repair_suggestions,
                full_report=result,
            )

            logger.info(f"Created diff report: {diff_report.id}")

            return {
                "diff_report_id": diff_report.id,
                "summary": report_summary,
            }

        except Exception as e:
            logger.error(f"Failed to generate diff report: {e}")
            raise
