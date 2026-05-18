"""Routers module."""

from app.api.routers.branches import router as branches
from app.api.routers.commits import router as commits
from app.api.routers.diff_reports import router as diff_reports
from app.api.routers.health import router as health
from app.api.routers.imports import router as imports
from app.api.routers.repos import router as repos
from app.api.routers.snapshots import router as snapshots

__all__ = [
    "branches",
    "commits",
    "diff_reports",
    "health",
    "imports",
    "repos",
    "snapshots",
]