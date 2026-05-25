"""LLM Provider service for chat and structured JSON completions."""

import json
import time
from typing import Any

from app.core.config import settings
from app.core.logging import logger


class LLMProviderError(Exception):
    """LLM provider error."""

    pass


class LLMProvider:
    """Unified LLM provider supporting chat and JSON completions.

    Uses requests library (standard library) instead of openai SDK.
    """

    def __init__(self):
        """Initialize provider."""
        self.base_url = settings.llm_base_url.rstrip("/")
        self.api_key = settings.llm_api_key
        self.chat_model = settings.llm_model_chat
        self.json_model = settings.llm_model_json
        self.branch_model = settings.llm_model_branch
        self.max_tokens = settings.llm_max_tokens
        self.temperature = settings.llm_temperature
        self._session = None

    def _get_session(self):
        """Get or create HTTP session."""
        if self._session is None:
            try:
                import requests
                self._session = requests.Session()
                self._session.headers.update({
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                })
            except ImportError:
                raise LLMProviderError(
                    "requests library not available. "
                    "Install with: pip install requests"
                )
        return self._session

    def chat(self, messages: list[dict[str, str]], temperature: float | None = None, max_tokens: int | None = None) -> str:
        """Send chat completion request with retry logic.

        Args:
            messages: List of message dicts with 'role' and 'content' keys
            temperature: Optional temperature override
            max_tokens: Optional max_tokens override

        Returns:
            Generated text response
        """
        temp = temperature if temperature is not None else settings.llm_temperature_chat
        tokens = max_tokens if max_tokens is not None else settings.llm_max_tokens_chat

        payload = {
            "model": self.chat_model,
            "messages": messages,
            "max_tokens": tokens,
            "temperature": min(temp, 2.0),
            "top_p": settings.llm_top_p_chat,
        }

        # Retry configuration
        max_retries = 3
        base_delay = 2  # seconds

        for attempt in range(max_retries):
            try:
                session = self._get_session()
                response = session.post(
                    f"{self.base_url}/chat/completions",
                    json=payload,
                    timeout=120,
                )
                response.raise_for_status()
                data = response.json()
                content = data["choices"][0]["message"].get("content", "")
                return content
            except Exception as e:
                error_msg = str(e).lower()
                is_rate_limit = "429" in error_msg or "too many requests" in error_msg
                is_timeout = "timeout" in error_msg or "read timed out" in error_msg

                if is_rate_limit or is_timeout:
                    if attempt < max_retries - 1:
                        delay = base_delay * (2 ** attempt)
                        logger.warning(
                            f"LLM request failed (attempt {attempt + 1}/{max_retries}): "
                            f"{e}. Retrying in {delay}s..."
                        )
                        time.sleep(delay)
                        continue

                logger.error(f"Chat completion failed: {e}")
                raise LLMProviderError(f"Chat failed: {e}")

        raise LLMProviderError("Chat failed after all retries")

    def json_completion(
        self,
        prompt: str,
        schema: dict[str, Any],
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> dict[str, Any]:
        """Generate structured JSON completion with retry logic.

        Args:
            prompt: The prompt text
            schema: JSON schema for output validation
            temperature: Optional temperature override
            max_tokens: Optional max_tokens override

        Returns:
            Parsed JSON response as dict
        """
        temp = temperature if temperature is not None else settings.llm_temperature_json
        tokens = max_tokens if max_tokens is not None else settings.llm_max_tokens_json

        schema_str = json.dumps(schema, indent=2, ensure_ascii=False)
        system_prompt = f"""You are a helpful assistant that outputs valid JSON.

Required JSON schema:
{schema_str}

Output ONLY valid JSON matching this schema. No markdown, no explanation."""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt},
        ]

        payload = {
            "model": self.json_model,
            "messages": messages,
            "max_tokens": tokens,
            "temperature": min(temp, 2.0),
            "top_p": settings.llm_top_p_json,
            "response_format": {"type": "json_object"},
        }

        # Retry configuration
        max_retries = 3
        base_delay = 2  # seconds

        for attempt in range(max_retries):
            try:
                session = self._get_session()
                response = session.post(
                    f"{self.base_url}/chat/completions",
                    json=payload,
                    timeout=120,
                )
                response.raise_for_status()
                data = response.json()
                raw_content = data["choices"][0]["message"].get("content", "{}")

                # Clean the content before parsing
                content = self._clean_json_response(raw_content)

                result = json.loads(content)

                # Basic validation
                if schema.get("required"):
                    for field in schema["required"]:
                        if field not in result:
                            raise ValueError(f"Missing required field: {field}")

                return result
            except json.JSONDecodeError as e:
                logger.error(f"Invalid JSON response (attempt {attempt + 1}): {e}")
                logger.debug(f"Raw content: {raw_content[:500] if 'raw_content' in locals() else 'N/A'}")
                if attempt < max_retries - 1:
                    delay = base_delay * (2 ** attempt)
                    logger.warning(f"Retrying JSON parse in {delay}s...")
                    time.sleep(delay)
                    continue
                raise LLMProviderError(f"Invalid JSON after {max_retries} retries: {e}")
            except Exception as e:
                error_msg = str(e).lower()
                is_rate_limit = "429" in error_msg or "too many requests" in error_msg
                is_timeout = "timeout" in error_msg or "read timed out" in error_msg

                if is_rate_limit or is_timeout:
                    if attempt < max_retries - 1:
                        delay = base_delay * (2 ** attempt)
                        logger.warning(
                            f"JSON completion failed (attempt {attempt + 1}/{max_retries}): "
                            f"{e}. Retrying in {delay}s..."
                        )
                        time.sleep(delay)
                        continue

                logger.error(f"JSON completion failed: {e}")
                raise LLMProviderError(f"JSON completion failed: {e}")

        raise LLMProviderError("JSON completion failed after all retries")

    def _clean_json_response(self, content: str) -> str:
        """Clean JSON response from markdown formatting and other artifacts.

        Args:
            content: Raw response content

        Returns:
            Cleaned JSON string
        """
        content = content.strip()

        # Remove markdown code blocks if present
        if content.startswith("```"):
            # Find the first newline after ```
            first_nl = content.find("\n")
            if first_nl != -1:
                # Check if it's ```json
                if content[:first_nl].strip().lower().startswith("```"):
                    content = content[first_nl:].strip()
            # Remove trailing ```
            if content.endswith("```"):
                content = content[:-3].strip()
            elif "```" in content:
                # Find last ```
                content = content[:content.rfind("```")].strip()

        # Remove any leading/trailing whitespace and newlines
        content = content.strip()

        # Handle case where content might have literal \n characters
        if "\\n" in content:
            content = content.replace("\\n", "\n")

        return content

    def branch_chat(
        self,
        prompt: str,
        schema: dict[str, Any],
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> dict[str, Any]:
        """Generate branch reply using branch-specific model.

        Uses llm_model_branch for faster responses.
        Falls back to json_model if branch_model fails.

        Args:
            prompt: The prompt text
            schema: JSON schema for output validation
            temperature: Optional temperature override
            max_tokens: Optional max_tokens override

        Returns:
            Parsed JSON response as dict
        """
        temp = temperature if temperature is not None else settings.llm_temperature_branch
        tokens = max_tokens if max_tokens is not None else settings.llm_max_tokens_branch

        schema_str = json.dumps(schema, indent=2, ensure_ascii=False)
        system_prompt = f"""You are a helpful assistant that outputs valid JSON.

Required JSON schema:
{schema_str}

Output ONLY valid JSON matching this schema. No markdown, no explanation."""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt},
        ]

        payload = {
            "model": self.branch_model,
            "messages": messages,
            "max_tokens": tokens,
            "temperature": min(temp, 2.0),
            "top_p": settings.llm_top_p_branch,
            "response_format": {"type": "json_object"},
        }

        max_retries = 3
        base_delay = 2

        for attempt in range(max_retries):
            try:
                session = self._get_session()
                response = session.post(
                    f"{self.base_url}/chat/completions",
                    json=payload,
                    timeout=60,
                )
                response.raise_for_status()
                data = response.json()
                raw_content = data["choices"][0]["message"].get("content", "{}")

                content = self._clean_json_response(raw_content)
                result = json.loads(content)

                if schema.get("required"):
                    for field in schema["required"]:
                        if field not in result:
                            raise ValueError(f"Missing required field: {field}")

                return result
            except json.JSONDecodeError as e:
                logger.error(f"Branch chat invalid JSON (attempt {attempt + 1}): {e}")
                if attempt < max_retries - 1:
                    delay = base_delay * (2 ** attempt)
                    time.sleep(delay)
                    continue
                # Fall back to json_model
                logger.warning(f"Branch chat falling back to json_model")
                return self.json_completion(prompt, schema, temperature)
            except Exception as e:
                error_msg = str(e).lower()
                is_rate_limit = "429" in error_msg or "too many requests" in error_msg
                is_timeout = "timeout" in error_msg or "read timed out" in error_msg

                if is_rate_limit or is_timeout:
                    if attempt < max_retries - 1:
                        delay = base_delay * (2 ** attempt)
                        time.sleep(delay)
                        continue

                logger.error(f"Branch chat failed: {e}")
                # Fall back to json_model
                logger.warning(f"Branch chat falling back to json_model")
                return self.json_completion(prompt, schema, temperature)

        # Final fallback
        return self.json_completion(prompt, schema, temperature)

    def stream_branch_chat(
        self,
        prompt: str,
        schema: dict[str, Any],
        temperature: float | None = None,
        max_tokens: int | None = None,
    ):
        """Stream branch reply tokens as a generator.

        Uses OpenAI-compatible streaming API (stream=true).
        Yields raw text chunks as they arrive from the LLM.
        Caller is responsible for accumulating and parsing the full JSON.

        Args:
            prompt: The prompt text
            schema: JSON schema for output validation
            temperature: Optional temperature override
            max_tokens: Optional max_tokens override

        Yields:
            str: Text chunks from the LLM stream
        """
        import requests as req_lib

        temp = temperature if temperature is not None else settings.llm_temperature_branch
        tokens = max_tokens if max_tokens is not None else settings.llm_max_tokens_branch

        schema_str = json.dumps(schema, indent=2, ensure_ascii=False)
        system_prompt = f"""You are a helpful assistant that outputs valid JSON.

Required JSON schema:
{schema_str}

Output ONLY valid JSON matching this schema. No markdown, no explanation."""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt},
        ]

        payload = {
            "model": self.branch_model,
            "messages": messages,
            "max_tokens": tokens,
            "temperature": min(temp, 2.0),
            "top_p": settings.llm_top_p_branch,
            "response_format": {"type": "json_object"},
            "stream": True,
        }

        session = self._get_session()
        try:
            response = session.post(
                f"{self.base_url}/chat/completions",
                json=payload,
                stream=True,
                timeout=90,
            )
            response.raise_for_status()
        except Exception as e:
            logger.error(f"Stream branch chat request failed: {e}")
            raise LLMProviderError(f"Stream branch chat failed: {e}")

        for line in response.iter_lines(decode_unicode=True):
            if not line:
                continue
            if not line.startswith("data: "):
                continue
            data_str = line[6:]
            if data_str.strip() == "[DONE]":
                break
            try:
                chunk = json.loads(data_str)
                delta = chunk.get("choices", [{}])[0].get("delta", {})
                content = delta.get("content", "")
                if content:
                    yield content
            except json.JSONDecodeError:
                logger.warning(f"Skipping malformed SSE chunk: {data_str[:100]}")
                continue

    def embed(self, texts: list[str], model: str | None = None) -> list[list[float]]:
        """Generate embeddings for texts via embedding service."""
        from app.services.embedding_service import init_embedding_service

        svc = init_embedding_service()
        return svc.embed(texts)


# Singleton instance
llm_provider: LLMProvider | None = None

def init_llm_provider() -> LLMProvider:
    """Initialize LLM provider singleton."""
    global llm_provider
    if llm_provider is None:
        llm_provider = LLMProvider()
    return llm_provider
