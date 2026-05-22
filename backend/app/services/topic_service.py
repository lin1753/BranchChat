"""Topic segmentation service — uses LLM to group commit messages into topics."""

import uuid

from sqlalchemy.orm import Session

from app.core.logging import logger
from app.prompts.topic_segmenter import build_topic_segmentation_prompt
from app.services.commit_service import CommitService
from app.services.llm_provider import LLMProvider, LLMProviderError


class TopicService:
    """Service for topic segmentation using LLM."""

    def __init__(self, db: Session):
        self.db = db
        self.commit_service = CommitService(db)
        self.llm = LLMProvider()

    def segment_commit_topics(self, commit_id: uuid.UUID) -> list[dict]:
        """Segment commit messages into topic groups using LLM.

        Args:
            commit_id: Commit ID

        Returns:
            List of topic dicts, each with title, summary, start_seq, end_seq.
            Falls back to single-topic (all messages) if LLM fails or returns empty.
        """
        raw_messages = self.commit_service.get_commit_messages(commit_id)
        if not raw_messages:
            return []

        # Build message context for LLM
        msg_dicts = [
            {
                "sequence_no": m.sequence_no,
                "sender_role": m.sender_role,
                "sender_name": m.sender_name or "",
                "message_text": m.message_text,
            }
            for m in raw_messages
        ]

        # Try LLM segmentation
        try:
            prompt = build_topic_segmentation_prompt(msg_dicts)
            from app.prompts.topic_segmenter import get_topic_segmentation_schema
            schema = get_topic_segmentation_schema()
            result = self.llm.json_completion(prompt, schema)
            topics = result.get("topics", [])
            if topics:
                # Validate and fill in message IDs for each topic
                validated = []
                for t in topics:
                    start_seq = t.get("start_seq", 0)
                    end_seq = t.get("end_seq", 0)
                    # Find messages in this sequence range
                    topic_msgs = [
                        m for m in raw_messages
                        if start_seq <= m.sequence_no <= end_seq
                    ]
                    if topic_msgs:
                        validated.append({
                            "title": t.get("title", ""),
                            "summary": t.get("summary", ""),
                            "start_seq": start_seq,
                            "end_seq": end_seq,
                            "message_count": len(topic_msgs),
                        })
                if validated:
                    logger.info(f"LLM segmented commit {commit_id} into {len(validated)} topics")
                    return validated
                logger.warning(
                    f"LLM returned {len(topics)} topics but none matched messages, "
                    f"falling back to single topic"
                )
        except (LLMProviderError, Exception) as e:
            logger.warning(f"Topic segmentation LLM failed: {e}, falling back to single topic")

        # Fallback: entire commit as one topic
        logger.info(f"Using fallback single-topic for commit {commit_id}")
        return [{
            "title": "全部消息",
            "summary": f"共 {len(raw_messages)} 条消息",
            "start_seq": raw_messages[0].sequence_no,
            "end_seq": raw_messages[-1].sequence_no,
            "message_count": len(raw_messages),
        }]