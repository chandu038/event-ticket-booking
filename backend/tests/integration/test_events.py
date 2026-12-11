from app.services.admin import AdminService
from app.repositories.user import UserRepository
from app.schemas.user import UserRegister
import pytest

def test_admin_can_create_event(client, db_session):
    # Create an administrator in the test database
    service = AdminService(UserRepository(db_session))

    service.create_admin(
        UserRegister(
            name="Event Admin",
            email="admin@example.com",
            password="Secure@123",
        )
    )

    # Login to receive an access token
    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "admin@example.com",
            "password": "Secure@123",
        },
    )

    assert login_response.status_code == 200

    token = login_response.json()["access_token"]

    # Create an event as an administrator
    event_data = {
        "code": "EVT1001",
        "name": "Music Festival",
        "venue": "City Auditorium",
        "category": "concert",
        "date_time": "2027-01-15T18:00:00+05:30",
        "ticket_price": "499.00",
        "total_seats": 100,
    }

    response = client.post(
        "/api/events",
        json=event_data,
        headers={
            "Authorization": f"Bearer {token}"
        },
    )

    assert response.status_code == 201

    created_event = response.json()

    assert created_event["id"] is not None
    assert created_event["code"] == "EVT1001"
    assert created_event["name"] == "Music Festival"
    assert created_event["venue"] == "City Auditorium"
    assert created_event["category"] == "concert"
    assert created_event["ticket_price"] == "499.00"
    assert created_event["total_seats"] == 100
    assert created_event["available_seats"] == 100
def test_admin_cannot_create_event_with_duplicate_code(
    client, db_session
):
    # Create administrator
    service = AdminService(UserRepository(db_session))

    service.create_admin(
        UserRegister(
            name="Event Admin",
            email="admin@example.com",
            password="Secure@123",
        )
    )

    # Login as administrator
    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "admin@example.com",
            "password": "Secure@123",
        },
    )

    assert login_response.status_code == 200

    token = login_response.json()["access_token"]

    headers = {
        "Authorization": f"Bearer {token}"
    }

    event_data = {
        "code": "EVT1001",
        "name": "Music Festival",
        "venue": "City Auditorium",
        "category": "concert",
        "date_time": "2027-01-15T18:00:00+05:30",
        "ticket_price": "499.00",
        "total_seats": 100,
    }

    # First event creation should succeed
    first_response = client.post(
        "/api/events",
        json=event_data,
        headers=headers,
    )

    assert first_response.status_code == 201

    # Creating another event with same code must fail
    second_response = client.post(
        "/api/events",
        json=event_data,
        headers=headers,
    )

    assert second_response.status_code == 409

    assert second_response.json() == {
        "detail": "Event code already exists"
    }
@pytest.mark.parametrize(
    "field, invalid_value",
    [
        ("code", ""),
        ("name", ""),
        ("venue", ""),
        ("category", "invalid-category"),
        ("date_time", "invalid-date"),
        ("date_time", "2027-01-15T18:00:00"),
        ("ticket_price", "-100.00"),
        ("total_seats", 0),
        ("total_seats", -5),
    ],
)
def test_admin_cannot_create_event_with_invalid_data(
    client, db_session, field, invalid_value
):
    # Create admin
    admin_service = AdminService(UserRepository(db_session))

    admin_service.create_admin(
        UserRegister(
            name="Event Admin",
            email="admin@example.com",
            password="Secure@123",
        )
    )

    # Login
    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "admin@example.com",
            "password": "Secure@123",
        },
    )

    assert login_response.status_code == 200

    token = login_response.json()["access_token"]

    # Valid event payload
    event_data = {
        "code": "EVT1001",
        "name": "Music Festival",
        "venue": "City Auditorium",
        "category": "concert",
        "date_time": "2027-01-15T18:00:00+05:30",
        "ticket_price": "499.00",
        "total_seats": 100,
    }

    # Make one field invalid
    event_data[field] = invalid_value

    response = client.post(
        "/api/events",
        json=event_data,
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 422

    errors = response.json()["detail"]

    assert any(
        error["loc"] == ["body", field]
        for error in errors
    )

def test_customer_cannot_create_event(client):
    # Register a normal customer
    registration_response = client.post(
        "/api/auth/register",
        json={
            "name": "Normal Customer",
            "email": "customer@example.com",
            "password": "Secure@123",
        },
    )

    assert registration_response.status_code == 201
    assert registration_response.json()["role"] == "customer"

    # Login as customer
    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "customer@example.com",
            "password": "Secure@123",
        },
    )

    assert login_response.status_code == 200

    token = login_response.json()["access_token"]

    event_data = {
        "code": "EVT2001",
        "name": "Music Concert",
        "venue": "Hyderabad Auditorium",
        "category": "concert",
        "date_time": "2027-01-15T18:00:00+05:30",
        "ticket_price": "499.00",
        "total_seats": 100,
    }

    # Customer attempts to create an event
    response = client.post(
        "/api/events",
        json=event_data,
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 403
    assert response.json() == {
        "detail": "Admin access required"
    }
def test_unauthenticated_user_cannot_create_event(client):
    event_data = {
        "code": "EVT2002",
        "name": "Technology Conference",
        "venue": "Hyderabad Convention Centre",
        "category": "conference",
        "date_time": "2027-02-20T10:00:00+05:30",
        "ticket_price": "999.00",
        "total_seats": 200,
    }

    # No Authorization header
    response = client.post(
        "/api/events",
        json=event_data,
    )

    assert response.status_code == 401

    assert response.json() == {
        "detail": "Invalid or missing authentication credentials"
    }

    assert response.headers["WWW-Authenticate"] == "Bearer"