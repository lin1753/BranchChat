"""Topic segmentation prompt — splits commit messages into topic groups."""

from typing import Any

from pydantic import BaseModel, Field


class TopicItem(BaseModel):
    """A single topic extracted from messages."""

    title: str = Field(..., description="话题简短标题（3-10字）")
    summary: str = Field(..., description="话题内容摘要（20-50字）")
    start_seq: int = Field(..., description="该话题的第一条消息 sequence_no")
    end_seq: int = Field(..., description="该话题的最后一条消息 sequence_no")


class TopicSegmentationResult(BaseModel):
    """Result of topic segmentation."""

    topics: list[TopicItem] = Field(..., description="识别出的话题列表")


def get_topic_segmentation_schema() -> dict[str, Any]:
    """Get JSON schema for topic segmentation output."""
    return {
        "type": "object",
        "required": ["topics"],
        "properties": {
            "topics": {
                "type": "array",
                "items": {
                    "type": "object",
                    "required": ["title", "summary", "start_seq", "end_seq"],
                    "properties": {
                        "title": {"type": "string"},
                        "summary": {"type": "string"},
                        "start_seq": {"type": "integer"},
                        "end_seq": {"type": "integer"},
                    },
                },
            }
        },
    }


TOPIC_SEGMENTATION_PROMPT = """你是一个专业的对话分析助手。请将以下聊天记录按话题切分成不同的话题组。

## 消息列表
{messages}

## 切分原则
1. 话题切换时（从一个主题转入另一个主题）应该创建新的话题组
2. 同一个话题的延续对话应该归入同一组
3. 每个话题组至少包含 1 条消息
4. 如果多条消息在回应同一件事、同一情绪或同一问题，它们属于同一话题
5. topic 数量不超过 8 个，尽量控制在 3-6 个
6. 注意对话的上下文关系，不要机械按条数切分

## start_seq / end_seq
- start_seq: 该话题第一条消息的 `[序号]`
- end_seq: 该话题最后一条消息的 `[序号]`

## 输出格式
请严格按照以下 JSON 格式输出：
```json
{{
    "topics": [
        {{
            "title": "话题简短标题",
            "summary": "该话题讲了什么（20-50字）",
            "start_seq": 1,
            "end_seq": 5
        }}
    ]
}}
```"""


def build_topic_segmentation_prompt(messages: list[dict[str, Any]]) -> str:
    """Build prompt for topic segmentation.

    Args:
        messages: List of message dicts with sequence_no, sender_role, sender_name, message_text

    Returns:
        Formatted prompt string
    """
    lines: list[str] = []
    for m in messages:
        seq = m.get("sequence_no", "?")
        role = "我" if m.get("sender_role") == "user" else "对方"
        name = m.get("sender_name", "")
        label = name if name and role == "对方" else role
        text = m.get("message_text", "")
        lines.append(f"[{seq}] {label}: {text}")

    messages_text = "\n".join(lines)

    return TOPIC_SEGMENTATION_PROMPT.format(messages=messages_text)