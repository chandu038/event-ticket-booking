import base64
import json

import jwt
import pytest

from app.core.config import settings
from app.core.security import create_access_token
from app.models.user import User

def test_authenticated_user_can_access_own_profile(client):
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

    registered_user = registration_response.json()

    login_response = client.post(
        "/api/auth/login",
        json={
            "email": registration_payload["email"],
            "password": registration_payload["password"],
        },
    )

    assert login_response.status_code == 200

    token = login_response.json()["access_token"]

    response = client.get(
        "/api/auth/me",
        headers={
            "Authorization": f"Bearer {token}",
        },
    )

    assert response.status_code == 200

    assert response.json() == {
        "id": registered_user["id"],
        "name": registration_payload["name"],
        "email": registration_payload["email"],
        "role": "customer",
    }
def test_unauthenticated_user_cannot_access_profile(client):
    response = client.get("/api/auth/me")

    assert response.status_code == 401

    assert response.json() == {
        "detail": "Invalid or missing authentication credentials"
    }

    assert response.headers["WWW-Authenticate"] == "Bearer"

@pytest.mark.parametrize(
    "token",
    [
        "invalid-token",
        "abc.def.ghi",
        "not-a-jwt",
    ],
)
def test_malformed_token_is_rejected(client, token):
    response = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 401

    assert response.json() == {
        "detail": "Invalid or missing authentication credentials"
    }

    assert response.headers["WWW-Authenticate"] == "Bearer"

def test_token_signed_with_wrong_secret_is_rejected(client):
    registration_response = client.post(
        "/api/auth/register",
        json={
            "name": "Test User",
            "email": "user@example.com",
            "password": "Secure@123",
        },
    )

    assert registration_response.status_code == 201

    user_id = registration_response.json()["id"]

    valid_token = create_access_token(user_id)

    payload = jwt.decode(
        valid_token,
        settings.jwt_secret_key,
        algorithms=[settings.jwt_algorithm],
    )

    invalid_token = jwt.encode(
        payload,
        settings.jwt_secret_key + "-incorrect",
        algorithm=settings.jwt_algorithm,
    )

    response = client.get(
        "/api/auth/me",
        headers={
            "Authorization": f"Bearer {invalid_token}"
        },
    )

    assert response.status_code == 401

    assert response.json() == {
        "detail": "Invalid or missing authentication credentials"
    }

def test_tampered_token_is_rejected(client):
    registration_response = client.post(
        "/api/auth/register",
        json={
            "name": "Test User",
            "email": "user@example.com",
            "password": "Secure@123",
        },
    )

    assert registration_response.status_code == 201

    user_id = registration_response.json()["id"]

    valid_token = create_access_token(user_id)

    header, payload, signature = valid_token.split(".")

    decoded_payload = jwt.decode(
        valid_token,
        settings.jwt_secret_key,
        algorithms=[settings.jwt_algorithm],
    )

    decoded_payload["role"] = "admin"

    modified_payload = base64.urlsafe_b64encode(
        json.dumps(decoded_payload).encode()
    ).decode().rstrip("=")

    tampered_token = (
        f"{header}.{modified_payload}.{signature}"
    )

    response = client.get(
        "/api/auth/me",
        headers={
            "Authorization": f"Bearer {tampered_token}"
        },
    )

    assert response.status_code == 401

    assert response.json() == {
        "detail": "Invalid or missing authentication credentials"
    }
def test_expired_token_is_rejected(client, monkeypatch):
    registration_response = client.post(
        "/api/auth/register",
        json={
            "name": "Test User",
            "email": "user@example.com",
            "password": "Secure@123",
        },
    )

    assert registration_response.status_code == 201

    user_id = registration_response.json()["id"]

    monkeypatch.setattr(
        settings,
        "jwt_access_token_expire_minutes",
        -1,
    )

    expired_token = create_access_token(user_id)

    response = client.get(
        "/api/auth/me",
        headers={
            "Authorization": f"Bearer {expired_token}"
        },
    )

    assert response.status_code == 401

    assert response.json() == {
        "detail": "Invalid or missing authentication credentials"
    }

    assert response.headers["WWW-Authenticate"] == "Bearer"
@pytest.mark.parametrize(
    "missing_claim",
    ["sub", "iat", "exp"],
)
def test_token_with_missing_required_claim_is_rejected(
    client, missing_claim
):
    valid_token = create_access_token(user_id=1)

    payload = jwt.decode(
        valid_token,
        settings.jwt_secret_key,
        algorithms=[settings.jwt_algorithm],
    )

    payload.pop(missing_claim)

    invalid_token = jwt.encode(
        payload,
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )

    response = client.get(
        "/api/auth/me",
        headers={
            "Authorization": f"Bearer {invalid_token}"
        },
    )

    assert response.status_code == 401

    assert response.json() == {
        "detail": "Invalid or missing authentication credentials"
    }

    assert response.headers["WWW-Authenticate"] == "Bearer"
@pytest.mark.parametrize(
    "invalid_subject",
    [
        "abc",
        "0",
        "-1",
        "",
        "2147483648",
        123,
    ],
)
def test_token_with_invalid_subject_is_rejected(
    client, invalid_subject
):
    valid_token = create_access_token(user_id=1)

    payload = jwt.decode(
        valid_token,
        settings.jwt_secret_key,
        algorithms=[settings.jwt_algorithm],
    )

    payload["sub"] = invalid_subject

    invalid_token = jwt.encode(
        payload,
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )

    response = client.get(
        "/api/auth/me",
        headers={
            "Authorization": f"Bearer {invalid_token}"
        },
    )

    assert response.status_code == 401

    assert response.json() == {
        "detail": "Invalid or missing authentication credentials"
    }

    assert response.headers["WWW-Authenticate"] == "Bearer"
@pytest.mark.parametrize(
    "claim, invalid_value",
    [
        ("exp", "invalid-expiration"),
        ("iat", "invalid-issued-at"),
    ],
)
def test_token_with_invalid_timestamp_claim_is_rejected(
    client, claim, invalid_value
):
    valid_token = create_access_token(user_id=1)

    payload = jwt.decode(
        valid_token,
        settings.jwt_secret_key,
        algorithms=[settings.jwt_algorithm],
    )

    payload[claim] = invalid_value

    invalid_token = jwt.encode(
        payload,
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )

    response = client.get(
        "/api/auth/me",
        headers={
            "Authorization": f"Bearer {invalid_token}"
        },
    )

    assert response.status_code == 401

    assert response.json() == {
        "detail": "Invalid or missing authentication credentials"
    }

    assert response.headers["WWW-Authenticate"] == "Bearer"
def test_token_belonging_to_deleted_user_is_rejected(
    client, db_session
):
    registration_response = client.post(
        "/api/auth/register",
        json={
            "name": "Test User",
            "email": "user@example.com",
            "password": "Secure@123",
        },
    )

    assert registration_response.status_code == 201

    user_id = registration_response.json()["id"]

    token = create_access_token(user_id)

    user = db_session.get(User, user_id)

    assert user is not None

    db_session.delete(user)
    db_session.commit()

    assert db_session.get(User, user_id) is None

    response = client.get(
        "/api/auth/me",
        headers={
            "Authorization": f"Bearer {token}"
        },
    )

    assert response.status_code == 401

    assert response.json() == {
        "detail": "Invalid or missing authentication credentials"
    }

    assert response.headers["WWW-Authenticate"] == "Bearer"