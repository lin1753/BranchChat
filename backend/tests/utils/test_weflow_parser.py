"""Tests for WeFlow parser utility."""

import json
import pytest

from app.utils.weflow_parser import (
    map_message_type,
    map_sender_role,
    parse_timestamp,
    parse_weflow_json,
)


class TestParseWeflowJson:
    """Test WeFlow JSON parsing."""

    def test_valid_json(self, sample_weflow_data):
        """Test parsing valid WeFlow JSON."""
        json_str = json.dumps(sample_weflow_data)
        result = parse_weflow_json(json_str)

        assert result["total_messages"] == 3
        assert result["weflow_version"] == "1.0.0"
        assert result["session"]["nickname"] == "TestFriend"
        assert len(result["messages"]) == 3

    def test_valid_json_bytes(self, sample_weflow_data):
        """Test parsing WeFlow JSON from bytes."""
        json_bytes = json.dumps(sample_weflow_data).encode("utf-8")
        result = parse_weflow_json(json_bytes)

        assert result["total_messages"] == 3

    def test_invalid_json(self):
        """Test parsing invalid JSON raises ValueError."""
        with pytest.raises(ValueError, match="Invalid JSON format"):
            parse_weflow_json("not valid json")

    def test_invalid_bytes_encoding(self):
        """Test parsing invalid byte encoding raises ValueError."""
        invalid_bytes = b"\xff\xfe invalid"
        with pytest.raises(ValueError, match="Invalid file encoding"):
            parse_weflow_json(invalid_bytes)

    def test_json_array_root(self):
        """Test JSON array as root raises ValueError."""
        with pytest.raises(ValueError, match="JSON root must be an object"):
            parse_weflow_json('[1, 2, 3]')

    def test_empty_json(self):
        """Test parsing empty JSON object."""
        result = parse_weflow_json("{}")
        assert result["total_messages"] == 0
        assert result["messages"] == []

    def test_missing_messages_field(self):
        """Test handling missing messages field."""
        data = {"weflow": {}, "session": {}}
        result = parse_weflow_json(json.dumps(data))
        assert result["messages"] == []


class TestMapSenderRole:
    """Test sender role mapping."""

    def test_is_send_true(self):
        """Test is_send=1 maps to user."""
        role, name = map_sender_role(1, "user123")
        assert role == "user"
        assert name == "user"

    def test_is_send_false(self):
        """Test is_send=0 maps to friend."""
        role, name = map_sender_role(0, "friend_id")
        assert role == "friend"
        assert name == "friend_id"


class TestMapMessageType:
    """Test message type mapping."""

    def test_text_message(self):
        """Test text message mapping."""
        result = map_message_type("文本消息", 1)
        assert result == "text"

    def test_image_message(self):
        """Test image message mapping."""
        result = map_message_type("图片消息", 3)
        assert result == "image"

    def test_unknown_type_defaults_to_text(self):
        """Test unknown type defaults to text."""
        result = map_message_type("未知消息", 999)
        assert result == "text"


class TestParseTimestamp:
    """Test timestamp parsing."""

    def test_valid_timestamp(self):
        """Test valid timestamp conversion."""
        result = parse_timestamp(1705315800)
        assert result.year == 2024
        assert result.month == 1
        assert result.day == 15

    def test_zero_timestamp(self):
        """Test zero timestamp."""
        result = parse_timestamp(0)
        assert result.year == 1970
