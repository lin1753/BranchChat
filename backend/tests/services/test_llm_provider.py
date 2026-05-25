"""Tests for LLM Provider service."""

import json
import pytest
from unittest.mock import MagicMock, patch

from app.services.llm_provider import (
    LLMProvider,
    LLMProviderError,
    init_llm_provider,
)
from app.core.config import settings


class TestLLMProvider:
    """Test LLM provider functionality."""

    @pytest.fixture
    def provider(self):
        """Create fresh provider instance."""
        return LLMProvider()

    def test_init(self, provider):
        """Test provider initialization."""
        assert provider._session is None
        assert provider.max_tokens > 0
        assert provider.temperature >= 0

    @patch("app.services.llm_provider.settings")
    def test_get_session_creates_session(self, mock_settings, provider):
        """Test session is created on first access."""
        mock_settings.llm_api_key = "test-key"

        # Mock requests import
        with patch.dict("sys.modules", {"requests": MagicMock()}):
            with patch("requests.Session") as mock_session_class:
                mock_session = MagicMock()
                mock_session_class.return_value = mock_session
                provider._get_session()

                assert provider._session is not None
                mock_session.headers.update.assert_called()

    def test_chat_success(self, provider):
        """Test successful chat completion."""
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "choices": [{"message": {"content": "Hello!"}}]
        }

        with patch.object(provider, "_get_session") as mock_get_session:
            mock_session = MagicMock()
            mock_session.post.return_value = mock_response
            mock_get_session.return_value = mock_session

            result = provider.chat([{"role": "user", "content": "Hi"}])
            assert result == "Hello!"

    def test_chat_with_retry_success(self, provider):
        """Test chat with retry successful on second attempt."""
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "choices": [{"message": {"content": "Hello!"}}]
        }

        with patch.object(provider, "_get_session") as mock_get_session:
            mock_session = MagicMock()
            # First call raises timeout, second succeeds
            mock_session.post.side_effect = [
                Exception("Read timed out"),
                mock_response,
            ]
            mock_get_session.return_value = mock_session

            result = provider.chat([{"role": "user", "content": "Hi"}])
            assert result == "Hello!"

    def test_chat_max_retries_exceeded(self, provider):
        """Test chat raises error after max retries."""
        with patch.object(provider, "_get_session") as mock_get_session:
            mock_session = MagicMock()
            mock_session.post.side_effect = Exception("429 rate limit")
            mock_get_session.return_value = mock_session

            with pytest.raises(LLMProviderError, match="Chat failed"):
                provider.chat([{"role": "user", "content": "Hi"}])

    def test_json_completion_success(self, provider):
        """Test successful JSON completion."""
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "choices": [{"message": {"content": json.dumps({"key": "value"})}}]
        }

        with patch.object(provider, "_get_session") as mock_get_session:
            mock_session = MagicMock()
            mock_session.post.return_value = mock_response
            mock_get_session.return_value = mock_session

            schema = {"type": "object", "properties": {"key": {"type": "string"}}}
            result = provider.json_completion("Test prompt", schema)
            assert result == {"key": "value"}

    def test_json_completion_missing_required_field(self, provider):
        """Test JSON completion validates required fields."""
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "choices": [{"message": {"content": json.dumps({"other": "value"})}}]
        }

        with patch.object(provider, "_get_session") as mock_get_session:
            mock_session = MagicMock()
            mock_session.post.return_value = mock_response
            mock_get_session.return_value = mock_session

            schema = {"type": "object", "required": ["required_key"]}
            with pytest.raises(LLMProviderError):
                provider.json_completion("Test prompt", schema)

    def test_json_completion_invalid_json(self, provider):
        """Test JSON completion raises error on invalid JSON."""
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "choices": [{"message": {"content": "not valid json"}}]
        }

        with patch.object(provider, "_get_session") as mock_get_session:
            mock_session = MagicMock()
            mock_session.post.return_value = mock_response
            mock_get_session.return_value = mock_session

            schema = {"type": "object"}
            with pytest.raises(LLMProviderError, match="Invalid JSON"):
                provider.json_completion("Test prompt", schema)

    def test_embed_stub(self, provider):
        """Test embed returns stub values for MVP."""
        result = provider.embed(["text1", "text2"])
        assert len(result) == 2
        assert all(len(r) == settings.default_embedding_dim for r in result)


class TestInitLLMProvider:
    """Test provider singleton initialization."""

    def test_initializes_provider(self):
        """Test provider is initialized on first call."""
        # Clear any existing instance
        import app.services.llm_provider as llp
        llp.llm_provider = None

        provider = init_llm_provider()
        assert isinstance(provider, LLMProvider)

    def test_returns_existing_instance(self):
        """Test cached provider is returned."""
        provider1 = init_llm_provider()
        provider2 = init_llm_provider()

        assert provider1 is provider2
