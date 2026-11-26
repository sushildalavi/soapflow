import pytest
from jose import jwt
from pydantic import SecretStr

from app.core import auth
from app.core.config import Settings
from app.db.models import User
from tests.conftest import TestingSessionLocal

TEST_KEY = "unit-test-jwt-secret-0123456789abcdef"

ACCOUNT = {
    "email": "doctor@example.test",
    "password": "synthetic-password",
    "full_name": "Synthetic Doctor",
}


def _use_key(monkeypatch: pytest.MonkeyPatch, key: str) -> None:
    configured = Settings(_env_file=None, jwt_secret_key=SecretStr(key))
    monkeypatch.setattr(auth, "settings", configured)


def _bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _user_count() -> int:
    with TestingSessionLocal() as db:
        return db.query(User).count()


def test_jwt_tokens_use_the_configured_environment_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("JWT_SECRET_KEY", TEST_KEY)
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


def test_register_login_profile_and_refresh(client, monkeypatch: pytest.MonkeyPatch) -> None:
    _use_key(monkeypatch, TEST_KEY)

    registered = client.post("/api/v1/auth/register", json=ACCOUNT)
    assert registered.status_code == 201

    login = client.post(
        "/api/v1/auth/login",
        json={"email": ACCOUNT["email"], "password": ACCOUNT["password"]},
    )
    assert login.status_code == 200
    tokens = login.json()

    profile = client.get("/api/v1/auth/me", headers=_bearer(tokens["access_token"]))
    assert profile.status_code == 200
    assert profile.json()["email"] == ACCOUNT["email"]

    refreshed = client.post(
        "/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]}
    )
    assert refreshed.status_code == 200


def test_tokens_are_not_interchangeable(client, monkeypatch: pytest.MonkeyPatch) -> None:
    _use_key(monkeypatch, TEST_KEY)
    tokens = client.post("/api/v1/auth/register", json=ACCOUNT).json()

    profile = client.get("/api/v1/auth/me", headers=_bearer(tokens["refresh_token"]))
    assert profile.status_code == 401

    refreshed = client.post(
        "/api/v1/auth/refresh", json={"refresh_token": tokens["access_token"]}
    )
    assert refreshed.status_code == 401


def test_token_signed_with_another_key_is_rejected(
    client, monkeypatch: pytest.MonkeyPatch
) -> None:
    _use_key(monkeypatch, TEST_KEY)
    client.post("/api/v1/auth/register", json=ACCOUNT)
    forged = jwt.encode(
        {
            "sub": "1",
            "email": ACCOUNT["email"],
            "role": "admin",
            "type": "access",
            "exp": 4102444800,
        },
        "a-different-key-that-the-server-never-saw",
        algorithm=auth.ALGORITHM,
    )

    response = client.get("/api/v1/auth/me", headers=_bearer(forged))

    assert response.status_code == 401


@pytest.mark.parametrize("key", ["", "   ", "x" * (auth.MIN_JWT_SECRET_KEY_LENGTH - 1)])
def test_auth_routes_answer_503_without_a_usable_key(
    client, monkeypatch: pytest.MonkeyPatch, key: str
) -> None:
    _use_key(monkeypatch, key)

    response = client.post("/api/v1/auth/register", json=ACCOUNT)

    assert response.status_code == 503
    assert "JWT_SECRET_KEY" in response.json()["detail"]
    assert _user_count() == 0


def test_routes_outside_auth_work_without_a_key(client, monkeypatch: pytest.MonkeyPatch) -> None:
    _use_key(monkeypatch, "")

    assert client.get("/api/v1/health").status_code == 200
