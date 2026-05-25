"""Branch reply pipeline."""

import json
import uuid
from datetime import datetime
from typing import Generator

from sqlalchemy.orm import Session

from app.core.exceptions import AppException
from app.core.logging import logger
from app.models.branch import Branch
from app.models.snapshot import Snapshot
from app.pipelines.diff_pipeline import DiffPipeline
from app.prompts.branch_end_judge import (
    build_branch_end_judge_prompt,
    get_branch_end_judge_schema,
)
from app.prompts.branch_reply import (
    BranchReplyResult,
    build_branch_reply_prompt,
    get_branch_reply_schema,
)
from app.services.branch_message_service import BranchMessageService
from app.services.branch_service import BranchService
from app.services.llm_provider import init_llm_provider
from app.services.memory_service import MemoryService
from app.services.snapshot_service import SnapshotService


class BranchReplyPipeline:
    """Pipeline for handling branch message sending and reply generation."""

    # Configuration for dynamic branch end detection
    MIN_MESSAGES_BEFORE_JUDGE = 12  # 6 rounds minimum
    SOFT_MAX_MESSAGES = 20  # Soft limit, can extend
    ABSOLUTE_MAX_MESSAGES = 40  # Hard limit
    EXTENSION_ALLOWED = True  # Allow LLM to suggest extensions

    def __init__(self, db: Session):
        self.db = db
        self.branch_service = BranchService(db)
        self.branch_message_service = BranchMessageService(db)
        self.snapshot_service = SnapshotService(db)
        self.memory_service = MemoryService(db)

    def send_message(
        self,
        branch_id: uuid.UUID,
        user_message: str,
    ) -> dict:
        """Send a message to branch and generate agent reply.

        Args:
            branch_id: Branch ID
            user_message: User's message text

        Returns:
            Result dict with user_message, agent_message, branch_state

        Raises:
            AppException: If branch not found, ended, or LLM fails
        """
        # 1. Validate branch exists and is active
        branch = self.branch_service.get_branch_by_id(branch_id)
        if not branch:
            raise AppException("not_found", f"Branch {branch_id} not found")

        if branch.status != "active":
            raise AppException("conflict", "Branch has already ended")

        # 2. Get base snapshot data
        snapshot = self.snapshot_service.get_snapshot_by_id(branch.base_snapshot_id)
        if not snapshot:
            raise AppException("not_found", f"Base snapshot {branch.base_snapshot_id} not found")

        # 3. Get current message count for auto-end check
        message_count = self.branch_message_service.get_message_count(branch_id)

        # 4. Save user message
        user_msg_obj = self.branch_message_service.create_message(
            branch_id=branch_id,
            sender_role="user",
            message_text=user_message,
        )

        # 5. Get branch history for context (last 10 messages)
        branch_messages = self.branch_message_service.get_latest_messages(branch_id, limit=10)
        branch_messages.reverse()  # Oldest first

        # 6. Build message context
        msg_context = [
            {
                "sender_role": m.sender_role,
                "message_text": m.message_text,
                "sequence_no": m.sequence_no,
            }
            for m in branch_messages
        ]

        # 6a. Retrieve relevant memory chunks for context
        relevant_memories = self._retrieve_memories(
            repo_id=branch.repo_id,
            user_message=user_message,
            top_k=5,
        )

        # 7. Generate reply via LLM
        try:
            llm = init_llm_provider()

            prompt = build_branch_reply_prompt(
                session_title=snapshot.session_summary.get("title", "对话"),
                friend_name=branch.repo.friend_name if hasattr(branch, 'repo') else "好友",
                timestamp_start=snapshot.timestamp_start.isoformat(),
                timestamp_end=snapshot.timestamp_end.isoformat(),
                persona_state=snapshot.persona_state,
                relationship_state=snapshot.relationship_state,
                shared_memory=snapshot.shared_memory,
                unresolved_state=snapshot.unresolved_state,
                world_boundary=snapshot.world_boundary,
                branch_messages=msg_context,
                user_message=user_message,
                relevant_memories=relevant_memories,
            )

            schema = get_branch_reply_schema()
            result = llm.branch_chat(prompt, schema, temperature=0.7)

            replies = result.get("replies", [])
            if not replies:
                replies = ["..."]
            should_end = result.get("should_end", False)
            ending_reason = result.get("ending_reason")
            ending_summary = result.get("ending_summary")

        except Exception as e:
            logger.error(f"Failed to generate branch reply: {e}")
            # Use fallback reply
            replies = ["（沉默）"]
            should_end = False
            ending_reason = None
            ending_summary = None

        # 8. Save agent messages (multiple replies)
        agent_msg_objects = []
        for reply_text in replies:
            agent_msg_obj = self.branch_message_service.create_message(
                branch_id=branch_id,
                sender_role="agent",
                message_text=reply_text,
            )
            agent_msg_objects.append(agent_msg_obj)

        # Use the last message as the primary response for return
        agent_msg_obj = agent_msg_objects[-1] if agent_msg_objects else None

        # 9. Check if should end (LLM decision + message count guard)
        total_messages = message_count + 2  # + user + agent
        diff_report_id = None
        hard_end = total_messages >= self.ABSOLUTE_MAX_MESSAGES

        if (should_end and total_messages >= self.MIN_MESSAGES_BEFORE_JUDGE) or hard_end:
            # Only trust LLM end decision after minimum rounds of conversation,
            # unless absolute hard limit reached
            if hard_end and not should_end:
                ending_reason = "message_limit"
                ending_summary = f"达到绝对消息数量限制 ({self.ABSOLUTE_MAX_MESSAGES}条)"

            # End the branch
            self.branch_service.end_branch(
                branch_id=branch_id,
                ending_reason=ending_reason or "unknown",
                ending_summary=ending_summary or "对话结束",
            )

            # Generate diff report
            try:
                logger.info(f"Starting diff report generation for branch {branch_id}")
                diff_pipeline = DiffPipeline(self.db)
                diff_result = diff_pipeline.run(
                    repo_id=branch.repo_id,
                    branch_id=branch_id,
                    base_snapshot_id=branch.base_snapshot_id,
                )
                diff_report_id = diff_result.get("diff_report_id")
                logger.info(f"Generated diff report {diff_report_id} for branch {branch_id}")
            except Exception as e:
                logger.error(f"Failed to generate diff report for branch {branch_id}: {e}")
                import traceback
                logger.error(f"Traceback: {traceback.format_exc()}")

            branch_state = {
                "status": "ended",
                "ended": True,
                "ending_reason": ending_reason,
                "ending_summary": ending_summary,
                "diff_report_id": str(diff_report_id) if diff_report_id else None,
            }
        else:
            branch_state = {
                "status": "active",
                "ended": False,
            }

        logger.info(f"Branch {branch_id}: processed message pair (total: {total_messages})")

        return {
            "branch_id": branch_id,
            "user_message": user_msg_obj,
            "agent_message": agent_msg_obj,
            "branch_state": branch_state,
        }

    def stream_send_message(
        self,
        branch_id: uuid.UUID,
        user_message: str,
    ) -> Generator[str, None, None]:
        """Stream branch reply as SSE events.

        Validates branch, saves user message, then streams LLM reply tokens.
        Yields SSE-formatted event strings (data: ...\\n\\n).

        Event types:
        - chunk: Partial text from LLM stream
        - reply_complete: A single reply message is complete (with full text)
        - branch_state: Branch state change (ended/active)
        - done: All processing finished
        - error: Error occurred

        Args:
            branch_id: Branch ID
            user_message: User's message text

        Yields:
            SSE event strings
        """
        def _sse(event_type: str, data: dict) -> str:
            payload = json.dumps({"type": event_type, **data}, ensure_ascii=False)
            return f"data: {payload}\n\n"

        # 1. Validate branch
        branch = self.branch_service.get_branch_by_id(branch_id)
        if not branch:
            yield _sse("error", {"code": "not_found", "message": f"Branch {branch_id} not found"})
            yield _sse("done", {})
            return

        if branch.status != "active":
            yield _sse("error", {"code": "conflict", "message": "Branch has already ended"})
            yield _sse("done", {})
            return

        # 2. Get base snapshot
        snapshot = self.snapshot_service.get_snapshot_by_id(branch.base_snapshot_id)
        if not snapshot:
            yield _sse("error", {"code": "not_found", "message": f"Base snapshot not found"})
            yield _sse("done", {})
            return

        # 3. Get message count
        message_count = self.branch_message_service.get_message_count(branch_id)

        # 4. Save user message
        user_msg_obj = self.branch_message_service.create_message(
            branch_id=branch_id,
            sender_role="user",
            message_text=user_message,
        )
        yield _sse("user_message", {
            "id": str(user_msg_obj.id),
            "sender_role": user_msg_obj.sender_role,
            "message_text": user_msg_obj.message_text,
            "sequence_no": user_msg_obj.sequence_no,
            "sent_at": user_msg_obj.sent_at.isoformat() if user_msg_obj.sent_at else None,
        })

        # 5. Build context (same as send_message)
        branch_messages = self.branch_message_service.get_latest_messages(branch_id, limit=10)
        branch_messages.reverse()

        msg_context = [
            {
                "sender_role": m.sender_role,
                "message_text": m.message_text,
                "sequence_no": m.sequence_no,
            }
            for m in branch_messages
        ]

        # 5a. Retrieve relevant memory chunks
        relevant_memories = self._retrieve_memories(
            repo_id=branch.repo_id,
            user_message=user_message,
            top_k=5,
        )

        # 6. Build prompt
        prompt = build_branch_reply_prompt(
            session_title=snapshot.session_summary.get("title", "对话"),
            friend_name=branch.repo.friend_name if hasattr(branch, 'repo') else "好友",
            timestamp_start=snapshot.timestamp_start.isoformat(),
            timestamp_end=snapshot.timestamp_end.isoformat(),
            persona_state=snapshot.persona_state,
            relationship_state=snapshot.relationship_state,
            shared_memory=snapshot.shared_memory,
            unresolved_state=snapshot.unresolved_state,
            world_boundary=snapshot.world_boundary,
            branch_messages=msg_context,
            user_message=user_message,
            relevant_memories=relevant_memories,
        )

        schema = get_branch_reply_schema()

        # 7. Stream LLM response
        full_text = ""
        llm = None
        try:
            llm = init_llm_provider()
            for chunk in llm.stream_branch_chat(prompt, schema, temperature=0.7):
                full_text += chunk
                yield _sse("chunk", {"text": chunk})
        except Exception as e:
            logger.error(f"Stream branch reply failed: {e}")
            try:
                llm = init_llm_provider()
                result = llm.branch_chat(prompt, schema, temperature=0.7)
                full_text = json.dumps(result, ensure_ascii=False)
                yield _sse("chunk", {"text": full_text})
            except Exception as e2:
                logger.error(f"Fallback branch reply also failed: {e2}")
                full_text = json.dumps({
                    "replies": ["（沉默）"],
                    "should_end": False,
                }, ensure_ascii=False)

        # 8. Parse accumulated JSON
        try:
            if llm and hasattr(llm, '_clean_json_response'):
                content = llm._clean_json_response(full_text)
            else:
                content = full_text
            result = json.loads(content)
        except json.JSONDecodeError:
            logger.error(f"Failed to parse streamed JSON: {full_text[:200]}")
            result = {"replies": ["（沉默）"], "should_end": False}

        replies = result.get("replies", [])
        if not replies:
            replies = ["..."]
        should_end = result.get("should_end", False)
        ending_reason = result.get("ending_reason")
        ending_summary = result.get("ending_summary")

        # 9. Save agent messages
        agent_msg_objects = []
        for reply_text in replies:
            agent_msg_obj = self.branch_message_service.create_message(
                branch_id=branch_id,
                sender_role="agent",
                message_text=reply_text,
            )
            agent_msg_objects.append(agent_msg_obj)

        # Emit reply_complete events with saved message data
        for i, (reply_text, msg_obj) in enumerate(zip(replies, agent_msg_objects)):
            yield _sse("reply_complete", {
                "index": i,
                "id": str(msg_obj.id),
                "sender_role": msg_obj.sender_role,
                "message_text": msg_obj.message_text,
                "sequence_no": msg_obj.sequence_no,
                "sent_at": msg_obj.sent_at.isoformat() if msg_obj.sent_at else None,
            })

        # 10. Check branch end
        total_messages = message_count + 2
        diff_report_id = None
        if should_end or total_messages >= self.SOFT_MAX_MESSAGES:
            if not should_end:
                ending_reason = "message_limit"
                ending_summary = f"达到消息数量限制 ({self.SOFT_MAX_MESSAGES}条)"

            self.branch_service.end_branch(
                branch_id=branch_id,
                ending_reason=ending_reason or "unknown",
                ending_summary=ending_summary or "对话结束",
            )

            try:
                diff_pipeline = DiffPipeline(self.db)
                diff_result = diff_pipeline.run(
                    repo_id=branch.repo_id,
                    branch_id=branch_id,
                    base_snapshot_id=branch.base_snapshot_id,
                )
                diff_report_id = diff_result.get("diff_report_id")
            except Exception as e:
                logger.error(f"Failed to generate diff report for branch {branch_id}: {e}")

            yield _sse("branch_state", {
                "status": "ended",
                "ended": True,
                "ending_reason": ending_reason,
                "ending_summary": ending_summary,
                "diff_report_id": str(diff_report_id) if diff_report_id else None,
            })
        else:
            yield _sse("branch_state", {
                "status": "active",
                "ended": False,
            })

        yield _sse("done", {})

    def get_messages(self, branch_id: uuid.UUID, limit: int = 100, offset: int = 0) -> dict:
        """Get messages for a branch.

        Args:
            branch_id: Branch ID
            limit: Message limit
            offset: Message offset

        Returns:
            Dict with branch_id and messages list
        """
        branch = self.branch_service.get_branch_by_id(branch_id)
        if not branch:
            raise AppException("not_found", f"Branch {branch_id} not found")

        messages = self.branch_message_service.get_messages_by_branch(
            branch_id=branch_id,
            limit=limit,
            offset=offset,
        )

        return {
            "branch_id": branch_id,
            "messages": messages,
        }

    def _retrieve_memories(
        self,
        repo_id: uuid.UUID,
        user_message: str,
        top_k: int = 5,
    ) -> list[dict]:
        """Retrieve relevant memory chunks for the current conversation context.

        Uses cheap text matching first (no embedding cost). If embedding
        service is configured and available, falls back to it for better results.

        Args:
            repo_id: Repository ID
            user_message: Current user message to use as query
            top_k: Number of top results to return

        Returns:
            List of memory dicts with content
        """
        try:
            results = self.memory_service.search_by_text_cheap(
                repo_id=repo_id,
                query=user_message,
                top_k=top_k,
            )
            if results:
                return results
        except Exception:
            pass

        return []

