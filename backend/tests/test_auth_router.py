"""
HTTP-level tests for /api/auth/* — real DB (TestClient against the real
app, same as tests/test_document_isolation.py), since session-cookie
behavior is exactly the kind of thing worth testing through the real HTTP
layer rather than by calling accounts.repository directly.
"""

from __future__ import annotations

import uuid
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from accounts.db_models import User
from app.main import app
from ingestion.db import get_session


def _unique_email() -> str:
    return f"auth-test-{uuid.uuid4().hex[:8]}@example.com"


@pytest.fixture
def cleanup_users() -> Iterator[list[str]]:
    ids: list[str] = []
    yield ids
    session = get_session()
    try:
        for uid in ids:
            user = session.get(User, uid)
            if user is not None:
                session.delete(user)
        session.commit()
    finally:
        session.close()


def test_register_sets_a_session_cookie_and_returns_user(cleanup_users: list[str]) -> None:
    client = TestClient(app)
    email = _unique_email()
    response = client.post(
        "/api/auth/register", json={"email": email, "password": "a-real-password"}
    )

    assert response.status_code == 201
    body = response.json()
    assert body["email"] == email
    assert body["document_llm_consent_given"] is False
    assert "lexora_session" in response.cookies
    cleanup_users.append(body["user_id"])


def test_duplicate_email_registration_is_rejected(cleanup_users: list[str]) -> None:
    client = TestClient(app)
    email = _unique_email()
    first = client.post("/api/auth/register", json={"email": email, "password": "a-real-password"})
    cleanup_users.append(first.json()["user_id"])

    second = client.post(
        "/api/auth/register", json={"email": email, "password": "different-password"}
    )
    assert second.status_code == 409


def test_login_with_wrong_password_is_rejected(cleanup_users: list[str]) -> None:
    client = TestClient(app)
    email = _unique_email()
    reg = client.post("/api/auth/register", json={"email": email, "password": "right-password"})
    cleanup_users.append(reg.json()["user_id"])

    login = TestClient(app).post(
        "/api/auth/login", json={"email": email, "password": "wrong-password"}
    )
    assert login.status_code == 401


def test_login_with_correct_password_succeeds(cleanup_users: list[str]) -> None:
    client = TestClient(app)
    email = _unique_email()
    reg = client.post("/api/auth/register", json={"email": email, "password": "right-password"})
    cleanup_users.append(reg.json()["user_id"])

    login = TestClient(app).post(
        "/api/auth/login", json={"email": email, "password": "right-password"}
    )
    assert login.status_code == 200
    assert login.json()["email"] == email


def test_me_requires_authentication() -> None:
    response = TestClient(app).get("/api/auth/me")
    assert response.status_code == 401


def test_me_returns_current_user_when_authenticated(cleanup_users: list[str]) -> None:
    client = TestClient(app)
    email = _unique_email()
    reg = client.post("/api/auth/register", json={"email": email, "password": "a-real-password"})
    cleanup_users.append(reg.json()["user_id"])

    me = client.get("/api/auth/me")
    assert me.status_code == 200
    assert me.json()["email"] == email


def test_logout_invalidates_the_session(cleanup_users: list[str]) -> None:
    client = TestClient(app)
    email = _unique_email()
    reg = client.post("/api/auth/register", json={"email": email, "password": "a-real-password"})
    cleanup_users.append(reg.json()["user_id"])

    logout = client.post("/api/auth/logout")
    assert logout.status_code == 204

    me = client.get("/api/auth/me")
    assert me.status_code == 401
