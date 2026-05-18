"""Import pipeline."""

import json
import uuid
from datetime import datetime

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import AppException
from app.core.logging import logger
from app.models.repo import Repo
from app.models.upload_file import UploadFile
from app.pipelines.segmentation_pipeline import SegmentationPipeline
from app.pipelines.snapshot_pipeline import SnapshotPipeline
from app.schemas.repo import RepoCreate
from app.services.import_service import ImportService
from app.services.repo_service import RepoService
from app.services.raw_message_service import RawMessageService
from app.utils.weflow_parser import parse_weflow_json
from app.utils.weflow_cleaner import clean_weflow_data


class ImportPipeline:
    """Pipeline for importing chat history.

    Steps:
    1. Create repo
    2. Save upload file
    3. Parse file
    4. Create raw messages
    5. Run segmentation
    6. Run snapshot generation
    """

    def __init__(self, db: Session):
        self.db = db
        self.import_service = ImportService(db)
        self.repo_service = RepoService(db)
        self.raw_message_service = RawMessageService(db)

    def run(
        self,
        file_content: bytes,
        original_filename: str,
        repo_name: str,
        friend_name: str,
    ) -> dict:
        """Execute import pipeline.

        Args:
            file_content: Raw file content
            original_filename: Original filename
            repo_name: New repo name
            friend_name: Friend's name

        Returns:
            Import result with repo_id and summary
        """
        logger.info(f"Starting import for {original_filename}")

        # Step 1: Create repo
        repo = self.repo_service.create_repo(
            RepoCreate(name=repo_name, friend_name=friend_name)
        )
        logger.info(f"Created repo: {repo.id}")

        # Step 2: Save upload file
        upload_file = self.import_service.save_upload_file(
            file_content=file_content,
            original_filename=original_filename,
            repo_id=repo.id,
        )
        logger.info(f"Saved upload file: {upload_file.id}")

        # Step 3: Clean and parse file
        cleaned_file_content = file_content.replace(b'\x00', b'')
        try:
            if upload_file.file_type == "weflow_json":
                # First clean the raw data, then parse
                raw_data = json.loads(cleaned_file_content)
                cleaned_data = clean_weflow_data(raw_data)
                logger.info(
                    f"WeFlow cleaning: {len(raw_data.get('messages', []))} -> "
                    f"{len(cleaned_data.get('messages', []))} messages"
                )
                # Parse cleaned data through existing parser
                parsed_data = parse_weflow_json(json.dumps(cleaned_data, ensure_ascii=False))
            else:
                raise ValueError(f"Unsupported file type: {upload_file.file_type}")
        except ValueError as e:
            self.import_service.update_parse_status(
                upload_file.id, "failed", str(e)
            )
            raise AppException("import_failed", str(e))
        except Exception as e:
            logger.error(f"Unexpected error parsing file: {e}")
            self.import_service.update_parse_status(
                upload_file.id, "failed", "Internal error while processing file"
            )
            raise AppException("import_failed", "Internal error while processing file")

        # Validate parsed data has required fields
        if "messages" not in parsed_data:
            self.import_service.update_parse_status(
                upload_file.id, "failed", "Missing 'messages' field in parsed data"
            )
            raise AppException("import_failed", "Invalid file format: missing messages")

        # Step 4: Create raw messages
        messages = parsed_data.get("messages", [])
        self.raw_message_service.bulk_insert_raw_messages(
            repo_id=repo.id,
            messages=messages,
        )
        logger.info(f"Created {len(messages)} raw messages")

        # Update upload file status
        self.import_service.update_parse_status(upload_file.id, "success")

        # Step 5: Run segmentation
        try:
            segmentation_pipeline = SegmentationPipeline(self.db)
            seg_result = segmentation_pipeline.run(repo_id=repo.id)
            logger.info(f"Segmentation complete: {seg_result.get('commit_count', 0)} commits")
            commit_count = seg_result.get("commit_count", 0)
        except Exception as seg_err:
            logger.error(f"Segmentation failed: {seg_err}", exc_info=True)
            commit_count = 0
            seg_result = {"commit_count": 0}

        # Step 6: Run snapshot generation
        try:
            snapshot_pipeline = SnapshotPipeline(self.db)
            snap_result = snapshot_pipeline.run(repo_id=repo.id, branch_name="main")
            logger.info(f"Snapshot generation complete: {snap_result.get('snapshot_count', 0)} snapshots")
            snapshot_count = snap_result.get("snapshot_count", 0)
        except Exception as snap_err:
            logger.error(f"Snapshot generation failed: {snap_err}", exc_info=True)
            snapshot_count = 0
            snap_result = {"snapshot_count": 0}

        # Get final counts
        message_count = len(messages)

        logger.info(f"Import complete for repo {repo.id}")

        return {
            "repo_id": repo.id,
            "repo_name": repo.name,
            "friend_name": repo.friend_name,
            "import_summary": {
                "message_count": message_count,
                "commit_count": commit_count,
                "snapshot_count": snapshot_count,
            },
        }
