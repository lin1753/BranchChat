"""Context window management utilities.

Token estimation and message truncation helpers for managing LLM context windows.
Uses character-based heuristics (no external deps).
"""

# Approximate token limits (leave room for prompt template and response)
DEFAULT_MAX_CONTEXT_TOKENS = 6000
BRANCH_REPLY_MAX_CONTEXT_TOKENS = 4000
SNAPSHOT_MAX_CONTEXT_TOKENS = 6000
SESSION_JUDGE_MAX_CONTEXT_TOKENS = 5000
TOPIC_SEGMENT_MAX_CONTEXT_TOKENS = 5000


def estimate_tokens(text: str) -> int:
    """Estimate token count for a text string.

    Uses character-based heuristic: CJK chars ~= 1.5 chars/token,
    other chars ~= 4 chars/token. Good enough for budget management.

    Args:
        text: Text to estimate tokens for

    Returns:
        Estimated token count
    """
    cjk_count = sum(1 for c in text if '一' <= c <= '鿿' or '　' <= c <= '〿')
    other_count = len(text) - cjk_count
    return int(cjk_count / 1.5 + other_count / 4)


def truncate_message_text(text: str, max_chars: int = 300) -> str:
    """Truncate a single message to a maximum character length.

    Preserves the beginning and end of long messages to keep context.

    Args:
        text: Message text to truncate
        max_chars: Maximum characters to keep

    Returns:
        Truncated text with ellipsis marker if truncated
    """
    if len(text) <= max_chars:
        return text
    # Keep first 60% and last 20% of max_chars
    head_len = int(max_chars * 0.6)
    tail_len = int(max_chars * 0.2)
    return text[:head_len] + "…[截断]…" + text[-tail_len:]


def build_message_context(
    messages: list[dict],
    max_tokens: int = BRANCH_REPLY_MAX_CONTEXT_TOKENS,
    role_labels: dict[str, str] | None = None,
) -> str:
    """Build message context string with token budget management.

    Messages are included from newest to oldest until the token budget
    is exhausted. The final list is reversed back to chronological order.

    Args:
        messages: List of message dicts with sender_role and message_text
        max_tokens: Maximum tokens for the context string
        role_labels: Optional mapping from sender_role to display label

    Returns:
        Formatted message context string, chronologically ordered
    """
    if role_labels is None:
        role_labels = {"user": "用户", "agent": "好友"}

    lines = []
    tokens_used = 0

    # Process newest first to fit within budget
    for msg in reversed(messages):
        role = role_labels.get(msg.get("sender_role", ""), msg.get("sender_role", "unknown"))
        content = (msg.get("message_text") or "").strip()
        if not content:
            continue

        content = truncate_message_text(content, max_chars=300)
        line = f"{role}: {content}"
        line_tokens = estimate_tokens(line)

        if tokens_used + line_tokens > max_tokens:
            if lines:
                # Add truncation indicator
                lines.append("…（更早的消息已省略）")
            break

        lines.append(line)
        tokens_used += line_tokens

    # Reverse back to chronological order
    lines.reverse()

    if not lines:
        return "（无历史消息）"

    return "\n".join(lines)


def build_message_context_with_seq(
    messages: list[dict],
    max_tokens: int = SNAPSHOT_MAX_CONTEXT_TOKENS,
) -> str:
    """Build message context with sequence numbers for snapshot/topic prompts.

    Args:
        messages: List of message dicts with sequence_no, sender_role, message_text
        max_tokens: Maximum tokens for the context string

    Returns:
        Formatted message context string
    """
    lines = []
    tokens_used = 0

    for msg in messages:
        seq = msg.get("sequence_no", "?")
        role = "我" if msg.get("sender_role") == "user" else "对方"
        name = msg.get("sender_name", "")
        label = name if name and role == "对方" else role
        content = (msg.get("message_text") or msg.get("content", "")).strip()
        if not content:
            continue

        content = truncate_message_text(content, max_chars=300)
        line = f"[{seq}] {label}: {content}"
        line_tokens = estimate_tokens(line)

        if tokens_used + line_tokens > max_tokens:
            lines.append("…（剩余消息因上下文限制已省略）")
            break

        lines.append(line)
        tokens_used += line_tokens

    return "\n".join(lines) if lines else "（无消息）"