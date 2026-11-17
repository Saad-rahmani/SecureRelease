
import logging
import shutil
import uuid

from pathlib import Path

from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    Response,
    UploadFile,
    status,
)
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from app.core.config import BASE_DIR
from app.core.database import get_db
from app.models.project import Project
from app.models.source_version import SourceVersion
from app.services.archive_service import (
    ArchiveValidationError,
    extract_zip_safely,
)
from app.services.source_upload_service import (
    SourceUploadError,
    save_uploaded_archive,
)


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/projects",
    tags=["Source Uploads"],
)

STORAGE_ROOT = BASE_DIR / "storage"


@router.post(
    "/{project_id}/source",
    status_code=status.HTTP_201_CREATED,
)
async def upload_project_source(
    project_id: int,
    response: Response,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    """Upload, validate, extract and register a project source version."""

    archive_path = None
    staging_directory = None
    published_directory = None
    project_storage_dir = None
    created_project_storage_dir = False

    try:
        # Check that the project exists before accepting the upload.
        project = db.query(Project).filter(
            Project.id == project_id
        ).first()

        if project is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Project not found.",
            )

        # Create the controlled temporary upload directory.
        upload_temp_dir = STORAGE_ROOT / "temporary_uploads"
        upload_temp_dir.mkdir(parents=True, exist_ok=True)

        # Save the upload using a server-generated filename.
        try:
            archive_path, archive_hash = await save_uploaded_archive(
                file,
                upload_temp_dir,
            )
        except SourceUploadError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(exc),
            ) from exc

        # Lock the project row before calculating the next version.
        project = (
            db.query(Project)
            .filter(Project.id == project_id)
            .with_for_update()
            .first()
        )

        if project is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Project not found.",
            )

        # Check for an identical archive.
        existing_version = (
            db.query(SourceVersion)
            .filter(
                SourceVersion.project_id == project_id,
                SourceVersion.sha256 == archive_hash,
            )
            .first()
        )

        if existing_version is not None:
            response.status_code = status.HTTP_200_OK

            return {
                "message": "This source archive has already been uploaded.",
                "duplicate": True,
                "project_id": project_id,
                "source_version_id": existing_version.id,
                "version": existing_version.version,
                "sha256": existing_version.sha256,
                "storage_path": existing_version.storage_path,
                "uploaded_at": existing_version.uploaded_at,
            }

        # Determine the next source version.
        latest_version = (
            db.query(SourceVersion)
            .filter(SourceVersion.project_id == project_id)
            .order_by(SourceVersion.version.desc())
            .first()
        )

        next_version = (
            latest_version.version + 1
            if latest_version is not None
            else 1
        )

        # Extract into a unique staging directory first.
        staging_directory = (
            upload_temp_dir / f"extracted-{uuid.uuid4().hex}"
        )

        try:
            await run_in_threadpool(
                extract_zip_safely,
                archive_path,
                staging_directory,
            )
        except ArchiveValidationError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(exc),
            ) from exc

        # Only create the project storage directory after extraction.
        project_storage_dir = (
            STORAGE_ROOT / "projects" / f"project_{project_id}"
        )

        if not project_storage_dir.exists():
            project_storage_dir.mkdir(
                parents=True,
                exist_ok=True,
            )
            created_project_storage_dir = True

        version_directory_name = f"source_v{next_version}"
        destination_dir = (
            project_storage_dir / version_directory_name
        )

        if destination_dir.exists():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Source version destination already exists.",
            )

        # Publish the extracted source.
        staging_directory.rename(destination_dir)
        published_directory = destination_dir
        staging_directory = None

        relative_storage_path = (
            Path("projects")
            / f"project_{project_id}"
            / version_directory_name
        )

        # Create the database record.
        source_version = SourceVersion(
            project_id=project_id,
            version=next_version,
            storage_path=relative_storage_path.as_posix(),
            sha256=archive_hash,
        )

        db.add(source_version)

        # Flush assigns the database ID without committing yet.
        db.flush()

        response_data = {
            "message": "Source archive uploaded successfully.",
            "duplicate": False,
            "project_id": project_id,
            "source_version_id": source_version.id,
            "version": source_version.version,
            "sha256": source_version.sha256,
            "storage_path": source_version.storage_path,
            "uploaded_at": source_version.uploaded_at,
        }

        db.commit()

        return response_data

    except HTTPException:
        db.rollback()

        if published_directory is not None:
            shutil.rmtree(
                published_directory,
                ignore_errors=True,
            )

        raise

    except Exception as exc:
        # Log the complete exception and traceback on the server.
        logger.exception(
            "Source upload failed for project_id=%s",
            project_id,
        )

        db.rollback()

        if published_directory is not None:
            shutil.rmtree(
                published_directory,
                ignore_errors=True,
            )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Source upload failed.",
        ) from exc

    finally:
        # Remove the temporary archive.
        if archive_path is not None:
            archive_path.unlink(missing_ok=True)

        # Remove incomplete extraction data.
        if staging_directory is not None:
            shutil.rmtree(
                staging_directory,
                ignore_errors=True,
            )

        # Remove a newly created project directory if it is empty.
        if (
            created_project_storage_dir
            and project_storage_dir is not None
            and project_storage_dir.exists()
        ):
            try:
                project_storage_dir.rmdir()
            except OSError:
                pass


@router.get("/{project_id}/sources")
def get_project_sources(
    project_id: int,
    db: Session = Depends(get_db),
):
    """Return all registered source versions for a project."""

    project = db.query(Project).filter(
        Project.id == project_id
    ).first()

    if project is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found.",
        )

    source_versions = (
        db.query(SourceVersion)
        .filter(SourceVersion.project_id == project_id)
        .order_by(SourceVersion.version.desc())
        .all()
    )

    return {
        "project_id": project_id,
        "total": len(source_versions),
        "sources": [
            {
                "source_version_id": source.id,
                "version": source.version,
                "sha256": source.sha256,
                "storage_path": source.storage_path,
                "uploaded_at": source.uploaded_at,
            }
            for source in source_versions
        ],
    }
