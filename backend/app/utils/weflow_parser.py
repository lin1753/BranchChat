"""WeFlow JSON parser."""

import json
from datetime import datetime
from typing import Any


def clean_nul_chars(text: str) -> str:
    """Remove all NUL characters from text."""
    return text.replace('\x00', '').replace('', '').replace('\\x00', '')


def parse_weflow_json(content: str | bytes) -> dict[str, Any]:
    """Parse WeFlow JSON export format.

    Args:
        content: JSON string or bytes

    Returns:
        Parsed data with messages, session info, and metadata

    Raises:
        ValueError: If content is not valid JSON or missing required fields
    """
    try:
        if isinstance(content, bytes):
            content = content.decode("utf-8", errors="replace")
        content = clean_nul_chars(content)
        data = json.loads(content)
    except json.JSONDecodeError as e:
        raise ValueError(f"Invalid JSON format: {str(e)}") from e
    except UnicodeDecodeError as e:
        raise ValueError(f"Invalid file encoding (expected UTF-8): {str(e)}") from e

    if not isinstance(data, dict):
        raise ValueError("JSON root must be an object, not an array or primitive")

    weflow_meta = data.get("weflow", {})
    session = data.get("session", {})

    messages = []
    for msg in data.get("messages", []):
        parsed_msg = {
            "local_id": msg.get("localId"),
            "create_time": msg.get("createTime"),
            "formatted_time": msg.get("formattedTime"),
            "type": msg.get("type"),
            "local_type": msg.get("localType"),
            "content": clean_nul_chars(msg.get("content", "")),
            "is_send": msg.get("isSend"),
            "sender_username": msg.get("senderUsername"),
            "sender_display_name": msg.get("senderDisplayName"),
            "platform_message_id": msg.get("platformMessageId"),
            "source": msg.get("source"),
        }
        messages.append(parsed_msg)

    return {
        "weflow_version": weflow_meta.get("version"),
        "exported_at": weflow_meta.get("exportedAt"),
        "session": {
            "wxid": session.get("wxid"),
            "nickname": session.get("nickname"),
            "remark": session.get("remark"),
            "display_name": session.get("displayName"),
            "type": session.get("type"),
            "last_timestamp": session.get("lastTimestamp"),
            "message_count": session.get("messageCount"),
        },
        "messages": messages,
        "total_messages": len(messages),
    }


def map_sender_role(is_send: int, sender_username: str) -> tuple[str, str]:
    """Map WeFlow is_send to sender_role.

    Args:
        is_send: 1 for user (isSend), 0 for friend
        sender_username: sender identifier

    Returns:
        (sender_role, sender_name)
    """
    if is_send == 1:
        return ("user", "user")
    else:
        return ("friend", sender_username)


def map_message_type(msg_type: str, local_type: int) -> str:
    """Map WeFlow message type to system message_type.

    Args:
        msg_type: Human-readable type like "文本消息"
        local_type: Numeric type code

    Returns:
        System message_type: text/emoji/image/system
    """
    type_mapping = {
        "文本消息": "text",
        "图片消息": "image",
        "语音消息": "voice",
        "视频消息": "video",
        "表情消息": "emoji",
        "撤回消息": "system",
        "系统消息": "system",
    }
    return type_mapping.get(msg_type, "text")


def parse_timestamp(ts: int) -> datetime:
    """Convert WeFlow timestamp to datetime.

    Args:
        ts: Unix timestamp (seconds)

    Returns:
        Datetime with timezone
    """
    return datetime.fromtimestamp(ts)
