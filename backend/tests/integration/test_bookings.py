
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from app.repositories.event import EventRepository
import pytest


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

def test_customer_can_cancel_booking_and_restore_seats(client, db_session):
    from app.repositories.event import EventRepository

    repository = EventRepository(db_session)

    event = repository.create(
        code="EVT_CANCEL_001",
        name="Concert Cancellation Test",
        venue="Hyderabad Stadium",
        category="concert",
        date_time=datetime.now(timezone.utc) + timedelta(days=30),
        ticket_price=Decimal("500.00"),
        total_seats=100,
    )

    registration = client.post(
        "/api/auth/register",
        json={
            "name": "Cancellation Customer",
            "email": "cancelcustomer@example.com",
            "password": "Secure@123",
        },
    )
    assert registration.status_code == 201

    login = client.post(
        "/api/auth/login",
        json={
            "email": "cancelcustomer@example.com",
            "password": "Secure@123",
        },
    )
    assert login.status_code == 200

    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Book 2 tickets
    booking_response = client.post(
        f"/api/events/{event.id}/book",
        json={"ticket_count": 2},
        headers=headers,
    )
    assert booking_response.status_code == 201

    booking_id = booking_response.json()["id"]

    db_session.refresh(event)
    assert event.available_seats == 98

    # Cancel booking
    response = client.post(
        f"/api/bookings/{booking_id}/cancel",
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["status"] == "cancelled"

    # Confirm that seats are restored
    db_session.refresh(event)
    assert event.available_seats == 100


def test_customer_cannot_cancel_another_users_booking(client, db_session):
    repository = EventRepository(db_session)

    event = repository.create(
        code="EVT_CANCEL_SECURITY_001",
        name="Private Booking Concert",
        venue="Hyderabad Stadium",
        category="concert",
        date_time=datetime.now(timezone.utc) + timedelta(days=30),
        ticket_price=Decimal("500.00"),
        total_seats=100,
    )

    def register_and_login(name, email):
        registration = client.post(
            "/api/auth/register",
            json={
                "name": name,
                "email": email,
                "password": "Secure@123",
            },
        )
        assert registration.status_code == 201

        login = client.post(
            "/api/auth/login",
            json={
                "email": email,
                "password": "Secure@123",
            },
        )
        assert login.status_code == 200
        return {"Authorization": f"Bearer {login.json()['access_token']}"}

    # Customer A owns the booking.
    customer_a = register_and_login(
        "Customer A", "booking-owner@example.com"
    )

    # Customer B is a different authenticated user.
    customer_b = register_and_login(
        "Customer B", "booking-other@example.com"
    )

    booking_response = client.post(
        f"/api/events/{event.id}/book",
        json={"ticket_count": 2},
        headers=customer_a,
    )
    assert booking_response.status_code == 201

    booking_id = booking_response.json()["id"]

    # Customer B attempts to cancel Customer A's booking.
    response = client.post(
        f"/api/bookings/{booking_id}/cancel",
        headers=customer_b,
    )

    assert response.status_code == 404

    # Booking remains confirmed.
    owner_response = client.get(
        "/api/bookings/me",
        headers=customer_a,
    )
    assert owner_response.status_code == 200
    assert owner_response.json()[0]["status"] == "confirmed"

    # No seats were restored.
    db_session.refresh(event)
    assert event.available_seats == 98

def test_customer_cannot_cancel_booking_twice(client, db_session):
    repository = EventRepository(db_session)

    event = repository.create(
        code="EVT_DOUBLE_CANCEL_001",
        name="Double Cancellation Test",
        venue="Hyderabad Stadium",
        category="concert",
        date_time=datetime.now(timezone.utc) + timedelta(days=30),
        ticket_price=Decimal("500.00"),
        total_seats=100,
    )

    registration = client.post(
        "/api/auth/register",
        json={
            "name": "Double Cancel Customer",
            "email": "doublecancel@example.com",
            "password": "Secure@123",
        },
    )
    assert registration.status_code == 201

    login = client.post(
        "/api/auth/login",
        json={
            "email": "doublecancel@example.com",
            "password": "Secure@123",
        },
    )
    assert login.status_code == 200

    headers = {
        "Authorization": f"Bearer {login.json()['access_token']}"
    }

    booking_response = client.post(
        f"/api/events/{event.id}/book",
        json={"ticket_count": 2},
        headers=headers,
    )
    assert booking_response.status_code == 201

    booking_id = booking_response.json()["id"]

    # First cancellation succeeds
    first_response = client.post(
        f"/api/bookings/{booking_id}/cancel",
        headers=headers,
    )

    assert first_response.status_code == 200
    assert first_response.json()["status"] == "cancelled"

    db_session.refresh(event)
    assert event.available_seats == 100

    # Second cancellation must be rejected
    second_response = client.post(
        f"/api/bookings/{booking_id}/cancel",
        headers=headers,
    )

    assert second_response.status_code == 400
    assert second_response.json()["detail"] == "Booking already cancelled"

    # Seats must not increase beyond original capacity
    db_session.refresh(event)
    assert event.available_seats == 100

def test_customer_cannot_book_more_than_available_seats(client, db_session):
    repository = EventRepository(db_session)

    event = repository.create(
        code="EVT_OVERBOOK_001",
        name="Limited Seats Concert",
        venue="Hyderabad Stadium",
        category="concert",
        date_time=datetime.now(timezone.utc) + timedelta(days=30),
        ticket_price=Decimal("500.00"),
        total_seats=2,
    )

    registration = client.post(
        "/api/auth/register",
        json={
            "name": "Overbooking Customer",
            "email": "overbooking@example.com",
            "password": "Secure@123",
        },
    )
    assert registration.status_code == 201

    login = client.post(
        "/api/auth/login",
        json={
            "email": "overbooking@example.com",
            "password": "Secure@123",
        },
    )
    assert login.status_code == 200

    headers = {
        "Authorization": f"Bearer {login.json()['access_token']}"
    }

    # Only 2 seats exist; customer attempts to book 3.
    response = client.post(
        f"/api/events/{event.id}/book",
        json={"ticket_count": 3},
        headers=headers,
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Not enough available seats"

    # Rejected booking must not deduct any seats.
    db_session.refresh(event)
    assert event.available_seats == 2

    # No booking should have been created.
    bookings_response = client.get(
        "/api/bookings/me",
        headers=headers,
    )

    assert bookings_response.status_code == 200
    assert bookings_response.json() == []

def test_customer_cannot_book_started_event(client, db_session):
    repository = EventRepository(db_session)

    event = repository.create(
        code="EVT_STARTED_001",
        name="Already Started Concert",
        venue="Hyderabad Stadium",
        category="concert",
        date_time=datetime.now(timezone.utc) - timedelta(hours=2),
        ticket_price=Decimal("500.00"),
        total_seats=100,
    )

    registration = client.post(
        "/api/auth/register",
        json={
            "name": "Started Event Customer",
            "email": "startedevent@example.com",
            "password": "Secure@123",
        },
    )
    assert registration.status_code == 201

    login = client.post(
        "/api/auth/login",
        json={
            "email": "startedevent@example.com",
            "password": "Secure@123",
        },
    )
    assert login.status_code == 200

    headers = {
        "Authorization": f"Bearer {login.json()['access_token']}"
    }

    response = client.post(
        f"/api/events/{event.id}/book",
        json={"ticket_count": 2},
        headers=headers,
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Cannot book an event that has started"

    # Event seats must remain unchanged.
    db_session.refresh(event)
    assert event.available_seats == 100

    # No booking should be created.
    bookings_response = client.get(
        "/api/bookings/me",
        headers=headers,
    )

    assert bookings_response.status_code == 200
    assert bookings_response.json() == []


def test_customer_cannot_cancel_booking_after_event_starts(client, db_session):
    from app.models.event import Event

    repository = EventRepository(db_session)

    event = repository.create(
        code="EVT_LATE_CANCEL_001",
        name="Cancellation Deadline Concert",
        venue="Hyderabad Stadium",
        category="concert",
        date_time=datetime.now(timezone.utc) + timedelta(days=30),
        ticket_price=Decimal("500.00"),
        total_seats=100,
    )

    registration = client.post(
        "/api/auth/register",
        json={
            "name": "Late Cancellation Customer",
            "email": "latecancel@example.com",
            "password": "Secure@123",
        },
    )
    assert registration.status_code == 201

    login = client.post(
        "/api/auth/login",
        json={
            "email": "latecancel@example.com",
            "password": "Secure@123",
        },
    )
    assert login.status_code == 200

    headers = {
        "Authorization": f"Bearer {login.json()['access_token']}"
    }

    # Book tickets while the event is upcoming.
    booking_response = client.post(
        f"/api/events/{event.id}/book",
        json={"ticket_count": 2},
        headers=headers,
    )
    assert booking_response.status_code == 201

    booking_id = booking_response.json()["id"]

    # Simulate the event having started.
    event.date_time = datetime.now(timezone.utc) - timedelta(hours=1)
    db_session.commit()

    # Cancellation must now be rejected.
    response = client.post(
        f"/api/bookings/{booking_id}/cancel",
        headers=headers,
    )

    assert response.status_code == 400
    assert response.json()["detail"] == (
        "Cannot cancel a booking after the event starts"
    )

    # Booking remains confirmed.
    my_bookings = client.get(
        "/api/bookings/me",
        headers=headers,
    )
    assert my_bookings.status_code == 200
    assert my_bookings.json()[0]["status"] == "confirmed"

    # No seats should be restored.
    db_session.refresh(event)
    assert event.available_seats == 98


def test_customer_can_book_using_tickets_field(client, db_session):
    repository = EventRepository(db_session)

    event = repository.create(
        code="EVT_TICKETS_FIELD_001",
        name="Ticket Format Test",
        venue="Hyderabad Stadium",
        category="concert",
        date_time=datetime.now(timezone.utc) + timedelta(days=30),
        ticket_price=Decimal("500.00"),
        total_seats=100,
    )

    registration = client.post(
        "/api/auth/register",
        json={
            "name": "Ticket Format Customer",
            "email": "ticketformat@example.com",
            "password": "Secure@123",
        },
    )
    assert registration.status_code == 201

    login = client.post(
        "/api/auth/login",
        json={
            "email": "ticketformat@example.com",
            "password": "Secure@123",
        },
    )
    assert login.status_code == 200

    headers = {
        "Authorization": f"Bearer {login.json()['access_token']}"
    }

    response = client.post(
        f"/api/events/{event.id}/book",
        json={"tickets": 2},
        headers=headers,
    )

    assert response.status_code == 201
    assert response.json()["ticket_count"] == 2
    assert Decimal(str(response.json()["total_price"])) == Decimal("1000.00")

    db_session.refresh(event)
    assert event.available_seats == 98

@pytest.mark.parametrize(
    "invalid_tickets",
    [0, -1, 1.5, "2", None, True],
)
def test_booking_rejects_invalid_ticket_quantities(
    client, db_session, invalid_tickets
):
    repository = EventRepository(db_session)

    event = repository.create(
        code="EVT_INVALID_TICKETS_001",
        name="Ticket Validation Concert",
        venue="Hyderabad Stadium",
        category="concert",
        date_time=datetime.now(timezone.utc) + timedelta(days=30),
        ticket_price=Decimal("500.00"),
        total_seats=100,
    )

    registration = client.post(
        "/api/auth/register",
        json={
            "name": "Ticket Validation Customer",
            "email": "invalidtickets@example.com",
            "password": "Secure@123",
        },
    )
    assert registration.status_code == 201

    login = client.post(
        "/api/auth/login",
        json={
            "email": "invalidtickets@example.com",
            "password": "Secure@123",
        },
    )
    assert login.status_code == 200

    headers = {
        "Authorization": f"Bearer {login.json()['access_token']}"
    }

    response = client.post(
        f"/api/events/{event.id}/book",
        json={"tickets": invalid_tickets},
        headers=headers,
    )

    assert response.status_code == 422

    # Invalid booking must not change available seats.
    db_session.refresh(event)
    assert event.available_seats == 100

    # Invalid booking must not create a booking record.
    bookings_response = client.get(
        "/api/bookings/me",
        headers=headers,
    )

    assert bookings_response.status_code == 200
    assert bookings_response.json() == []

def test_customers_can_only_view_their_own_bookings(client, db_session):
    repository = EventRepository(db_session)

    event = repository.create(
        code="EVT_BOOKING_ISOLATION_001",
        name="Booking Isolation Concert",
        venue="Hyderabad Stadium",
        category="concert",
        date_time=datetime.now(timezone.utc) + timedelta(days=30),
        ticket_price=Decimal("500.00"),
        total_seats=100,
    )

    def register_and_login(name, email):
        registration = client.post(
            "/api/auth/register",
            json={
                "name": name,
                "email": email,
                "password": "Secure@123",
            },
        )
        assert registration.status_code == 201

        login = client.post(
            "/api/auth/login",
            json={
                "email": email,
                "password": "Secure@123",
            },
        )
        assert login.status_code == 200

        return {
            "Authorization": f"Bearer {login.json()['access_token']}"
        }

    # Create two separate customers.
    customer_a = register_and_login(
        "Customer A", "isolation-a@example.com"
    )
    customer_b = register_and_login(
        "Customer B", "isolation-b@example.com"
    )

    # Customer A books two tickets.
    booking_a = client.post(
        f"/api/events/{event.id}/book",
        json={"tickets": 2},
        headers=customer_a,
    )
    assert booking_a.status_code == 201

    # Customer B books three tickets.
    booking_b = client.post(
        f"/api/events/{event.id}/book",
        json={"tickets": 3},
        headers=customer_b,
    )
    assert booking_b.status_code == 201

    # Customer A sees only their own booking.
    response_a = client.get(
        "/api/bookings/me",
        headers=customer_a,
    )

    assert response_a.status_code == 200
    assert len(response_a.json()) == 1
    assert response_a.json()[0]["id"] == booking_a.json()["id"]
    assert response_a.json()[0]["user_id"] == booking_a.json()["user_id"]

    # Customer B sees only their own booking.
    response_b = client.get(
        "/api/bookings/me",
        headers=customer_b,
    )

    assert response_b.status_code == 200
    assert len(response_b.json()) == 1
    assert response_b.json()[0]["id"] == booking_b.json()["id"]
    assert response_b.json()[0]["user_id"] == booking_b.json()["user_id"]

    # Both bookings must belong to different customers.
    assert booking_a.json()["user_id"] != booking_b.json()["user_id"]

    # Both bookings must remain confirmed.
    assert response_a.json()[0]["status"] == "confirmed"
    assert response_b.json()[0]["status"] == "confirmed"

    # Five seats were booked altogether.
    db_session.refresh(event)
    assert event.available_seats == 95

@pytest.mark.parametrize(
    "method,endpoint",
    [
        ("POST", "/api/events/999999/book"),
        ("GET", "/api/bookings/me"),
        ("POST", "/api/bookings/999999/cancel"),
    ],
)
def test_unauthenticated_users_cannot_access_booking_endpoints(
    client, method, endpoint
):
    if method == "POST" and endpoint.endswith("/book"):
        response = client.post(
            endpoint,
            json={"tickets": 2},
        )

    elif method == "POST":
        response = client.post(endpoint)

    else:
        response = client.get(endpoint)

    assert response.status_code == 401

