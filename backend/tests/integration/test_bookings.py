
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from app.repositories.event import EventRepository


def test_customer_can_view_own_bookings(client, db_session):
    repository = EventRepository(db_session)

    event = repository.create(
        code="EVT_MY_BOOKINGS_001",
        name="Music Festival",
        venue="Hyderabad Stadium",
        category="concert",
        date_time=datetime.now(timezone.utc) + timedelta(days=30),
        ticket_price=Decimal("500.00"),
        total_seats=100,
    )

    registration = client.post(
        "/api/auth/register",
        json={
            "name": "My Bookings Customer",
            "email": "mybookings@example.com",
            "password": "Secure@123",
        },
    )
    assert registration.status_code == 201

    login = client.post(
        "/api/auth/login",
        json={
            "email": "mybookings@example.com",
            "password": "Secure@123",
        },
    )
    assert login.status_code == 200
    token = login.json()["access_token"]

    booking_response = client.post(
        f"/api/events/{event.id}/book",
        json={"ticket_count": 2},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert booking_response.status_code == 201

    response = client.get(
        "/api/bookings/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200

    bookings = response.json()
    assert len(bookings) == 1
    assert bookings[0]["id"] == booking_response.json()["id"]
    assert bookings[0]["ticket_count"] == 2
    assert bookings[0]["status"] == "confirmed"
