from pwdlib import PasswordHash
from sqlalchemy import select

from app.models.user import User
import pytest
import jwt
from app.core.config import settings

def test_user_can_register_successfully(client):
    payload = {
        "name": "Test User",
        "email": "user@example.com",
        "password": "Secure@123",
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
        "password": "Secure@123",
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
        "password": "Secure@123",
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
        "password": "Secure@123",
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
@pytest.mark.parametrize(
    "invalid_password",
    [
        "",
        "Pass@12",
        "Password@1234",
        "password@123",
        "PASSWORD@123",
        "Password@abc",
        "Password1234",
    ],
)
def test_user_cannot_register_with_invalid_password(
    client, invalid_password
):
    payload = {
        "name": "Test User",
        "email": "user@example.com",
        "password": invalid_password,
    }

    response = client.post(
        "/api/auth/register",
        json=payload,
    )

    assert response.status_code == 422

    errors = response.json()["detail"]

    assert any(
        error["loc"] == ["body", "password"]
        for error in errors
    )
@pytest.mark.parametrize(
    "valid_password",
    [
        "Pass@123",
        "Secure@123",
        "Password@123",
    ],
)
def test_user_can_register_with_valid_password(
    client, valid_password
):
    payload = {
        "name": "Test User",
        "email": "user@example.com",
        "password": valid_password,
    }

    response = client.post(
        "/api/auth/register",
        json=payload,
    )

    assert response.status_code == 201

@pytest.mark.parametrize(
    "missing_field",
    ["name", "email", "password"],
)
def test_user_cannot_register_with_missing_field(
    client, missing_field
):
    payload = {
        "name": "Test User",
        "email": "user@example.com",
        "password": "Secure@123",
    }

    payload.pop(missing_field)

    response = client.post(
        "/api/auth/register",
        json=payload,
    )

    assert response.status_code == 422

    errors = response.json()["detail"]

    assert any(
        error["loc"] == ["body", missing_field]
        and error["type"] == "missing"
        for error in errors
    )


def test_user_cannot_register_with_empty_name(client):
    payload = {
        "name": "",
        "email": "user@example.com",
        "password": "Secure@123",
    }

    response = client.post(
        "/api/auth/register",
        json=payload,
    )

    assert response.status_code == 422

    assert any(
        error["loc"] == ["body", "name"]
        for error in response.json()["detail"]
    )


def test_user_cannot_register_with_empty_body(client):
    response = client.post(
        "/api/auth/register",
        json={},
    )

    assert response.status_code == 422

    missing_fields = {
        error["loc"][-1]
        for error in response.json()["detail"]
        if error["type"] == "missing"
    }

    assert missing_fields == {"name", "email", "password"}

def test_user_cannot_register_as_admin(client, db_session):
    payload = {
        "name": "Test User",
        "email": "user@example.com",
        "password": "Secure@123",
        "role": "admin",
    }

    response = client.post(
        "/api/auth/register",
        json=payload,
    )

    assert response.status_code == 201
    assert response.json()["role"] == "customer"

    user = db_session.execute(
        select(User).where(User.email == payload["email"])
    ).scalar_one()

    assert user.role == "customer"
@pytest.mark.parametrize(
    "payload",
    [
        {
            "name": "Test User",
            "email": "user@example.com",
            "password": "password@123",
        },
        {
            "name": "Test User",
            "email": "user@example.com",
            "password": "Pass@1",
        },
        {
            "email": "user@example.com",
            "password": "Secure@123",
        },
        {
            "name": "Test User",
            "email": "invalid-email",
            "password": "Secure@123",
        },
    ],
)
def test_validation_errors_do_not_expose_password(
    client, payload
):
    response = client.post(
        "/api/auth/register",
        json=payload,
    )

    assert response.status_code == 422
    assert payload["password"] not in response.text

    errors = response.json()["detail"]

    assert all("input" not in error for error in errors)

def test_registered_user_can_login_successfully(client):
    registration_payload = {
        "name": "Test User",
        "email": "user@example.com",
        "password": "Secure@123",
    }

    registration_response = client.post(
        "/api/auth/register",
        json=registration_payload,
    )

    assert registration_response.status_code == 201

    login_payload = {
        "email": registration_payload["email"],
        "password": registration_payload["password"],
    }

    response = client.post(
        "/api/auth/login",
        json=login_payload,
    )

    assert response.status_code == 200

    data = response.json()

    assert "access_token" in data
    assert isinstance(data["access_token"], str)
    assert data["access_token"]
    assert data["token_type"] == "bearer"
    assert "password" not in data
    assert "password_hash" not in data
def test_user_cannot_login_with_incorrect_password(client):
    registration_payload = {
        "name": "Test User",
        "email": "user@example.com",
        "password": "Secure@123",
    }

    registration_response = client.post(
        "/api/auth/register",
        json=registration_payload,
    )

    assert registration_response.status_code == 201

    login_payload = {
        "email": registration_payload["email"],
        "password": "Wrong@123",
    }

    response = client.post(
        "/api/auth/login",
        json=login_payload,
    )

    assert response.status_code == 401

    data = response.json()

    assert data == {
        "detail": "Invalid email or password"
    }

    assert "access_token" not in data
    assert "password_hash" not in data
    assert login_payload["password"] not in response.text
    assert response.headers["WWW-Authenticate"] == "Bearer"
def test_user_cannot_login_with_unregistered_email(client):
    login_payload = {
        "email": "unknown@example.com",
        "password": "Secure@123",
    }

    response = client.post(
        "/api/auth/login",
        json=login_payload,
    )

    assert response.status_code == 401

    data = response.json()

    assert data == {
        "detail": "Invalid email or password"
    }

    assert "access_token" not in data
    assert "password_hash" not in data
    assert login_payload["password"] not in response.text
    assert response.headers["WWW-Authenticate"] == "Bearer"
def test_login_returns_valid_signed_jwt(client):
    registration_payload = {
        "name": "Test User",
        "email": "user@example.com",
        "password": "Secure@123",
    }

    registration_response = client.post(
        "/api/auth/register",
        json=registration_payload,
    )

    assert registration_response.status_code == 201

    user_id = registration_response.json()["id"]

    login_response = client.post(
        "/api/auth/login",
        json={
            "email": registration_payload["email"],
            "password": registration_payload["password"],
        },
    )

    assert login_response.status_code == 200

    token = login_response.json()["access_token"]

    header = jwt.get_unverified_header(token)

    assert header["alg"] == settings.jwt_algorithm

    payload = jwt.decode(
        token,
        settings.jwt_secret_key,
        algorithms=[settings.jwt_algorithm],
        options={
            "require": ["sub", "iat", "exp"]
        },
    )

    assert payload["sub"] == str(user_id)

    assert isinstance(payload["iat"], int)
    assert isinstance(payload["exp"], int)

    assert payload["exp"] > payload["iat"]

    assert payload["exp"] - payload["iat"] == (
        settings.jwt_access_token_expire_minutes * 60
    )

    assert "password" not in payload
    assert "password_hash" not in payload
@pytest.mark.parametrize(
    "missing_field",
    ["email", "password"],
)
def test_user_cannot_login_with_missing_field(
    client, missing_field
):
    payload = {
        "email": "user@example.com",
        "password": "Secure@123",
    }

    payload.pop(missing_field)

    response = client.post(
        "/api/auth/login",
        json=payload,
    )

    assert response.status_code == 422

    errors = response.json()["detail"]

    assert any(
        error["loc"] == ["body", missing_field]
        and error["type"] == "missing"
        for error in errors
    )
def test_user_cannot_login_with_empty_body(client):
    response = client.post(
        "/api/auth/login",
        json={},
    )

    assert response.status_code == 422

    missing_fields = {
        error["loc"][-1]
        for error in response.json()["detail"]
        if error["type"] == "missing"
    }

    assert missing_fields == {"email", "password"}
@pytest.mark.parametrize(
    "field, invalid_value",
    [
        ("email", "invalid-email"),
        ("email", ""),
        ("email", "user@"),
        ("password", ""),
    ],
)
def test_user_cannot_login_with_invalid_input(
    client, field, invalid_value
):
    payload = {
        "email": "user@example.com",
        "password": "Secure@123",
    }

    payload[field] = invalid_value

    response = client.post(
        "/api/auth/login",
        json=payload,
    )

    assert response.status_code == 422

    errors = response.json()["detail"]

    assert any(
        error["loc"] == ["body", field]
        for error in errors
    )
@pytest.mark.parametrize(
    "payload",
    [
        {
            "email": "invalid-email",
            "password": "Secure@123",
        },
        {
            "password": "Secure@123",
        },
        {
            "email": "",
            "password": "Secure@123",
        },
        {
            "email": "user@",
            "password": "Private@456",
        },
    ],
)
def test_login_validation_errors_do_not_expose_password(
    client, payload
):
    response = client.post(
        "/api/auth/login",
        json=payload,
    )

    assert response.status_code == 422

    assert payload["password"] not in response.text
    assert "password_hash" not in response.text

    errors = response.json()["detail"]

    assert all(
        "input" not in error
        for error in errors
    )

    assert all(
        "ctx" not in error
        for error in errors
    )