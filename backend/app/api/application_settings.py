
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.application_settings import ApplicationSettings
from app.schemas.application_settings import (
    ApplicationSettingsResponse,
    ApplicationSettingsUpdate,
)


router = APIRouter(
    prefix="/settings",
    tags=["Settings"],
)


def get_or_create_settings(db: Session) -> ApplicationSettings:
    """Retrieve the global settings record or create its defaults."""

    settings = db.query(ApplicationSettings).filter(
        ApplicationSettings.id == 1
    ).first()

    if settings is None:
        settings = ApplicationSettings(
            id=1,
            semgrep_enabled=True,
            trivy_enabled=True,
        )

        db.add(settings)
        db.commit()
        db.refresh(settings)

    return settings


@router.get(
    "/",
    response_model=ApplicationSettingsResponse,
)
def get_settings(
    db: Session = Depends(get_db),
):
    return get_or_create_settings(db)


@router.patch(
    "/",
    response_model=ApplicationSettingsResponse,
)
def update_settings(
    settings_data: ApplicationSettingsUpdate,
    db: Session = Depends(get_db),
):
    update_data = settings_data.model_dump(exclude_unset=True)

    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least one setting must be provided.",
        )

    if any(value is None for value in update_data.values()):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Setting values cannot be null.",
        )

    settings = get_or_create_settings(db)

    for field, value in update_data.items():
        setattr(settings, field, value)

    db.commit()
    db.refresh(settings)

    return settings
