"""API dependencies."""

from app.db.session import get_db
from app.core.config import settings

__all__ = ["get_db", "settings"]
