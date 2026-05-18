"""Imports API router."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, UploadFile
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.core.exceptions import ImportError, ValidationError
from app.pipelines.import_pipeline import ImportPipeline
from app.schemas.import_job import ImportResponse

router = APIRouter(tags=["imports"])


class ImportResult(BaseModel):
    data: ImportResponse


@router.post("", response_model=ImportResult, status_code=201)
def create_import(
    file: Annotated[UploadFile, File(...)],
    repo_name: Annotated[str, Form(...)],
    friend_name: Annotated[str, Form(...)],
    db: Session = Depends(get_db),
) -> dict:
    """Upload chat history file and create repo.

    Args:
        file: Chat history file (WeFlow JSON or txt)
        repo_name: Name for the new repo
        friend_name: Name of the friend in chat

    Returns:
        Import response with repo ID and import summary
    """
    # Validate inputs
    if not file.filename:
        raise ValidationError("file is required")
    if not repo_name.strip():
        raise ValidationError("repo_name is required")
    if not friend_name.strip():
        raise ValidationError("friend_name is required")

    # Run import pipeline
    pipeline = ImportPipeline(db)

    try:
        result = pipeline.run(
            file_content=file.file.read(),
            original_filename=file.filename,
            repo_name=repo_name,
            friend_name=friend_name,
        )
    except Exception as e:
        raise ImportError(f"Failed to import chat file: {str(e)}")

    return {"data": result}
