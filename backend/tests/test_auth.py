import pytest
from pydantic import SecretStr

from app.core import auth
from app.core.config import Settings


def test_jwt_tokens_use_the_configured_environment_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("JWT_SECRET_KEY", "unit-test-jwt-secret-0123456789abcdef")
    configured_settings = Settings(_env_file=None)
    monkeypatch.setattr(auth, "settings", configured_settings)

    token = auth.create_access_token(
        {"sub": "123", "email": "doctor@example.test", "role": "doctor"}
    )

    assert auth.decode_token(token)["sub"] == "123"


def test_jwt_operations_fail_clearly_without_a_key() -> None:
    original_settings = auth.settings
    auth.settings = Settings(_env_file=None, jwt_secret_key=SecretStr(""))
    try:
        with pytest.raises(RuntimeError, match="JWT_SECRET_KEY is not configured"):
            auth.create_access_token({"sub": "123"})
    finally:
        auth.settings = original_settings
