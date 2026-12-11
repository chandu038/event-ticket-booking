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