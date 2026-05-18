"""Snapshot pipeline."""

import uuid
from datetime import datetime

from sqlalchemy.orm import Session

from app.core.logging import logger
from app.models.commit import Commit
from app.prompts.snapshot_generator import (
    build_snapshot_generator_prompt,
    get_snapshot_schema,
)
from app.services.commit_service import CommitService
from app.services.llm_provider import LLMProvider, init_llm_provider
from app.services.raw_message_service import RawMessageService
from app.services.snapshot_service import SnapshotService


class SnapshotPipeline:
    """Pipeline for generating snapshots from commits."""

    def __init__(self, db: Session):
        self.db = db
        self.commit_service = CommitService(db)
        self.raw_message_service = RawMessageService(db)
        self.snapshot_service = SnapshotService(db)

    def run(
        self,
        repo_id: uuid.UUID,
        branch_name: str = "main",
    ) -> dict:
        """Run snapshot pipeline for all unprocessed commits.

        Args:
            repo_id: Repository ID
            branch_name: Branch name (default 'main')

        Returns:
            Snapshot generation result
        """
        logger.info(f"Starting snapshot generation for repo {repo_id}")

        # Get all commits for repo/branch that don't have snapshots
        commits = self.commit_service.get_commits_by_repo(repo_id, branch_name)
        if not commits:
            logger.warning(f"No commits found for repo {repo_id}")
            return {"snapshot_count": 0}

        # Check which commits need snapshots
        commits_to_process = []
        for commit in commits:
            existing = self.snapshot_service.get_snapshot_by_commit(commit.id)
            if not existing:
                commits_to_process.append(commit)

        if not commits_to_process:
            logger.info(f"All commits already have snapshots")
            return {"snapshot_count": 0}

        logger.info(f"Generating snapshots for {len(commits_to_process)} commits")

        # Generate snapshots
        snapshot_count = 0
        for commit in commits_to_process:
            try:
                self._generate_snapshot_for_commit(repo_id, commit, branch_name)
                snapshot_count += 1
            except Exception as e:
                logger.error(f"Failed to generate snapshot for commit {commit.id}: {e}")
                continue

        logger.info(f"Created {snapshot_count} snapshots for repo {repo_id}")

        return {"snapshot_count": snapshot_count}

    def _generate_snapshot_for_commit(
        self,
        repo_id: uuid.UUID,
        commit: Commit,
        branch_name: str = "main",
    ) -> None:
        """Generate snapshot for a single commit.

        Args:
            repo_id: Repository ID
            commit: Commit object
            branch_name: Branch name
        """
        # Get messages in commit
        messages = self.raw_message_service.get_messages_by_repo(
            repo_id=repo_id,
            limit=1000,  # Large enough to get all
        )

        # Filter to commit's message range by timestamp
        commit_messages = [
            m for m in messages
            if commit.timestamp_start <= m.sent_at <= commit.timestamp_end
        ]

        if not commit_messages:
            logger.warning(f"No messages found for commit {commit.id}")
            return

        # Prepare message context
        msg_context = [
            {
                "sender_name": m.sender_name,
                "sender_role": m.sender_role,
                "content": m.message_text,
                "sent_at": m.sent_at.isoformat(),
            }
            for m in commit_messages
        ]

        # Build prompt
        prompt = build_snapshot_generator_prompt(
            messages=msg_context,
            timestamp_start=commit.timestamp_start.isoformat(),
            timestamp_end=commit.timestamp_end.isoformat(),
            friend_name=commit.repo.friend_name if hasattr(commit, 'repo') else "Friend",
        )

        # Call LLM
        try:
            llm = init_llm_provider()

            schema = get_snapshot_schema()
            result = llm.json_completion(prompt, schema, temperature=0.5)

        except Exception as e:
            logger.error(f"Failed to generate LLM output for commit {commit.id}: {e}")
            # Use fallback defaults
            logger.warning(f"Using fallback snapshot for commit {commit.id}")
            result = {
                "session_summary": {
                    "title": commit.title or f"会话 {commit.commit_index}",
                    "summary": commit.summary or f"{len(commit_messages)} 条消息",
                },
                "relationship_state": {
                    "intimacy": "未知",
                    "initiative_balance": "5:5",
                    "tension": "平稳",
                    "reply_heat": "适中",
                },
                "persona_state": {},
                "shared_memory": {},
                "unresolved_state": {},
                "world_boundary": {"forbidden_future_access": True},
                "evidence_refs": {},
            }

        # Extract fields with defaults
        session_summary = result.get("session_summary", {
            "title": commit.title or f"会话 {commit.commit_index}",
            "summary": commit.summary or "无摘要",
        })
        relationship_state = result.get("relationship_state", {
            "intimacy": "未知",
            "initiative_balance": "5:5",
            "tension": "平稳",
            "reply_heat": "适中",
        })

        # Create snapshot (now outside try-except so it always runs)
        self.snapshot_service.create_snapshot(
            repo_id=repo_id,
            commit_id=commit.id,
            branch_name=branch_name,
            timestamp_start=commit.timestamp_start,
            timestamp_end=commit.timestamp_end,
            session_summary=session_summary,
            relationship_state=relationship_state,
            persona_state=result.get("persona_state", {}),
            shared_memory=result.get("shared_memory", {}),
            unresolved_state=result.get("unresolved_state", {}),
            world_boundary=result.get("world_boundary", {}),
            evidence_refs=result.get("evidence_refs", {}),
        )
