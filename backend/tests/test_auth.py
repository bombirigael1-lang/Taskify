"""Tests automatisés pour l'authentification, les jetons JWT et le profil."""

from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
import jwt

from app.config import get_settings
from tests.conftest import register_user_and_get_headers


def test_register_success_and_default_categories(client: TestClient) -> None:
    headers, payload = register_user_and_get_headers(client)
    assert payload["token_type"] == "bearer"
    assert payload["user"]["email"] == "alice@example.com"
    assert payload["user"]["full_name"] == "Alice Dupont"
    assert "hashed_password" not in payload["user"]

    cat_resp = client.get("/api/v1/categories", headers=headers)
    assert cat_resp.status_code == 200
    names = {cat["name"] for cat in cat_resp.json()}
    assert names == {"Personnel", "Travail", "Études", "Projets"}


def test_register_duplicate_email_returns_409(client: TestClient) -> None:
    register_user_and_get_headers(client, email="dup@example.com")
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Autre Personne",
            "email": "DUP@example.com",
            "password": "StrongPass123",
        },
    )
    assert resp.status_code == 409


def test_register_weak_password_returns_422(client: TestClient) -> None:
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Jean Test",
            "email": "jean@example.com",
            "password": "weak",
        },
    )
    assert resp.status_code == 422


def test_login_success_and_invalid_credentials(client: TestClient) -> None:
    register_user_and_get_headers(client, email="bob@example.com", password="SecretPass123")

    ok = client.post(
        "/api/v1/auth/login",
        json={"email": "bob@example.com", "password": "SecretPass123"},
    )
    assert ok.status_code == 200
    assert ok.json()["access_token"]

    bad_pwd = client.post(
        "/api/v1/auth/login",
        json={"email": "bob@example.com", "password": "WrongPassword1"},
    )
    bad_email = client.post(
        "/api/v1/auth/login",
        json={"email": "unknown@example.com", "password": "WrongPassword1"},
    )
    assert bad_pwd.status_code == 401
    assert bad_email.status_code == 401
    assert bad_pwd.json()["detail"] == bad_email.json()["detail"]


def test_me_requires_valid_non_expired_token(client: TestClient) -> None:
    headers, auth_data = register_user_and_get_headers(client)

    me_ok = client.get("/api/v1/auth/me", headers=headers)
    assert me_ok.status_code == 200
    assert me_ok.json()["id"] == auth_data["user"]["id"]

    assert client.get("/api/v1/auth/me").status_code == 401
    assert client.get("/api/v1/auth/me", headers={"Authorization": "Bearer invalid.jwt.token"}).status_code == 401

    settings = get_settings()
    expired_token = jwt.encode(
        {
            "sub": str(auth_data["user"]["id"]),
            "jti": "expired-jti",
            "type": "access",
            "iat": int((datetime.now(timezone.utc) - timedelta(hours=2)).timestamp()),
            "exp": int((datetime.now(timezone.utc) - timedelta(hours=1)).timestamp()),
        },
        settings.secret_key,
        algorithm=settings.jwt_algorithm,
    )
    expired_resp = client.get(
        "/api/v1/auth/me", headers={"Authorization": f"Bearer {expired_token}"}
    )
    assert expired_resp.status_code == 401


def test_logout_revokes_token(client: TestClient) -> None:
    headers, _ = register_user_and_get_headers(client)
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 200

    logout_resp = client.post("/api/v1/auth/logout", headers=headers)
    assert logout_resp.status_code == 204

    after_logout = client.get("/api/v1/auth/me", headers=headers)
    assert after_logout.status_code == 401


def test_update_profile_and_preferences(client: TestClient) -> None:
    headers, reg_data = register_user_and_get_headers(client, email="prof@example.com")
    assert reg_data["user"]["overdue_notifications"] is True
    register_user_and_get_headers(client, full_name="Other User", email="other@example.com")

    patch_ok = client.patch(
        "/api/v1/auth/me",
        headers=headers,
        json={
            "full_name": "Alice Martin",
            "compact_mode": True,
            "show_completed_in_dashboard": False,
            "overdue_notifications": False,
        },
    )
    assert patch_ok.status_code == 200
    data = patch_ok.json()
    assert data["full_name"] == "Alice Martin"
    assert data["compact_mode"] is True
    assert data["show_completed_in_dashboard"] is False
    assert data["overdue_notifications"] is False

    conflict = client.patch(
        "/api/v1/auth/me",
        headers=headers,
        json={"email": "other@example.com"},
    )
    assert conflict.status_code == 409
