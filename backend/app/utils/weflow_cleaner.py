"""WeFlow JSON cleaner - preprocess files before import."""

import json
import os
from pathlib import Path
from typing import Any


class WeFlowCleaner:
    """Clean and optimize WeFlow JSON exports."""

    # WeFlow message type codes that contain media (skip content to reduce size)
    MEDIA_TYPES = {
        3,   # 图片消息
        43,  # 视频消息
        34,  # 语音消息
        47,  # 表情消息
        495, # 小程序
    }

    # Fields to keep from WeFlow JSON
    SESSION_FIELDS = {
        "nickname",      # 好友昵称
        "displayName",   # 显示名称
        "remark",        # 备注
        "type",          # 私聊/群聊
    }

    MESSAGE_FIELDS = {
        "localId",          # 消息ID
        "createTime",       # 时间戳
        "formattedTime",    # 格式化时间
        "type",             # 消息类型文本
        "localType",        # 消息类型代码
        "content",          # 消息内容
        "isSend",           # 是否发送
        "senderUsername",   # 发送者ID
        "senderDisplayName",  # 发送者显示名
        "platformMessageId",  # 平台消息ID
    }

    META_FIELDS = {
        "version",      # WeFlow版本
        "exportedAt",   # 导出时间
    }

    def __init__(self):
        self.stats = {
            "original_messages": 0,
            "cleaned_messages": 0,
            "skipped_media": 0,
            "empty_messages": 0,
            "removed_fields": 0,
        }

    def clean(self, raw_data: dict[str, Any]) -> tuple[dict[str, Any], dict[str, int]]:
        """Clean WeFlow JSON data.

        Args:
            raw_data: Raw WeFlow JSON data

        Returns:
            (cleaned_data, stats)
        """
        self.stats = {
            "original_messages": 0,
            "cleaned_messages": 0,
            "skipped_media": 0,
            "empty_messages": 0,
            "removed_fields": 0,
        }

        cleaned = {
            "weflow": self._extract_weflow_meta(raw_data.get("weflow", {})),
            "session": self._extract_session(raw_data.get("session", {})),
            "messages": [],
        }

        # Process messages
        messages = raw_data.get("messages", [])
        self.stats["original_messages"] = len(messages)

        for msg in messages:
            clean_msg = self._clean_message(msg)
            if clean_msg:
                cleaned["messages"].append(clean_msg)

        self.stats["cleaned_messages"] = len(cleaned["messages"])
        return cleaned, self.stats.copy()

    def _extract_weflow_meta(self, weflow_meta: dict) -> dict:
        """Extract minimal WeFlow metadata."""
        return {
            k: v for k, v in weflow_meta.items()
            if k in self.META_FIELDS
        }

    def _extract_session(self, session: dict) -> dict:
        """Extract minimal session info."""
        return {
            k: v for k, v in session.items()
            if k in self.SESSION_FIELDS
        }

    def _clean_message(self, msg: dict) -> dict | None:
        """Clean single message.

        Returns:
            Cleaned message dict, or None if should be skipped
        """
        local_type = msg.get("localType", 1)
        content = msg.get("content", "")

        # Skip media messages (keep metadata but clear content)
        if local_type in self.MEDIA_TYPES:
            self.stats["skipped_media"] += 1
            # Keep message but set content to placeholder
            clean_msg = {
                k: msg.get(k)
                for k in self.MESSAGE_FIELDS
                if k in msg
            }
            clean_msg["content"] = f"[{msg.get('type', '媒体')}消息]"
            return clean_msg

        # Skip empty text messages
        if not content or not content.strip():
            self.stats["empty_messages"] += 1
            return None

        # Clean content (remove NUL chars)
        content = content.replace('\x00', '').replace('\x00', '')

        # Extract only needed fields
        clean_msg = {}
        for k in self.MESSAGE_FIELDS:
            if k in msg:
                clean_msg[k] = msg[k]
            else:
                self.stats["removed_fields"] += 1

        # Update cleaned content
        clean_msg["content"] = content.strip()

        return clean_msg


def preprocess_weflow_file(input_path: Path | str, output_path: Path | str | None = None) -> dict:
    """Preprocess WeFlow JSON file.

    Args:
        input_path: Path to raw WeFlow JSON file
        output_path: Path for cleaned output (optional)
                     If not provided, returns data only

    Returns:
        Cleaning statistics
    """
    input_path = Path(input_path)

    # Read raw data
    content = input_path.read_bytes()
    raw_data = json.loads(content)

    # Clean
    cleaner = WeFlowCleaner()
    cleaned_data, stats = cleaner.clean(raw_data)

    # Calculate size reduction
    original_size = len(content)
    cleaned_json = json.dumps(cleaned_data, ensure_ascii=False, separators=(',', ':'))
    cleaned_size = len(cleaned_json.encode('utf-8'))
    stats["size_reduction_pct"] = round((1 - cleaned_size / original_size) * 100, 1)
    stats["original_size_kb"] = round(original_size / 1024, 1)
    stats["cleaned_size_kb"] = round(cleaned_size / 1024, 1)

    # Write if output path provided
    if output_path:
        output_path = Path(output_path)
        output_path.write_text(cleaned_json, encoding='utf-8')

    return stats


def clean_weflow_data(raw_data: dict[str, Any]) -> dict[str, Any]:
    """Clean WeFlow JSON data (in-memory version).

    Args:
        raw_data: Raw WeFlow JSON dict

    Returns:
        Cleaned data dict
    """
    cleaner = WeFlowCleaner()
    cleaned_data, _ = cleaner.clean(raw_data)
    return cleaned_data
