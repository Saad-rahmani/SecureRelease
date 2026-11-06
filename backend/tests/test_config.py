from app.core.config import settings


def test_application_settings():
    assert settings.APP_NAME == "SecureRelease"
    assert settings.APP_VERSION == "0.1.0"
    assert settings.DEBUG is False