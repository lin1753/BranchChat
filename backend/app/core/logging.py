"""Application logging configuration."""

import logging
import sys

from app.core.config import settings


def setup_logging() -> logging.Logger:
    """Configure application logging."""
    logger = logging.getLogger("chatbranch")
    logger.setLevel(getattr(logging, settings.log_level.upper()))

    # Console handler with UTF-8 encoding for Windows compatibility
    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(logging.DEBUG)

    # On Windows, force UTF-8 encoding
    if sys.platform == "win32":
        import io
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

    # Formatter
    formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    handler.setFormatter(formatter)

    logger.addHandler(handler)
    return logger


logger = setup_logging()
