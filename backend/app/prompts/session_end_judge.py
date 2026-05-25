"""Session end judge prompt."""

from typing import Any

from pydantic import BaseModel, Field

from app.utils.context_utils import estimate_tokens, truncate_message_text


class SessionEndJudgeResult(BaseModel):
    """Result of session end judgment."""

    ending_type: str = Field(
        ..., pattern="natural_end|weak_end|unfinished_interrupt"
    )
    reason: str = Field(..., description="简要解释判断理由")
    title: str = Field(..., description="为这个会话生成一个简短的标题（3-10个字）")
    summary: str = Field(..., description="会话内容的简要摘要（30-50字）")


def get_session_end_judge_schema() -> dict[str, Any]:
    """Get JSON schema for session end judge output."""
    return {
        "type": "object",
        "required": ["ending_type", "reason", "title", "summary"],
        "properties": {
            "ending_type": {
                "type": "string",
                "enum": ["natural_end", "weak_end", "unfinished_interrupt"],
            },
            "reason": {"type": "string"},
            "title": {"type": "string"},
            "summary": {"type": "string"},
        },
    }


SESSION_END_JUDGE_PROMPT = """你是一个专业的对话分析助手。请分析以下聊天记录，判断这个会话是否自然结束。

## 会话消息
{messages}

## 分析维度
1. 时间间隔：最后一条消息到现在的时间
2. 结束语迹象：是否有明确的告别词语
3. 话题状态：话题是否完整闭环
4. 结构性信号：是否有未完成的问题或话题

## 输出要求
请按以下 JSON 格式输出你的判断：
```json
{
    "ending_type": "natural_end|weak_end|unfinished_interrupt",
    "reason": "简要解释判断理由",
    "title": "为这个会话生成一个简短的标题（3-10个字）",
    "summary": "会话内容的简要摘要（30-50字）"
}
```

ending_type 定义：
- natural_end: 会话自然结束，有明确的告别或话题完成
- weak_end: 弱结束，话题逐渐淡化但没有明确告别
- unfinished_interrupt: 未完成中断，有未完成的话题或问题
"""


def build_session_end_judge_prompt(
    messages: list[dict[str, Any]],
    time_gap_minutes: int | None = None,
    gap_threshold: int = 30,
) -> str:
    """Build prompt for session end judge.

    Args:
        messages: List of message dicts with content, sender, timestamp
        time_gap_minutes: Minutes since last message
        gap_threshold: Threshold for considering long gap

    Returns:
        Formatted prompt string
    """
    # Build message context with token budget
    from app.utils.context_utils import SESSION_JUDGE_MAX_CONTEXT_TOKENS

    message_lines = []
    tokens_used = 0
    for msg in messages:
        sender = msg.get("sender_name", msg.get("sender_role", "unknown"))
        content = msg.get("content", "").strip()
        if not content:
            continue
        content = truncate_message_text(content, max_chars=300)
        line = f"{sender}: {content}"
        line_tokens = estimate_tokens(line)
        if tokens_used + line_tokens > SESSION_JUDGE_MAX_CONTEXT_TOKENS:
            message_lines.append("…（剩余消息因上下文限制已省略）")
            break
        message_lines.append(line)
        tokens_used += line_tokens

    message_text = "\n".join(message_lines) if message_lines else "（无消息）"

    # Add time gap context
    time_info = ""
    if time_gap_minutes is not None:
        if time_gap_minutes > gap_threshold:
            time_info = f"\n[时间间隔: {time_gap_minutes}分钟，超过{gap_threshold}分钟阈值]"
        else:
            time_info = f"\n[时间间隔: {time_gap_minutes}分钟]"

    return SESSION_END_JUDGE_PROMPT.replace(
        "{messages}", message_text + time_info,
    )
