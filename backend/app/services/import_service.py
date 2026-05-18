"""Import service."""

import hashlib
import os
import shutil
import uuid
from pathlib import Path

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.logging import logger
from app.models.upload_file import UploadFile


class ImportService:
    """Service for handling file imports."""

    def __init__(self, db: Session):
        self.db = db

    @staticmethod
    def calculate_checksum(file_content: bytes) -> str:
        """Calculate SHA256 checksum of file content."""
        return hashlib.sha256(file_content).hexdigest()

    def get_upload_by_checksum(self, checksum: str) -> UploadFile | None:
        """Find existing upload by checksum."""
        return (
            self.db.query(UploadFile)
            .filter(
                UploadFile.checksum == checksum,
                UploadFile.parse_status == "success",
            )
            .first()
        )

    def save_upload_file(
        self,
        file_content: bytes,
        original_filename: str,
        repo_id: uuid.UUID,
    ) -> UploadFile:
        """Save uploaded file to disk and database."""
        # Clean filename - remove NUL and other problematic characters
        original_filename = original_filename.replace('\x00', '').replace('\x00', '')

        # Calculate checksum for deduplication
        checksum = self.calculate_checksum(file_content)

        # Check for existing file with same checksum
        existing = self.get_upload_by_checksum(checksum)
        if existing:
            logger.info(
                f"File deduplication: found existing upload {existing.id} "
                f"with same checksum for repo {repo_id}"
            )
            # Return existing file info but create new record for this repo
            # The new record references the existing file path
            return self._create_upload_record(
                repo_id=repo_id,
                original_filename=original_filename,
                file_path=existing.file_path,  # Reference existing file
                file_type=existing.file_type,
                file_size=len(file_content),
                checksum=checksum,
                is_duplicate=True,
            )

        # Generate unique filename
        file_extension = Path(original_filename).suffix
        unique_filename = f"{uuid.uuid4()}{file_extension}"

        # Create upload directory for repo
        repo_upload_dir = Path(settings.upload_dir) / str(repo_id)
        repo_upload_dir.mkdir(parents=True, exist_ok=True)

        # Save file to disk (clean content - remove NUL bytes)
        file_path = repo_upload_dir / unique_filename
        with open(file_path, "wb") as f:
            f.write(file_content.replace(b'\x00', b''))

        # Determine file type
        file_type = self._detect_file_type(original_filename)

        # Create new upload record
        return self._create_upload_record(
            repo_id=repo_id,
            original_filename=original_filename,
            file_path=str(file_path),
            file_type=file_type,
            file_size=len(file_content),
            checksum=checksum,
            is_duplicate=False,
        )

    def _create_upload_record(
        self,
        repo_id: uuid.UUID,
        original_filename: str,
        file_path: str,
        file_type: str,
        file_size: int,
        checksum: str,
        is_duplicate: bool = False,
    ) -> UploadFile:
        """Create upload file database record."""
        upload_file = UploadFile(
            repo_id=repo_id,
            original_filename=original_filename,
            file_path=file_path,
            file_type=file_type,
            file_size=file_size,
            checksum=checksum,
            parse_status="pending",
        )

        self.db.add(upload_file)
        self.db.commit()
        self.db.refresh(upload_file)

        return upload_file

    def _detect_file_type(self, filename: str) -> str:
        """Detect file type from extension."""
        extension = Path(filename).suffix.lower()
        type_mapping = {
            ".json": "weflow_json",
            ".txt": "txt",
            ".csv": "csv",
        }
        return type_mapping.get(extension, "unknown")

    def update_parse_status(
        self,
        upload_file_id: uuid.UUID,
        status: str,
        error_message: str | None = None,
    ) -> None:
        """Update file parse status."""
        upload_file = self.db.query(UploadFile).filter(
            UploadFile.id == upload_file_id
        ).first()
        if upload_file:
            upload_file.parse_status = status
            if error_message:
                upload_file.parse_error = error_message
            self.db.commit()
