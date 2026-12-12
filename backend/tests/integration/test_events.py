from app.services.admin import AdminService
from app.repositories.user import UserRepository
from app.schemas.user import UserRegister
import pytest
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from app.repositories.event import EventRepository
from app.models.event import Event
from sqlalchemy import select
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

def test_authenticated_user_can_view_upcoming_events(client, db_session):
    from app.repositories.event import EventRepository
    from datetime import datetime, timezone
    from decimal import Decimal

    # Create an upcoming event directly in the test database
    repository = EventRepository(db_session)

    repository.create(
        code="EVT3001",
        name="Hyderabad Music Festival",
        venue="Hyderabad Auditorium",
        category="concert",
        date_time=datetime(2027, 6, 15, 18, 0, tzinfo=timezone.utc),
        ticket_price=Decimal("599.00"),
        total_seats=150,
    )

    # Register a customer
    registration = client.post(
        "/api/auth/register",
        json={
            "name": "Test Customer",
            "email": "customer@example.com",
            "password": "Secure@123",
        },
    )
    assert registration.status_code == 201

    # Login as customer
    login = client.post(
        "/api/auth/login",
        json={
            "email": "customer@example.com",
            "password": "Secure@123",
        },
    )
    assert login.status_code == 200

    token = login.json()["access_token"]

    # Request upcoming events with JWT
    response = client.get(
        "/api/events",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200

    events = response.json()

    assert isinstance(events, list)
    assert len(events) == 1
    assert events[0]["code"] == "EVT3001"
    assert events[0]["available_seats"] == 150

def test_unauthenticated_user_cannot_view_events(client):
    response = client.get("/api/events")

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"
def test_past_events_are_excluded_from_upcoming_list(client, db_session):
    repository = EventRepository(db_session)

    now = datetime.now(timezone.utc)

    # Create a past event
    repository.create(
        code="EVT4001",
        name="Past Music Festival",
        venue="Hyderabad Auditorium",
        category="concert",
        date_time=now - timedelta(days=2),
        ticket_price=Decimal("499.00"),
        total_seats=100,
    )

    # Create an upcoming event
    repository.create(
        code="EVT4002",
        name="Upcoming Technology Conference",
        venue="Hyderabad Convention Centre",
        category="conference",
        date_time=now + timedelta(days=30),
        ticket_price=Decimal("999.00"),
        total_seats=200,
    )

    # Register customer
    registration = client.post(
        "/api/auth/register",
        json={
            "name": "Test Customer",
            "email": "customer@example.com",
            "password": "Secure@123",
        },
    )
    assert registration.status_code == 201

    # Login customer
    login = client.post(
        "/api/auth/login",
        json={
            "email": "customer@example.com",
            "password": "Secure@123",
        },
    )
    assert login.status_code == 200

    token = login.json()["access_token"]

    # Fetch upcoming events
    response = client.get(
        "/api/events",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200

    events = response.json()
    event_codes = [event["code"] for event in events]

    assert "EVT4001" not in event_codes
    assert "EVT4002" in event_codes
    assert len(events) == 1
def test_upcoming_events_are_sorted_by_date(client, db_session):
    from datetime import datetime, timedelta, timezone
    from decimal import Decimal
    from app.repositories.event import EventRepository

    repository = EventRepository(db_session)
    now = datetime.now(timezone.utc)

    # Intentionally insert events in the wrong order
    for code, days in [
        ("EVT_LATE", 30),
        ("EVT_EARLY", 5),
        ("EVT_MIDDLE", 15),
    ]:
        repository.create(
            code=code,
            name=f"Event {code}",
            venue="Hyderabad Auditorium",
            category="concert",
            date_time=now + timedelta(days=days),
            ticket_price=Decimal("499.00"),
            total_seats=100,
        )

    # Register a customer
    registration = client.post(
        "/api/auth/register",
        json={
            "name": "Test Customer",
            "email": "customer@example.com",
            "password": "Secure@123",
        },
    )
    assert registration.status_code == 201

    # Login as customer
    login = client.post(
        "/api/auth/login",
        json={
            "email": "customer@example.com",
            "password": "Secure@123",
        },
    )
    assert login.status_code == 200

    token = login.json()["access_token"]

    # Fetch upcoming events
    response = client.get(
        "/api/events",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200

    events = response.json()
    event_codes = [event["code"] for event in events]

    assert event_codes == [
        "EVT_EARLY",
        "EVT_MIDDLE",
        "EVT_LATE",
    ]
def test_authenticated_user_can_search_events_by_name(
    client, db_session
):
    from datetime import datetime, timedelta, timezone
    from decimal import Decimal

    from app.repositories.event import EventRepository

    repository = EventRepository(db_session)
    future_date = datetime.now(timezone.utc) + timedelta(days=30)

    # Create two events
    repository.create(
        code="EVT_SEARCH_001",
        name="Hyderabad Music Festival",
        venue="City Auditorium",
        category="concert",
        date_time=future_date,
        ticket_price=Decimal("499.00"),
        total_seats=100,
    )

    repository.create(
        code="EVT_SEARCH_002",
        name="Technology Conference",
        venue="Convention Centre",
        category="conference",
        date_time=future_date,
        ticket_price=Decimal("999.00"),
        total_seats=200,
    )

    # Register customer
    registration = client.post(
        "/api/auth/register",
        json={
            "name": "Search Customer",
            "email": "search@example.com",
            "password": "Secure@123",
        },
    )

    assert registration.status_code == 201

    # Login customer
    login = client.post(
        "/api/auth/login",
        json={
            "email": "search@example.com",
            "password": "Secure@123",
        },
    )

    assert login.status_code == 200

    token = login.json()["access_token"]

    # Search using a partial event name
    response = client.get(
        "/api/events/search",
        params={"name": "music"},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200

    events = response.json()

    assert isinstance(events, list)
    assert len(events) == 1
    assert events[0]["code"] == "EVT_SEARCH_001"
    assert events[0]["name"] == "Hyderabad Music Festival"
def test_authenticated_user_can_search_events_by_venue(
    client, db_session
):
    from datetime import datetime, timedelta, timezone
    from decimal import Decimal

    from app.repositories.event import EventRepository

    repository = EventRepository(db_session)
    future_date = datetime.now(timezone.utc) + timedelta(days=30)

    repository.create(
        code="EVT_VENUE_001",
        name="Music Festival",
        venue="Hyderabad Auditorium",
        category="concert",
        date_time=future_date,
        ticket_price=Decimal("499.00"),
        total_seats=100,
    )

    repository.create(
        code="EVT_VENUE_002",
        name="Tech Conference",
        venue="Bangalore Convention Centre",
        category="conference",
        date_time=future_date,
        ticket_price=Decimal("999.00"),
        total_seats=200,
    )

    registration = client.post(
        "/api/auth/register",
        json={
            "name": "Venue Customer",
            "email": "venue@example.com",
            "password": "Secure@123",
        },
    )
    assert registration.status_code == 201

    login = client.post(
        "/api/auth/login",
        json={
            "email": "venue@example.com",
            "password": "Secure@123",
        },
    )
    assert login.status_code == 200

    token = login.json()["access_token"]

    response = client.get(
        "/api/events/search",
        params={"venue": "hyderabad"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200

    events = response.json()

    assert len(events) == 1
    assert events[0]["code"] == "EVT_VENUE_001"
    assert events[0]["venue"] == "Hyderabad Auditorium"
def test_authenticated_user_can_search_events_by_category(
    client, db_session
):
    from datetime import datetime, timedelta, timezone
    from decimal import Decimal

    from app.repositories.event import EventRepository

    repository = EventRepository(db_session)
    future_date = datetime.now(timezone.utc) + timedelta(days=30)

    # Create a concert event
    repository.create(
        code="EVT_CAT_001",
        name="Hyderabad Music Festival",
        venue="Hyderabad Auditorium",
        category="concert",
        date_time=future_date,
        ticket_price=Decimal("499.00"),
        total_seats=100,
    )

    # Create a conference event
    repository.create(
        code="EVT_CAT_002",
        name="Technology Conference",
        venue="Convention Centre",
        category="conference",
        date_time=future_date,
        ticket_price=Decimal("999.00"),
        total_seats=200,
    )

    # Register customer
    registration = client.post(
        "/api/auth/register",
        json={
            "name": "Category Customer",
            "email": "category@example.com",
            "password": "Secure@123",
        },
    )

    assert registration.status_code == 201

    # Login customer
    login = client.post(
        "/api/auth/login",
        json={
            "email": "category@example.com",
            "password": "Secure@123",
        },
    )

    assert login.status_code == 200

    token = login.json()["access_token"]

    # Search by category
    response = client.get(
        "/api/events/search",
        params={"category": "concert"},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200

    events = response.json()

    assert isinstance(events, list)
    assert len(events) == 1

    assert events[0]["code"] == "EVT_CAT_001"
    assert events[0]["category"] == "concert"
def test_authenticated_user_can_search_events_by_date_range(
    client, db_session
):
    from datetime import datetime, timedelta, timezone
    from decimal import Decimal

    from app.repositories.event import EventRepository

    repository = EventRepository(db_session)
    now = datetime.now(timezone.utc)

    # Event inside the requested range
    repository.create(
        code="EVT_DATE_001",
        name="January Music Festival",
        venue="Hyderabad Auditorium",
        category="concert",
        date_time=now + timedelta(days=10),
        ticket_price=Decimal("499.00"),
        total_seats=100,
    )

    # Event outside the requested range
    repository.create(
        code="EVT_DATE_002",
        name="Future Technology Conference",
        venue="Convention Centre",
        category="conference",
        date_time=now + timedelta(days=60),
        ticket_price=Decimal("999.00"),
        total_seats=200,
    )

    # Register customer
    registration = client.post(
        "/api/auth/register",
        json={
            "name": "Date Customer",
            "email": "date@example.com",
            "password": "Secure@123",
        },
    )

    assert registration.status_code == 201

    # Login customer
    login = client.post(
        "/api/auth/login",
        json={
            "email": "date@example.com",
            "password": "Secure@123",
        },
    )

    assert login.status_code == 200

    token = login.json()["access_token"]

    # Search between 5 and 20 days from now
    response = client.get(
        "/api/events/search",
        params={
            "date_from": (
                now + timedelta(days=5)
            ).isoformat(),
            "date_to": (
                now + timedelta(days=20)
            ).isoformat(),
        },
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200

    events = response.json()

    assert isinstance(events, list)
    assert len(events) == 1
    assert events[0]["code"] == "EVT_DATE_001"
def test_authenticated_user_can_search_events_by_price_range(
    client, db_session
):
    from datetime import datetime, timedelta, timezone
    from decimal import Decimal

    from app.repositories.event import EventRepository

    repository = EventRepository(db_session)
    future_date = datetime.now(timezone.utc) + timedelta(days=30)

    # Event below price range
    repository.create(
        code="EVT_PRICE_001",
        name="Budget Concert",
        venue="City Auditorium",
        category="concert",
        date_time=future_date,
        ticket_price=Decimal("299.00"),
        total_seats=100,
    )

    # Event within price range
    repository.create(
        code="EVT_PRICE_002",
        name="Technology Conference",
        venue="Convention Centre",
        category="conference",
        date_time=future_date,
        ticket_price=Decimal("999.00"),
        total_seats=200,
    )

    # Event above price range
    repository.create(
        code="EVT_PRICE_003",
        name="Premium Music Festival",
        venue="Grand Arena",
        category="concert",
        date_time=future_date,
        ticket_price=Decimal("1999.00"),
        total_seats=150,
    )

    # Register customer
    registration = client.post(
        "/api/auth/register",
        json={
            "name": "Price Customer",
            "email": "price@example.com",
            "password": "Secure@123",
        },
    )

    assert registration.status_code == 201

    # Login customer
    login = client.post(
        "/api/auth/login",
        json={
            "email": "price@example.com",
            "password": "Secure@123",
        },
    )

    assert login.status_code == 200

    token = login.json()["access_token"]

    # Search between 500 and 1500
    response = client.get(
        "/api/events/search",
        params={
            "min_price": "500",
            "max_price": "1500",
        },
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200

    events = response.json()

    assert isinstance(events, list)
    assert len(events) == 1
    assert events[0]["code"] == "EVT_PRICE_002"
    assert events[0]["ticket_price"] == "999.00"
def test_authenticated_user_can_search_events_with_combined_filters(
    client, db_session
):
    from datetime import datetime, timedelta, timezone
    from decimal import Decimal
    from app.repositories.event import EventRepository

    repository = EventRepository(db_session)
    future_date = datetime.now(timezone.utc) + timedelta(days=30)

    # Matching category and price
    repository.create(
        code="EVT_COMBINED_001",
        name="Premium Music Concert",
        venue="Hyderabad Auditorium",
        category="concert",
        date_time=future_date,
        ticket_price=Decimal("999.00"),
        total_seats=100,
    )

    # Matching category, wrong price
    repository.create(
        code="EVT_COMBINED_002",
        name="Budget Music Concert",
        venue="City Arena",
        category="concert",
        date_time=future_date,
        ticket_price=Decimal("299.00"),
        total_seats=150,
    )

    # Matching price, wrong category
    repository.create(
        code="EVT_COMBINED_003",
        name="Technology Conference",
        venue="Convention Centre",
        category="conference",
        date_time=future_date,
        ticket_price=Decimal("999.00"),
        total_seats=200,
    )

    registration = client.post(
        "/api/auth/register",
        json={
            "name": "Combined Customer",
            "email": "combined@example.com",
            "password": "Secure@123",
        },
    )
    assert registration.status_code == 201

    login = client.post(
        "/api/auth/login",
        json={
            "email": "combined@example.com",
            "password": "Secure@123",
        },
    )
    assert login.status_code == 200

    token = login.json()["access_token"]

    response = client.get(
        "/api/events/search",
        params={
            "category": "concert",
            "min_price": "500",
            "max_price": "1500",
        },
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200

    events = response.json()
    assert len(events) == 1
    assert events[0]["code"] == "EVT_COMBINED_001"
def test_search_rejects_reversed_price_range(client):
    # Register customer
    registration = client.post(
        "/api/auth/register",
        json={
            "name": "Price Validation Customer",
            "email": "pricevalidation@example.com",
            "password": "Secure@123",
        },
    )

    assert registration.status_code == 201

    # Login
    login = client.post(
        "/api/auth/login",
        json={
            "email": "pricevalidation@example.com",
            "password": "Secure@123",
        },
    )

    assert login.status_code == 200

    token = login.json()["access_token"]

    # Minimum price exceeds maximum price
    response = client.get(
        "/api/events/search",
        params={
            "min_price": "1500",
            "max_price": "500",
        },
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 422
    assert response.json()["detail"] == (
        "min_price must be less than or equal to max_price"
    )
def test_admin_can_update_event(client, db_session):
    from datetime import datetime, timedelta, timezone
    from decimal import Decimal

    from app.repositories.event import EventRepository

    repository = EventRepository(db_session)

    event = repository.create(
        code="EVT_UPDATE_001",
        name="Old Event Name",
        venue="Old Venue",
        category="concert",
        date_time=datetime.now(timezone.utc) + timedelta(days=30),
        ticket_price=Decimal("499.00"),
        total_seats=100,
    )

    admin_service = AdminService(UserRepository(db_session))

    admin_service.create_admin(
        UserRegister(
            name="Update Admin",
            email="updateadmin@example.com",
            password="Secure@123",
        )
    )

    login = client.post(
        "/api/auth/login",
        json={
            "email": "updateadmin@example.com",
            "password": "Secure@123",
        },
    )

    assert login.status_code == 200

    token = login.json()["access_token"]

    response = client.put(
        f"/api/events/{event.id}",
        json={
            "code": "EVT_UPDATE_001",
            "name": "Updated Event Name",
            "venue": "New Venue",
            "category": "concert",
            "date_time": (
                datetime.now(timezone.utc) + timedelta(days=30)
            ).isoformat(),
            "ticket_price": "799.00",
            "total_seats": 100,
        },
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Updated Event Name"
    assert response.json()["venue"] == "New Venue"
    assert response.json()["ticket_price"] == "799.00"
def test_admin_can_delete_event(client, db_session):
    from datetime import datetime, timedelta, timezone
    from decimal import Decimal

    from app.repositories.event import EventRepository

    # Create an event
    repository = EventRepository(db_session)

    event = repository.create(
        code="EVT_DELETE_001",
        name="Event To Delete",
        venue="Hyderabad Auditorium",
        category="concert",
        date_time=datetime.now(timezone.utc) + timedelta(days=30),
        ticket_price=Decimal("499.00"),
        total_seats=100,
    )

    event_id = event.id

    # Create administrator
    admin_service = AdminService(UserRepository(db_session))

    admin_service.create_admin(
        UserRegister(
            name="Delete Admin",
            email="deleteadmin@example.com",
            password="Secure@123",
        )
    )

    # Login as administrator
    login = client.post(
        "/api/auth/login",
        json={
            "email": "deleteadmin@example.com",
            "password": "Secure@123",
        },
    )

    assert login.status_code == 200

    token = login.json()["access_token"]

    # Delete the event
    response = client.delete(
        f"/api/events/{event_id}",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 204

    # Confirm the event was deleted from PostgreSQL
    db_session.expire_all()

    deleted_event = db_session.get(Event, event_id)

    assert deleted_event is None
def test_admin_can_add_seats_to_event(client, db_session):
    from datetime import datetime, timedelta, timezone
    from decimal import Decimal

    from app.repositories.event import EventRepository

    repository = EventRepository(db_session)

    event = repository.create(
        code="EVT_SEATS_001",
        name="Concert With Extra Seats",
        venue="Hyderabad Stadium",
        category="concert",
        date_time=datetime.now(timezone.utc) + timedelta(days=30),
        ticket_price=Decimal("499.00"),
        total_seats=100,
    )

    admin_service = AdminService(UserRepository(db_session))
    admin_service.create_admin(
        UserRegister(
            name="Seats Admin",
            email="seatsadmin@example.com",
            password="Secure@123",
        )
    )

    login = client.post(
        "/api/auth/login",
        json={
            "email": "seatsadmin@example.com",
            "password": "Secure@123",
        },
    )

    assert login.status_code == 200
    token = login.json()["access_token"]

    response = client.post(
        f"/api/events/{event.id}/add-seats",
        json={"seats": 50},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200

    data = response.json()
    assert data["total_seats"] == 150
    assert data["available_seats"] == 150

    db_session.refresh(event)
    assert event.total_seats == 150
    assert event.available_seats == 150
def test_customer_can_book_tickets(client, db_session):
    from datetime import datetime, timedelta, timezone
    from decimal import Decimal

    from app.repositories.event import EventRepository

    repository = EventRepository(db_session)

    event = repository.create(
        code="EVT_BOOK_001",
        name="Music Concert",
        venue="Hyderabad Stadium",
        category="concert",
        date_time=datetime.now(timezone.utc) + timedelta(days=30),
        ticket_price=Decimal("500.00"),
        total_seats=100,
    )

    registration = client.post(
        "/api/auth/register",
        json={
            "name": "Booking Customer",
            "email": "bookingcustomer@example.com",
            "password": "Secure@123",
        },
    )
    assert registration.status_code == 201

    login = client.post(
        "/api/auth/login",
        json={
            "email": "bookingcustomer@example.com",
            "password": "Secure@123",
        },
    )
    assert login.status_code == 200

    token = login.json()["access_token"]

    response = client.post(
        f"/api/events/{event.id}/book",
        json={"ticket_count": 2},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 201

    booking = response.json()
    assert booking["ticket_count"] == 2
    assert Decimal(str(booking["total_price"])) == Decimal("1000.00")
    assert booking["status"] == "confirmed"

    db_session.refresh(event)
    assert event.available_seats == 98

def test_admin_cannot_delete_event_with_bookings(client, db_session):
    from datetime import datetime, timedelta, timezone
    from decimal import Decimal

    from app.repositories.event import EventRepository
    from app.models.event import Event

    repository = EventRepository(db_session)

    event = repository.create(
        code="EVT_BOOKED_DELETE_001",
        name="Booked Concert",
        venue="Hyderabad Stadium",
        category="concert",
        date_time=datetime.now(timezone.utc) + timedelta(days=30),
        ticket_price=Decimal("500.00"),
        total_seats=100,
    )
    event_id = event.id

    # Create customer and book tickets.
    registration = client.post(
        "/api/auth/register",
        json={
            "name": "Booked Event Customer",
            "email": "bookeddelete@example.com",
            "password": "Secure@123",
        },
    )
    assert registration.status_code == 201

    login = client.post(
        "/api/auth/login",
        json={
            "email": "bookeddelete@example.com",
            "password": "Secure@123",
        },
    )
    assert login.status_code == 200

    customer_headers = {
        "Authorization": f"Bearer {login.json()['access_token']}"
    }

    booking_response = client.post(
        f"/api/events/{event_id}/book",
        json={"ticket_count": 2},
        headers=customer_headers,
    )
    assert booking_response.status_code == 201

    # Create administrator.
    admin_service = AdminService(UserRepository(db_session))
    admin_service.create_admin(
        UserRegister(
            name="Booked Event Admin",
            email="bookedadmin@example.com",
            password="Secure@123",
        )
    )

    admin_login = client.post(
        "/api/auth/login",
        json={
            "email": "bookedadmin@example.com",
            "password": "Secure@123",
        },
    )
    assert admin_login.status_code == 200

    admin_headers = {
        "Authorization": f"Bearer {admin_login.json()['access_token']}"
    }

    # Administrator attempts to delete a booked event.
    response = client.delete(
        f"/api/events/{event_id}",
        headers=admin_headers,
    )

    assert response.status_code == 409
    assert response.json()["detail"] == (
        "Cannot delete an event with existing bookings"
    )

    # Verify event remains in database.
    db_session.expire_all()
    assert db_session.get(Event, event_id) is not None

    # Verify customer booking remains accessible.
    bookings_response = client.get(
        "/api/bookings/me",
        headers=customer_headers,
    )
    assert bookings_response.status_code == 200
    assert len(bookings_response.json()) == 1
    assert bookings_response.json()[0]["status"] == "confirmed"

def test_admin_cannot_update_event_with_duplicate_code(client, db_session):
    from datetime import datetime, timedelta, timezone
    from decimal import Decimal

    from app.repositories.event import EventRepository

    repository = EventRepository(db_session)
    future_date = datetime.now(timezone.utc) + timedelta(days=30)

    # Create two events with different codes.
    first_event = repository.create(
        code="EVT_DUP_UPDATE_001",
        name="First Concert",
        venue="Hyderabad Stadium",
        category="concert",
        date_time=future_date,
        ticket_price=Decimal("500.00"),
        total_seats=100,
    )

    second_event = repository.create(
        code="EVT_DUP_UPDATE_002",
        name="Second Concert",
        venue="Hyderabad Auditorium",
        category="concert",
        date_time=future_date,
        ticket_price=Decimal("700.00"),
        total_seats=150,
    )

    # Create and authenticate administrator.
    admin_service = AdminService(UserRepository(db_session))
    admin_service.create_admin(
        UserRegister(
            name="Duplicate Update Admin",
            email="duplicateupdateadmin@example.com",
            password="Secure@123",
        )
    )

    login = client.post(
        "/api/auth/login",
        json={
            "email": "duplicateupdateadmin@example.com",
            "password": "Secure@123",
        },
    )
    assert login.status_code == 200

    headers = {
        "Authorization": f"Bearer {login.json()['access_token']}"
    }

    # Attempt to give the second event the first event's code.
    response = client.put(
        f"/api/events/{second_event.id}",
        json={
            "code": first_event.code,
            "name": "Updated Second Concert",
            "venue": "Hyderabad Auditorium",
            "category": "concert",
            "date_time": future_date.isoformat(),
            "ticket_price": "700.00",
            "total_seats": 150,
        },
        headers=headers,
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "Event code already exists"

    # Verify the original event code was preserved.
    db_session.expire_all()
    unchanged_event = db_session.get(Event, second_event.id)

    assert unchanged_event is not None
    assert unchanged_event.code == "EVT_DUP_UPDATE_002"

def test_customer_cannot_update_event(client, db_session):
    from datetime import datetime, timedelta, timezone
    from decimal import Decimal

    from app.repositories.event import EventRepository

    repository = EventRepository(db_session)

    future_date = datetime.now(timezone.utc) + timedelta(days=30)

    event = repository.create(
        code="EVT_UPDATE_AUTH_001",
        name="Protected Concert",
        venue="Hyderabad Stadium",
        category="concert",
        date_time=future_date,
        ticket_price=Decimal("500.00"),
        total_seats=100,
    )

    registration = client.post(
        "/api/auth/register",
        json={
            "name": "Unauthorized Update Customer",
            "email": "updateauthcustomer@example.com",
            "password": "Secure@123",
        },
    )
    assert registration.status_code == 201

    login = client.post(
        "/api/auth/login",
        json={
            "email": "updateauthcustomer@example.com",
            "password": "Secure@123",
        },
    )
    assert login.status_code == 200

    headers = {
        "Authorization": f"Bearer {login.json()['access_token']}"
    }

    response = client.put(
        f"/api/events/{event.id}",
        json={
            "code": "EVT_UPDATE_AUTH_001",
            "name": "Unauthorized Name Change",
            "venue": "Hyderabad Stadium",
            "category": "concert",
            "date_time": future_date.isoformat(),
            "ticket_price": "500.00",
            "total_seats": 100,
        },
        headers=headers,
    )

    assert response.status_code == 403

    # The event must remain unchanged.
    db_session.refresh(event)
    assert event.name == "Protected Concert"

def test_customer_cannot_delete_event(client, db_session):
    from datetime import datetime, timedelta, timezone
    from decimal import Decimal

    from app.repositories.event import EventRepository

    repository = EventRepository(db_session)

    event = repository.create(
        code="EVT_DELETE_AUTH_001",
        name="Protected Delete Concert",
        venue="Hyderabad Stadium",
        category="concert",
        date_time=datetime.now(timezone.utc) + timedelta(days=30),
        ticket_price=Decimal("500.00"),
        total_seats=100,
    )

    event_id = event.id

    registration = client.post(
        "/api/auth/register",
        json={
            "name": "Delete Security Customer",
            "email": "deletesecurity@example.com",
            "password": "Secure@123",
        },
    )
    assert registration.status_code == 201

    login = client.post(
        "/api/auth/login",
        json={
            "email": "deletesecurity@example.com",
            "password": "Secure@123",
        },
    )
    assert login.status_code == 200

    headers = {
        "Authorization": f"Bearer {login.json()['access_token']}"
    }

    response = client.delete(
        f"/api/events/{event_id}",
        headers=headers,
    )

    assert response.status_code == 403

    # Verify the event still exists in PostgreSQL.
    db_session.expire_all()
    assert db_session.get(Event, event_id) is not None

def test_customer_cannot_add_seats_to_event(client, db_session):
    from datetime import datetime, timedelta, timezone
    from decimal import Decimal
    from app.repositories.event import EventRepository

    repository = EventRepository(db_session)

    event = repository.create(
        code="EVT_ADD_SEATS_AUTH_001",
        name="Protected Seats Concert",
        venue="Hyderabad Stadium",
        category="concert",
        date_time=datetime.now(timezone.utc) + timedelta(days=30),
        ticket_price=Decimal("500.00"),
        total_seats=100,
    )

    registration = client.post(
        "/api/auth/register",
        json={
            "name": "Seats Security Customer",
            "email": "seatssecurity@example.com",
            "password": "Secure@123",
        },
    )
    assert registration.status_code == 201

    login = client.post(
        "/api/auth/login",
        json={
            "email": "seatssecurity@example.com",
            "password": "Secure@123",
        },
    )
    assert login.status_code == 200

    headers = {
        "Authorization": f"Bearer {login.json()['access_token']}"
    }

    response = client.post(
        f"/api/events/{event.id}/add-seats",
        json={"seats": 50},
        headers=headers,
    )

    assert response.status_code == 403

    # A customer must not modify seat inventory.
    db_session.refresh(event)

    assert event.total_seats == 100
    assert event.available_seats == 100

def test_admin_create_event_returns_end_time(client, db_session):
    """Creating an event must preserve its end time."""

    # Arrange: Create an administrator
    admin_service = AdminService(UserRepository(db_session))

    admin_service.create_admin(
        UserRegister(
            name="End Time Admin",
            email="endtimeadmin@example.com",
            password="Secure@123",
        )
    )

    # Login as administrator
    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "endtimeadmin@example.com",
            "password": "Secure@123",
        },
    )

    assert login_response.status_code == 200

    token = login_response.json()["access_token"]

    # Event starts in 14 days and lasts 3 hours
    start_time = datetime.now(timezone.utc) + timedelta(days=14)
    end_time = start_time + timedelta(hours=3)

    event_data = {
        "code": "EVT_END_TIME_001",
        "name": "Technology Conference",
        "venue": "Hyderabad Convention Centre",
        "category": "conference",
        "date_time": start_time.isoformat(),
        "end_time": end_time.isoformat(),
        "ticket_price": "999.00",
        "total_seats": 100,
    }

    # Act: Create the event
    response = client.post(
        "/api/events",
        json=event_data,
        headers={
            "Authorization": f"Bearer {token}",
        },
    )

    # Assert: End time must be stored and returned
    assert response.status_code == 201

    created_event = response.json()

    assert created_event["code"] == "EVT_END_TIME_001"
    assert "end_time" in created_event

    returned_end_time = datetime.fromisoformat(
        created_event["end_time"].replace("Z", "+00:00")
    )

    assert returned_end_time == end_time

def test_created_event_response_includes_upcoming_status(
    client,
    db_session,
):
    """The event API should expose its calculated status."""

    # Arrange: Create an administrator.
    admin_service = AdminService(UserRepository(db_session))

    admin_service.create_admin(
        UserRegister(
            name="Status Test Admin",
            email="statusadmin@example.com",
            password="Secure@123",
        )
    )

    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "statusadmin@example.com",
            "password": "Secure@123",
        },
    )

    assert login_response.status_code == 200

    token = login_response.json()["access_token"]

    # Create an event in the future.
    start_time = datetime.now(timezone.utc) + timedelta(days=7)
    end_time = start_time + timedelta(hours=3)

    response = client.post(
        "/api/events",
        json={
            "code": "EVT_STATUS_001",
            "name": "Upcoming Technology Conference",
            "venue": "Hyderabad Convention Centre",
            "category": "conference",
            "date_time": start_time.isoformat(),
            "end_time": end_time.isoformat(),
            "ticket_price": "499.00",
            "total_seats": 100,
        },
        headers={
            "Authorization": f"Bearer {token}",
        },
    )

    # Assert.
    assert response.status_code == 201

    created_event = response.json()

    assert created_event["code"] == "EVT_STATUS_001"
    assert created_event["status"] == "upcoming"

def test_customer_can_view_closed_events_by_status(
    client,
    db_session,
):
    """Customers can retrieve closed events by status."""

    repository = EventRepository(db_session)
    now = datetime.now(timezone.utc)

    # Create an event that has already ended.
    repository.create(
        code="EVT_CLOSED_001",
        name="Completed Tech Conference",
        venue="Hyderabad Convention Centre",
        category="conference",
        date_time=now - timedelta(days=2),
        end_time=now - timedelta(days=1),
        ticket_price=Decimal("499.00"),
        total_seats=100,
    )

    # Create an upcoming event that must not appear.
    repository.create(
        code="EVT_FUTURE_001",
        name="Upcoming Tech Conference",
        venue="Hyderabad Convention Centre",
        category="conference",
        date_time=now + timedelta(days=7),
        end_time=now + timedelta(days=7, hours=3),
        ticket_price=Decimal("999.00"),
        total_seats=150,
    )

    # Register a customer.
    registration = client.post(
        "/api/auth/register",
        json={
            "name": "Status Customer",
            "email": "statuscustomer@example.com",
            "password": "Secure@123",
        },
    )

    assert registration.status_code == 201

    # Login.
    login = client.post(
        "/api/auth/login",
        json={
            "email": "statuscustomer@example.com",
            "password": "Secure@123",
        },
    )

    assert login.status_code == 200

    token = login.json()["access_token"]

    # Request closed events.
    response = client.get(
        "/api/events/by-status",
        params={"status": "closed"},
        headers={
            "Authorization": f"Bearer {token}",
        },
    )

    assert response.status_code == 200

    events = response.json()

    assert len(events) == 1
    assert events[0]["code"] == "EVT_CLOSED_001"
    assert events[0]["status"] == "closed"
    assert events[0]["end_time"] is not None

@pytest.mark.parametrize(
    "status_filter,start_offset,end_offset",
    [
        ("upcoming", 2, 5),
        ("live", -1, 2),
        ("closed", -5, -2),
        ("started", -1, None),
    ],
)
def test_customer_can_filter_events_by_status(
    client,
    db_session,
    status_filter,
    start_offset,
    end_offset,
):
    """Return events matching their calculated status."""

    now = datetime.now(timezone.utc)

    start_time = now + timedelta(hours=start_offset)
    end_time = (
        now + timedelta(hours=end_offset)
        if end_offset is not None
        else None
    )

    repository = EventRepository(db_session)

    repository.create(
        code=f"EVT_STATUS_{status_filter.upper()}",
        name=f"{status_filter.title()} Conference",
        venue="Hyderabad Convention Centre",
        category="conference",
        date_time=start_time,
        end_time=end_time,
        ticket_price=Decimal("499.00"),
        total_seats=100,
    )

    registration = client.post(
        "/api/auth/register",
        json={
            "name": "Status Filter Customer",
            "email": "statusfilter@example.com",
            "password": "Secure@123",
        },
    )

    assert registration.status_code == 201

    login = client.post(
        "/api/auth/login",
        json={
            "email": "statusfilter@example.com",
            "password": "Secure@123",
        },
    )

    assert login.status_code == 200

    token = login.json()["access_token"]

    response = client.get(
        "/api/events/by-status",
        params={"status": status_filter},
        headers={
            "Authorization": f"Bearer {token}",
        },
    )

    assert response.status_code == 200

    events = response.json()

    assert len(events) == 1
    assert events[0]["status"] == status_filter


def test_event_status_filter_rejects_invalid_status(
    client,
):
    """Reject unsupported event status filters."""

    registration = client.post(
        "/api/auth/register",
        json={
            "name": "Invalid Status Customer",
            "email": "invalidstatus@example.com",
            "password": "Secure@123",
        },
    )

    assert registration.status_code == 201

    login = client.post(
        "/api/auth/login",
        json={
            "email": "invalidstatus@example.com",
            "password": "Secure@123",
        },
    )

    assert login.status_code == 200

    response = client.get(
        "/api/events/by-status",
        params={"status": "cancelled"},
        headers={
            "Authorization": (
                f"Bearer {login.json()['access_token']}"
            )
        },
    )

    assert response.status_code == 422


def test_unauthenticated_user_cannot_filter_events_by_status(
    client,
):
    """The event-status endpoint requires authentication."""

    response = client.get(
        "/api/events/by-status",
        params={"status": "closed"},
    )

    assert response.status_code == 401

def test_event_with_booking_history_is_archived_when_removed(
    client,
    db_session,
):
    """Removing an event with bookings preserves its history."""

    from app.models.booking import Booking

    repository = EventRepository(db_session)

    now = datetime.now(timezone.utc)

    event = repository.create(
        code="EVT_ARCHIVE_001",
        name="Workshop on AI",
        venue="Hyderabad",
        category="conference",
        date_time=now + timedelta(days=3),
        end_time=now + timedelta(days=3, hours=2),
        ticket_price=Decimal("500.00"),
        total_seats=50,
    )

    event_id = event.id

    # Create a customer.
    registration = client.post(
        "/api/auth/register",
        json={
            "name": "Archive Customer",
            "email": "archivecustomer@example.com",
            "password": "Secure@123",
        },
    )
    assert registration.status_code == 201

    login = client.post(
        "/api/auth/login",
        json={
            "email": "archivecustomer@example.com",
            "password": "Secure@123",
        },
    )
    assert login.status_code == 200

    customer_token = login.json()["access_token"]

    # Customer books the event.
    booking_response = client.post(
        f"/api/events/{event_id}/book",
        json={"tickets": 1},
        headers={
            "Authorization": f"Bearer {customer_token}",
        },
    )

    assert booking_response.status_code == 201

    # Find booking history before removal.
    existing_booking = db_session.scalar(
        select(Booking).where(
            Booking.event_id == event_id
        )
    )

    assert existing_booking is not None

    # Remove the event at the repository level.
    removed = repository.remove(event_id)

    assert removed is True

    # Event should remain in the database.
    preserved_event = db_session.get(Event, event_id)

    assert preserved_event is not None
    assert preserved_event.is_archived is True

    # Customer booking history must remain intact.
    preserved_booking = db_session.get(
        Booking,
        existing_booking.id,
    )

    assert preserved_booking is not None
    assert preserved_booking.event_id == event_id

def test_admin_can_remove_event_with_booking_history(
    client,
    db_session,
):
    """Admin removal archives an event without deleting bookings."""

    from sqlalchemy import select
    from app.models.booking import Booking
    from app.models.event import Event
    from app.models.user import User

    repository = EventRepository(db_session)
    now = datetime.now(timezone.utc)

    event = repository.create(
        code="EVT_ADMIN_REMOVE_001",
        name="Workshop on AI",
        venue="Hyderabad",
        category="conference",
        date_time=now + timedelta(days=2),
        end_time=None,
        ticket_price=Decimal("500.00"),
        total_seats=50,
    )
    event_id = event.id

    # Register the customer and create a booking.
    customer_data = {
        "name": "Remove Event Customer",
        "email": "removeeventcustomer@example.com",
        "password": "Secure@123",
    }

    response = client.post(
        "/api/auth/register",
        json=customer_data,
    )
    assert response.status_code == 201

    customer_login = client.post(
        "/api/auth/login",
        json={
            "email": customer_data["email"],
            "password": customer_data["password"],
        },
    )
    assert customer_login.status_code == 200

    customer_token = customer_login.json()["access_token"]

    booking_response = client.post(
        f"/api/events/{event_id}/book",
        json={"tickets": 1},
        headers={
            "Authorization": f"Bearer {customer_token}",
        },
    )
    assert booking_response.status_code == 201

    booking_id = db_session.scalar(
        select(Booking.id).where(
            Booking.event_id == event_id
        )
    )
    assert booking_id is not None

    # Register an admin account and grant admin role.
    admin_data = {
        "name": "Remove Event Admin",
        "email": "removeeventadmin@example.com",
        "password": "Secure@123",
    }

    response = client.post(
        "/api/auth/register",
        json=admin_data,
    )
    assert response.status_code == 201

    admin = db_session.scalar(
        select(User).where(
            User.email == admin_data["email"]
        )
    )
    assert admin is not None

    admin.role = "admin"
    db_session.commit()

    admin_login = client.post(
        "/api/auth/login",
        json={
            "email": admin_data["email"],
            "password": admin_data["password"],
        },
    )
    assert admin_login.status_code == 200

    admin_token = admin_login.json()["access_token"]

    # Existing DELETE endpoint should now archive
    # events with booking history.
    remove_response = client.delete(
        f"/api/events/{event_id}",
        headers={
            "Authorization": f"Bearer {admin_token}",
        },
    )

    assert remove_response.status_code == 204

    # The event must still exist in the database.
    preserved_event = db_session.get(Event, event_id)

    assert preserved_event is not None
    db_session.refresh(preserved_event)
    assert preserved_event.is_archived is True

    # Booking history must be preserved.
    preserved_booking = db_session.get(Booking, booking_id)

    assert preserved_booking is not None
    assert preserved_booking.event_id == event_id

def test_archived_event_is_hidden_from_customer_event_list(
    client,
    db_session,
):
    """Archived events must not appear in customer listings."""

    repository = EventRepository(db_session)
    now = datetime.now(timezone.utc)

    event = repository.create(
        code="EVT_ARCHIVED_HIDDEN_001",
        name="Archived AI Workshop",
        venue="Hyderabad",
        category="conference",
        date_time=now + timedelta(days=5),
        end_time=now + timedelta(days=5, hours=2),
        ticket_price=Decimal("500.00"),
        total_seats=50,
    )

    event_id = event.id

    # Create customer.
    registration = client.post(
        "/api/auth/register",
        json={
            "name": "Archive Visibility Customer",
            "email": "archivevisibility@example.com",
            "password": "Secure@123",
        },
    )
    assert registration.status_code == 201

    login = client.post(
        "/api/auth/login",
        json={
            "email": "archivevisibility@example.com",
            "password": "Secure@123",
        },
    )
    assert login.status_code == 200

    token = login.json()["access_token"]

    # Mark event as archived.
    event.is_archived = True
    db_session.commit()

    headers = {
        "Authorization": f"Bearer {token}",
    }

    # Archived event must not appear in the upcoming list.
    upcoming_response = client.get(
        "/api/events",
        headers=headers,
    )

    assert upcoming_response.status_code == 200

    upcoming_ids = [
        item["id"]
        for item in upcoming_response.json()
    ]

    assert event_id not in upcoming_ids

    # Archived event must not appear in search results.
    search_response = client.get(
        "/api/events/search",
        params={"name": "Archived AI Workshop"},
        headers=headers,
    )

    assert search_response.status_code == 200

    search_ids = [
        item["id"]
        for item in search_response.json()
    ]

    assert event_id not in search_ids

    # Archived event must not appear in status-based results.
    status_response = client.get(
        "/api/events/by-status",
        params={"status": "upcoming"},
        headers=headers,
    )

    assert status_response.status_code == 200

    status_ids = [
        item["id"]
        for item in status_response.json()
    ]

    assert event_id not in status_ids

def test_customer_cannot_book_archived_event(
    client,
    db_session,
):
    """Archived events must reject new ticket bookings."""

    repository = EventRepository(db_session)
    now = datetime.now(timezone.utc)

    # Create an upcoming event.
    event = repository.create(
        code="EVT_ARCHIVED_BOOK_001",
        name="Archived AI Workshop",
        venue="Hyderabad",
        category="conference",
        date_time=now + timedelta(days=5),
        end_time=now + timedelta(days=5, hours=2),
        ticket_price=Decimal("500.00"),
        total_seats=50,
    )

    event_id = event.id

    # Archive the event.
    event.is_archived = True
    db_session.commit()

    # Register customer.
    registration = client.post(
        "/api/auth/register",
        json={
            "name": "Archived Booking Customer",
            "email": "archivedbooking@example.com",
            "password": "Secure@123",
        },
    )

    assert registration.status_code == 201

    # Login.
    login = client.post(
        "/api/auth/login",
        json={
            "email": "archivedbooking@example.com",
            "password": "Secure@123",
        },
    )

    assert login.status_code == 200

    token = login.json()["access_token"]

    # Attempt to book the archived event directly.
    response = client.post(
        f"/api/events/{event_id}/book",
        json={"tickets": 1},
        headers={
            "Authorization": f"Bearer {token}",
        },
    )

    # Archived events must reject bookings.
    assert response.status_code == 400

    # Available seats must remain unchanged.
    db_session.refresh(event)

    assert event.available_seats == 50

