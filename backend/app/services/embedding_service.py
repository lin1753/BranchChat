"""Embedding service for generating vector embeddings via LLM API."""

from app.core.config import settings
from app.core.logging import logger


class EmbeddingServiceError(Exception):
    """Embedding service error."""

    pass


class EmbeddingService:
    """Service for generating text embeddings via OpenAI-compatible API."""

    def __init__(self):
        self.base_url = settings.llm_base_url.rstrip("/")
        self.api_key = settings.llm_api_key
        self.embedding_model = getattr(settings, 'llm_embedding_model', None) or "nvidia/nv-embedqa-e5-v5"
        self.dim = getattr(settings, 'llm_embedding_dim', None) or settings.default_embedding_dim
        self._session = None

    def _get_session(self):
        if self._session is None:
            try:
                import requests
                self._session = requests.Session()
                self._session.headers.update({
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                })
            except ImportError:
                raise EmbeddingServiceError(
                    "requests library not available. Install with: pip install requests"
                )
        return self._session

    def embed(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings for a list of texts.

        Args:
            texts: List of text strings to embed

        Returns:
            List of embedding vectors (each a list of floats)
        """
        if not texts:
            return []

        import math
        batch_size = 32
        all_embeddings = []

        for i in range(0, len(texts), batch_size):
            batch = texts[i:i + batch_size]
            batch_embeddings = self._embed_batch(batch)
            all_embeddings.extend(batch_embeddings)

        return all_embeddings

    def _embed_batch(self, texts: list[str]) -> list[list[float]]:
        """Embed a single batch of texts."""
        import time

        payload = {
            "model": self.embedding_model,
            "input": texts,
            "encoding_format": "float",
        }

        max_retries = 3
        base_delay = 2

        for attempt in range(max_retries):
            try:
                session = self._get_session()
                response = session.post(
                    f"{self.base_url}/embeddings",
                    json=payload,
                    timeout=60,
                )
                response.raise_for_status()
                data = response.json()
                embeddings = [item["embedding"] for item in data["data"]]
                return embeddings
            except Exception as e:
                error_msg = str(e).lower()
                is_rate_limit = "429" in error_msg or "too many requests" in error_msg
                is_timeout = "timeout" in error_msg or "read timed out" in error_msg

                if is_rate_limit or is_timeout:
                    if attempt < max_retries - 1:
                        delay = base_delay * (2 ** attempt)
                        logger.warning(
                            f"Embedding request failed (attempt {attempt + 1}/{max_retries}): "
                            f"{e}. Retrying in {delay}s..."
                        )
                        time.sleep(delay)
                        continue

                logger.error(f"Embedding generation failed: {e}")
                raise EmbeddingServiceError(f"Embedding failed: {e}")

        raise EmbeddingServiceError("Embedding failed after all retries")

    def embed_single(self, text: str) -> list[float]:
        """Generate embedding for a single text.

        Args:
            text: Text string to embed

        Returns:
            Embedding vector
        """
        embeddings = self.embed([text])
        return embeddings[0]


# Singleton
_embedding_service: EmbeddingService | None = None


def init_embedding_service() -> EmbeddingService:
    """Initialize embedding service singleton."""
    global _embedding_service
    if _embedding_service is None:
        _embedding_service = EmbeddingService()
    return _embedding_service