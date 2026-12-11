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