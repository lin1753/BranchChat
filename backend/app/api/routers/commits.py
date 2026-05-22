"""Commits API router."""

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas.commit import CommitMessageItem, CommitMessagesResponse
from app.schemas.common import SuccessResponse
from app.services.commit_service import CommitService
from app.services.topic_service import TopicService
from app.core.logging import logger

router = APIRouter(tags=["commits"])


class TopicItemResponse(CommitMessagesResponse):
    """Response with topics instead of flat messages."""
    pass


@router.get("/{commit_id}/messages")
def get_commit_messages(
    commit_id: uuid.UUID,
    group_by: str | None = Query(None, description="Group messages: 'topic' for LLM topic segmentation"),
    db: Session = Depends(get_db),
) -> dict:
    """Get messages belonging to a commit.

    If group_by=topic, messages are grouped into conversation topics using LLM.
    Otherwise returns flat message list.
    """
    commit_service = CommitService(db)
    commit = commit_service.get_commit_by_id(commit_id)
    if not commit:
        raise HTTPException(
            status_code=404,
            detail={"error": {"code": "not_found", "message": f"Commit {commit_id} not found"}}
        )

    raw_messages = commit_service.get_commit_messages(commit_id)

    if group_by == "topic":
        topic_service = TopicService(db)
        topics = topic_service.segment_commit_topics(commit_id)

        # Build response: topics with their messages
        topic_groups = []
        for t in topics:
            start_seq = t["start_seq"]
            end_seq = t["end_seq"]
            topic_msgs = [
                m for m in raw_messages
                if start_seq <= m.sequence_no <= end_seq
            ]
            topic_groups.append({
                "title": t["title"],
                "summary": t["summary"],
                "message_count": t["message_count"],
                "messages": [
                    CommitMessageItem(
                        id=m.id,
                        sender_role=m.sender_role,
                        sender_name=m.sender_name,
                        message_text=m.message_text,
                        message_type=m.message_type,
                        sent_at=m.sent_at,
                        sequence_no=m.sequence_no,
                    )
                    for m in topic_msgs
                ],
            })

        if not topic_groups:
            # Final fallback: all messages as single topic
            topic_groups.append({
                "title": "全部消息",
                "summary": f"共 {len(raw_messages)} 条消息",
                "message_count": len(raw_messages),
                "messages": [
                    CommitMessageItem(
                        id=m.id,
                        sender_role=m.sender_role,
                        sender_name=m.sender_name,
                        message_text=m.message_text,
                        message_type=m.message_type,
                        sent_at=m.sent_at,
                        sequence_no=m.sequence_no,
                    )
                    for m in raw_messages
                ],
            })

        return {
            "data": {
                "commit_id": commit_id,
                "group_by": "topic",
                "topics": topic_groups,
            }
        }

    # Flat mode (default)
    messages = [
        CommitMessageItem(
            id=m.id,
            sender_role=m.sender_role,
            sender_name=m.sender_name,
            message_text=m.message_text,
            message_type=m.message_type,
            sent_at=m.sent_at,
            sequence_no=m.sequence_no,
        )
        for m in raw_messages
    ]

    return {
        "data": CommitMessagesResponse(
            commit_id=commit_id,
            messages=messages,
        )
    }