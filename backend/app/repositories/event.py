
from datetime import datetime, timezone
from decimal import Decimal

from psycopg.errors import UniqueViolation
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy import select, delete
from app.core.exceptions import DuplicateEventCodeError
from app.models.booking import Booking
from app.models.event import Event
from app.schemas.event import EventCreate


class EventRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(
        self,
        code: str,
        name: str,
        venue: str,
        category: str,
        date_time: datetime,
        ticket_price: Decimal,
        total_seats: int,
        end_time: datetime | None = None,
    ) -> Event:
        event = Event(
            code=code,
            name=name,
            venue=venue,
            category=category,
            date_time=date_time,
            end_time=end_time,
            ticket_price=ticket_price,
            total_seats=total_seats,
            available_seats=total_seats,
        )

        self.db.add(event)

        try:
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()

            if (
                isinstance(exc.orig, UniqueViolation)
                and exc.orig.diag.constraint_name == "events_code_key"
            ):
                raise DuplicateEventCodeError(
                    "Event code already exists"
                ) from exc

            raise

        self.db.refresh(event)
        return event

    
    def get_upcoming_events(self) -> list[Event]:
        now = datetime.now(timezone.utc)

        statement = (
            select(Event)
            .where(
                Event.date_time > now,
                Event.is_archived.is_(False),
            )
            .order_by(Event.date_time.asc())
        )

        return list(self.db.scalars(statement).all())


    def search_by_name(self, name: str) -> list[Event]:
        now = datetime.now(timezone.utc)

        statement = (
            select(Event)
            .where(
                Event.date_time > now,
                Event.is_archived.is_(False),
                Event.name.ilike(f"%{name}%"),
            )
            .order_by(Event.date_time.asc())
        )

        return list(self.db.scalars(statement).all())

    def search_by_venue(self, venue: str) -> list[Event]:
        now = datetime.now(timezone.utc)

        statement = (
            select(Event)
            .where(
                Event.date_time > now,
                Event.is_archived.is_(False),
                Event.venue.ilike(f"%{venue}%"),
            )
            .order_by(Event.date_time.asc())
        )

        return list(self.db.scalars(statement).all())

    def search_by_category(self, category: str) -> list[Event]:
        now = datetime.now(timezone.utc)

        statement = (
            select(Event)
            .where(
                Event.date_time > now,
                Event.is_archived.is_(False),
                Event.category == category,
            )
            .order_by(Event.date_time.asc())
        )

        return list(self.db.scalars(statement).all())

    def search_by_date_range(
        self,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
    ) -> list[Event]:
        now = datetime.now(timezone.utc)

        statement = select(Event).where(
            Event.date_time > now,
            Event.is_archived.is_(False),
        )

        if date_from is not None:
            statement = statement.where(
                Event.date_time >= date_from
            )

        if date_to is not None:
            statement = statement.where(
                Event.date_time <= date_to
            )

        statement = statement.order_by(Event.date_time.asc())

        return list(self.db.scalars(statement).all())

    def search_by_price_range(
        self,
        min_price: Decimal | None = None,
        max_price: Decimal | None = None,
    ) -> list[Event]:
        now = datetime.now(timezone.utc)

        statement = select(Event).where(
            Event.date_time > now,
            Event.is_archived.is_(False),
        )

        if min_price is not None:
            statement = statement.where(
                Event.ticket_price >= min_price
            )

        if max_price is not None:
            statement = statement.where(
                Event.ticket_price <= max_price
            )

        statement = statement.order_by(Event.date_time.asc())

        return list(self.db.scalars(statement).all())

    def search_events(
        self,
        name: str | None = None,
        venue: str | None = None,
        category: str | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        min_price: Decimal | None = None,
        max_price: Decimal | None = None,
    ) -> list[Event]:
        now = datetime.now(timezone.utc)

        statement = select(Event).where(
            Event.date_time > now,
            Event.is_archived.is_(False),
        )

        if name is not None:
            statement = statement.where(
                Event.name.ilike(f"%{name}%")
            )

        if venue is not None:
            statement = statement.where(
                Event.venue.ilike(f"%{venue}%")
            )

        if category is not None:
            statement = statement.where(
                Event.category == category
            )

        if date_from is not None:
            statement = statement.where(
                Event.date_time >= date_from
            )

        if date_to is not None:
            statement = statement.where(
                Event.date_time <= date_to
            )

        if min_price is not None:
            statement = statement.where(
                Event.ticket_price >= min_price
            )

        if max_price is not None:
            statement = statement.where(
                Event.ticket_price <= max_price
            )

        statement = statement.order_by(Event.date_time.asc())

        return list(self.db.scalars(statement).all())

    
    
    def get_events_by_status(
        self,
        event_status: str,
    ) -> list[Event]:
        """Retrieve non-archived events by lifecycle status."""

        now = datetime.now(timezone.utc)

        statement = select(Event).where(
            Event.is_archived.is_(False)
        )

        if event_status == "upcoming":
            statement = statement.where(
                Event.date_time > now
            )

        elif event_status == "live":
            statement = statement.where(
                Event.date_time <= now,
                Event.end_time.is_not(None),
                Event.end_time > now,
            )

        elif event_status == "closed":
            statement = statement.where(
                Event.end_time.is_not(None),
                Event.end_time <= now,
            )

        elif event_status == "started":
            statement = statement.where(
                Event.date_time <= now,
                Event.end_time.is_(None),
            )

        else:
            raise ValueError("Invalid event status")

        statement = statement.order_by(
            Event.date_time.desc()
            if event_status in ("closed", "started")
            else Event.date_time.asc()
        )

        return list(self.db.scalars(statement).all())


    def update(
        self,
        event_id: int,
        data: EventCreate,
    ) -> Event | None:
        event = self.db.get(Event, event_id)

        if event is None:
            return None

        booked_seats = (
            event.total_seats - event.available_seats
        )

        if data.total_seats < booked_seats:
            raise ValueError(
                "Total seats cannot be less than already booked seats"
            )

        event.code = data.code
        event.name = data.name
        event.venue = data.venue
        event.category = data.category.value

        event.date_time = data.date_time
        event.end_time = data.end_time

        event.ticket_price = data.ticket_price
        event.total_seats = data.total_seats
        event.available_seats = (
            data.total_seats - booked_seats
        )

        try:
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()

            if (
                isinstance(exc.orig, UniqueViolation)
                and exc.orig.diag.constraint_name == "events_code_key"
            ):
                raise DuplicateEventCodeError(
                    "Event code already exists"
                ) from exc

            raise

        self.db.refresh(event)
        return event

    
    def delete(self, event_id: int) -> bool:
        """
        Permanently delete an event regardless of
        its start time, end time, or status.

        Also delete associated booking records.
        """

        event = self.db.get(
            Event,
            event_id,
            with_for_update=True,
        )

        if event is None:
            return False

        # Delete associated bookings first.
        self.db.execute(
            delete(Booking).where(
                Booking.event_id == event_id
            )
        )

        # Permanently delete the event.
        self.db.delete(event)
        self.db.commit()

        return True

    
    def remove(self, event_id: int) -> bool:
        """
        Remove an event.

        - No booking history: permanently delete the event.
        - Existing booking history: archive the event.
        - Preserve all booking records.
        """

        # Lock the event row to prevent concurrent removals.
        event = self.db.scalar(
            select(Event)
            .where(Event.id == event_id)
            .with_for_update()
        )

        if event is None:
            return False

        # Check all booking history, including cancelled bookings.
        existing_booking_id = self.db.scalar(
            select(Booking.id)
            .where(Booking.event_id == event_id)
            .limit(1)
        )

        if existing_booking_id is not None:
            # Soft removal: preserve the event and its bookings.
            event.is_archived = True

            self.db.commit()
            self.db.refresh(event)

            return True

        # Hard removal: no booking history exists.
        self.db.delete(event)
        self.db.commit()

        return True


    def add_seats(
        self,
        event_id: int,
        seats: int,
    ) -> Event | None:
        event = self.db.get(Event, event_id)

        if event is None:
            return None

        event.total_seats += seats
        event.available_seats += seats

        self.db.commit()
        self.db.refresh(event)

        return event
