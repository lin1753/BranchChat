"""Snapshot generator prompt."""

from typing import Any

from pydantic import BaseModel, Field


class SessionSummary(BaseModel):
    """Session summary structure."""

    title: str = Field(..., description="会话标题（10字以内）")
    summary: str = Field(..., description="会话概括（50-100字）")


class RelationshipState(BaseModel):
    """Relationship state at end of session."""

    intimacy: str = Field(..., description="亲密程度描述（如：普通朋友、暧昧、亲密等）")
    initiative_balance: str = Field(..., description="沟通主动性比例（如：用户10%:好友90%）")
    tension: str = Field(..., description="关系张力（如：平稳、升温、降温、紧张）")
    reply_heat: str = Field(..., description="回复热度（如：冷淡、适中、热烈）")


class SnapshotData(BaseModel):
    """Complete snapshot data."""

    session_summary: SessionSummary
    relationship_state: RelationshipState
    persona_state: dict = Field(default_factory=dict, description="角色状态")
    shared_memory: dict = Field(default_factory=dict, description="共享记忆")
    unresolved_state: dict = Field(default_factory=dict, description="未解决状态")
    world_boundary: dict = Field(default_factory=dict, description="世界观/限制")
    evidence_refs: dict = Field(default_factory=dict, description="证据引用")


def get_snapshot_schema() -> dict[str, Any]:
    """Get JSON schema for snapshot generator output."""
    return {
        "type": "object",
        "required": [
            "session_summary",
            "relationship_state",
            "persona_state",
            "shared_memory",
            "unresolved_state",
            "world_boundary",
            "evidence_refs",
        ],
        "properties": {
            "session_summary": {
                "type": "object",
                "required": ["title", "summary"],
                "properties": {
                    "title": {"type": "string"},
                    "summary": {"type": "string"},
                },
            },
            "relationship_state": {
                "type": "object",
                "required": ["intimacy", "initiative_balance", "tension", "reply_heat"],
                "properties": {
                    "intimacy": {"type": "string"},
                    "initiative_balance": {"type": "string"},
                    "tension": {"type": "string"},
                    "reply_heat": {"type": "string"},
                    "intimacy_score": {"type": "number"},
                    "initiative_balance_score": {"type": "number"},
                    "tension_score": {"type": "number"},
                    "reply_heat_score": {"type": "number"},
                },
            },
            "persona_state": {"type": "object"},
            "shared_memory": {"type": "object"},
            "unresolved_state": {"type": "object"},
            "world_boundary": {"type": "object"},
            "evidence_refs": {"type": "object"},
        },
    }


SNAPSHOT_GENERATOR_PROMPT = """你是一个专业的对话关系分析助手。请分析以下聊天记录，生成一个结构化快照，记录当前的人物状态和关系状态。

## 会话上下文
会话时间：{timestamp_start} 至 {timestamp_end}
好友名称：{friend_name}

## 聊天记录
{messages}

## 输出要求
请生成JSON格式的快照，包含以下字段：

1. **session_summary**: 会话摘要
   - title: 会话标题（10字以内）
   - summary: 会话概括（50-100字）

2. **relationship_state**: 关系状态
   - intimacy: 亲密程度描述（如：普通朋友、暧昧、亲密等）
   - initiative_balance: 沟通主动性比例（如：用户10%:好友90%）
   - tension: 关系张力（如：平稳、升温、降温、紧张）
   - reply_heat: 回复热度（如：冷淡、适中、热烈）
   - 可选：给各项打分（0-100）

3. **persona_state**: 角色状态（可选）
   - 根据聊天内容推断好友的性格特点、说话风格等

4. **shared_memory**: 共享记忆（可选）
   - 双方共同经历或提及的重要事件

5. **unresolved_state**: 未解决状态（可选）
   - 会话中提到的未完成事项或待办

6. **world_boundary**: 世界观/限制（可选）
   - 双方沟通中的约束条件或背景设定

7. **evidence_refs**: 证据引用（可选）
   - 关键结论对应的聊天记录引用

输出格式要求：
```json
{
    "session_summary": {"title": "...", "summary": "..."},
    "relationship_state": {"intimacy": "...", "initiative_balance": "...", "tension": "...", "reply_heat": "..."},
    "persona_state": {},
    "shared_memory": {},
    "unresolved_state": {},
    "world_boundary": {},
    "evidence_refs": {}
}
```
"""


def build_snapshot_generator_prompt(
    messages: list[dict[str, Any]],
    timestamp_start: str,
    timestamp_end: str,
    friend_name: str,
) -> str:
    """Build prompt for snapshot generator.

    Args:
        messages: List of message dicts
        timestamp_start: Session start timestamp ISO format
        timestamp_end: Session end timestamp ISO format
        friend_name: Friend's name

    Returns:
        Formatted prompt string
    """
    # Build message context
    message_lines = []
    for msg in messages:
        sender = msg.get("sender_name", msg.get("sender_role", "unknown"))
        content = msg.get("content", "").strip()
        if content:
            message_lines.append(f"{sender}: {content}")

    message_text = "\n".join(message_lines)

    # Use manual replacement instead of .format() to avoid KeyError with { } in messages
    prompt = SNAPSHOT_GENERATOR_PROMPT
    prompt = prompt.replace("{timestamp_start}", timestamp_start)
    prompt = prompt.replace("{timestamp_end}", timestamp_end)
    prompt = prompt.replace("{friend_name}", friend_name)
    prompt = prompt.replace("{messages}", message_text)

    return prompt
