"""Segmentation pipeline."""

import uuid
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.core.logging import logger
from app.models.raw_message import RawMessage
from app.prompts.session_end_judge import (
    build_session_end_judge_prompt,
    get_session_end_judge_schema,
)
from app.services.commit_service import CommitService
from app.services.llm_provider import LLMProvider, init_llm_provider
from app.services.raw_message_service import RawMessageService


class SegmentationPipeline:
    """Pipeline for segmenting raw messages into commits."""

    def __init__(self, db: Session):
        self.db = db
        self.raw_message_service = RawMessageService(db)
        self.commit_service = CommitService(db)

    def run(
        self,
        repo_id: uuid.UUID,
        gap_threshold_minutes: int = 30,
        max_messages_per_commit: int = 100,
    ) -> dict:
        """Run segmentation pipeline on raw messages.

        Args:
            repo_id: Repository ID
            gap_threshold_minutes: Time gap threshold for session boundary
            max_messages_per_commit: Maximum messages per commit

        Returns:
            Segmentation result with commit count
        """
        logger.info(f"Starting segmentation for repo {repo_id}")

        # Get all raw messages for repo
        messages = self.raw_message_service.get_messages_by_repo(repo_id)
        if not messages:
            logger.warning(f"No messages found for repo {repo_id}")
            return {"commit_count": 0}

        logger.info(f"Found {len(messages)} messages to segment")

        # Detect commit boundaries
        commit_boundaries = self._detect_commit_boundaries(
            messages,
            gap_threshold_minutes=gap_threshold_minutes,
            max_messages_per_commit=max_messages_per_commit,
        )

        # Create commits
        commit_count = self._create_commits(repo_id, messages, commit_boundaries)

        logger.info(f"Created {commit_count} commits for repo {repo_id}")

        return {"commit_count": commit_count}

    def _detect_commit_boundaries(
        self,
        messages: list[RawMessage],
        gap_threshold_minutes: int = 30,
        max_messages_per_commit: int = 100,
    ) -> list[tuple[int, int]]:
        """Detect commit boundaries based on time gaps.

        Args:
            messages: List of RawMessage objects
            gap_threshold_minutes: Time gap threshold
            max_messages_per_commit: Max messages per commit

        Returns:
            List of (start_idx, end_idx) tuples
        """
        if not messages:
            return []

        boundaries = []
        start_idx = 0

        for i in range(len(messages) - 1):
            current_msg = messages[i]
            next_msg = messages[i + 1]

            # Check time gap
            time_diff = next_msg.sent_at - current_msg.sent_at
            gap_minutes = time_diff.total_seconds() / 60

            # Check if commit should end here
            messages_in_commit = i - start_idx + 1

            if gap_minutes >= gap_threshold_minutes:
                # Time gap boundary
                boundaries.append((start_idx, i))
                start_idx = i + 1
            elif messages_in_commit >= max_messages_per_commit:
                # Max messages boundary
                boundaries.append((start_idx, i))
                start_idx = i + 1

        # Create final commit if there are remaining messages
        if start_idx < len(messages):
            boundaries.append((start_idx, len(messages) - 1))

        return boundaries

    def _create_commits(
        self,
        repo_id: uuid.UUID,
        messages: list[RawMessage],
        boundaries: list[tuple[int, int]],
    ) -> int:
        """Create commits from boundaries.

        Args:
            repo_id: Repository ID
            messages: List of RawMessage objects
            boundaries: List of (start_idx, end_idx) tuples

        Returns:
            Number of commits created
        """
        if not boundaries:
            return 0

        parent_commit_id: uuid.UUID | None = None
        commit_count = 0

        for boundary in boundaries:
            start_idx, end_idx = boundary
            start_msg = messages[start_idx]
            end_msg = messages[end_idx]

            # Prepare message context for LLM
            msg_context = [
                {
                    "sender_name": m.sender_name,
                    "sender_role": m.sender_role,
                    "content": m.message_text,
                    "sent_at": m.sent_at.isoformat(),
                }
                for m in messages[start_idx : end_idx + 1]
            ]

            # Calculate time gap to next message (if any)
            time_gap: int | None = None
            if end_idx < len(messages) - 1:
                next_msg = messages[end_idx + 1]
                time_diff = next_msg.sent_at - end_msg.sent_at
                time_gap = int(time_diff.total_seconds() / 60)

            # Build prompt and call LLM
            try:
                llm = init_llm_provider()

                prompt = build_session_end_judge_prompt(
                    msg_context,
                    time_gap_minutes=time_gap,
                    gap_threshold=30,
                )
                schema = get_session_end_judge_schema()
                result = llm.json_completion(prompt, schema, temperature=0.3)

                title = result.get("title", f"会话 {commit_count + 1}")
                summary = result.get("summary", "")
                ending_type = result.get("ending_type", "weak_end")

            except Exception as e:
                logger.warning(f"LLM session end judge failed: {e}, using defaults")
                # Use defaults if LLM fails
                title = f"会话 {commit_count + 1}"
                summary = f"{len(msg_context)} 条消息"
                ending_type = "weak_end"

            # Create commit
            commit = self.commit_service.create_commit(
                repo_id=repo_id,
                branch_name="main",
                commit_index=commit_count,
                start_message_id=start_msg.id,
                end_message_id=end_msg.id,
                timestamp_start=start_msg.sent_at,
                timestamp_end=end_msg.sent_at,
                ending_type=ending_type,
                title=title,
                summary=summary,
                parent_commit_id=parent_commit_id,
                meta={"message_count": end_idx - start_idx + 1},
            )

            parent_commit_id = commit.id
            commit_count += 1

        return commit_count
