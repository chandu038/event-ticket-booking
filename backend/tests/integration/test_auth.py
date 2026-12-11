from pwdlib import PasswordHash
from sqlalchemy import select

from app.models.user import User
import pytest

def test_user_can_register_successfully(client):
    payload = {
        "name": "Test User",
        "email": "user@example.com",
        "password": "SecurePass123!",
    }

    response = client.post(
        "/api/auth/register",
        json=payload,
    )

    assert response.status_code == 201

    data = response.json()

    assert data["id"] is not None
    assert data["name"] == payload["name"]
    assert data["email"] == payload["email"]
    assert data["role"] == "customer"
    assert "password" not in data
def test_user_cannot_register_with_duplicate_email(client):
    payload = {
        "name": "Test User",
        "email": "user@example.com",
        "password": "SecurePass123!",
    }

    first_response = client.post(
        "/api/auth/register",
        json=payload,
    )

    assert first_response.status_code == 201

    second_response = client.post(
        "/api/auth/register",
        json=payload,
    )

    assert second_response.status_code == 409
    assert second_response.json() == {
        "detail": "Email already registered"
    }
def test_registered_user_is_stored_with_hashed_password(
    client, db_session
):
    payload = {
        "name": "Test User",
        "email": "secure@example.com",
        "password": "SecurePass123!",
    }

    response = client.post(
        "/api/auth/register",
        json=payload,
    )

    assert response.status_code == 201

    user = db_session.execute(
        select(User).where(User.email == payload["email"])
    ).scalar_one()

    assert user.id == response.json()["id"]
    assert user.name == payload["name"]
    assert user.email == payload["email"]
    assert user.role == "customer"

    assert user.password_hash != payload["password"]
    assert user.password_hash.startswith("$argon2id$")

    assert PasswordHash.recommended().verify(
        payload["password"],
        user.password_hash,
    )

    assert "password" not in response.json()
    assert "password_hash" not in response.json()
@pytest.mark.parametrize(
    "invalid_email",
    [
        "invalid-email",
        "user@",
        "@example.com",
        "user@example",
        "",
    ],
)
def test_user_cannot_register_with_invalid_email(
    client, invalid_email
):
    payload = {
        "name": "Test User",
        "email": invalid_email,
        "password": "SecurePass123!",
    }

    response = client.post(
        "/api/auth/register",
        json=payload,
    )

    assert response.status_code == 422

    errors = response.json()["detail"]

    assert any(
        error["loc"] == ["body", "email"]
        for error in errors
    )