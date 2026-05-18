"""Main FastAPI application."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routers import health
from app.api.routers import imports
from app.api.routers import repos
from app.api.routers import snapshots
from app.api.routers import branches
from app.api.routers import diff_reports
from app.api.routers import commits
from app.core.config import settings
from app.core.exceptions import AppException
from app.core.middleware import RequestLoggingMiddleware
from app.db.session import engine
from app.db import Base


def create_app() -> FastAPI:
    """Create and configure FastAPI application."""
    app = FastAPI(
        title="Chat History Branching API",
        description="API for chat history import, timeline browsing, and branching",
        version="0.1.0",
    )

    # CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"] if settings.app_env == "development" else [],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Request logging middleware
    app.add_middleware(RequestLoggingMiddleware)

    # Exception handler
    @app.exception_handler(AppException)
    async def app_exception_handler(request, exc: AppException):
        from fastapi.responses import JSONResponse
        return JSONResponse(
            status_code=400,
            content={"error": {"code": exc.code, "message": exc.message}},
        )

    # Include routers
    app.include_router(health)
    app.include_router(imports, prefix="/api/imports")
    app.include_router(repos, prefix="/api/repos")
    app.include_router(snapshots, prefix="/api/snapshots")
    app.include_router(branches, prefix="/api/branches")
    app.include_router(diff_reports, prefix="/api/diff-reports")
    app.include_router(commits, prefix="/api/commits")

    return app


app = create_app()


@app.on_event("startup")
async def startup():
    """Create tables on startup (for development)."""
    Base.metadata.create_all(bind=engine)
