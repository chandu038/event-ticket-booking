
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.booking import Booking
from app.models.event import Event


class BookingRepository:
    def __init__(self, db: Session):
        self.db = db

    def create_booking(
        self,
        user_id: int,
        event_id: int,
        ticket_count: int,
    ) -> Booking:
        if ticket_count < 1:
            raise ValueError("Ticket count must be at least 1")

        # Lock event while validating and updating seats.
        event = self.db.get(
            Event,
            event_id,
            with_for_update=True,
        )

        if event is None:
            raise LookupError("Event not found")

        # NEW: Archived events cannot receive bookings.
        if event.is_archived:
            raise ValueError(
                "Booking is not allowed for archived events"
            )

        if event.date_time <= datetime.now(timezone.utc):
            raise ValueError(
                "Cannot book an event that has started"
            )

        if event.available_seats < ticket_count:
            raise ValueError("Not enough available seats")

        # Capture the ticket price at booking time.
        total_price = (
            Decimal(str(event.ticket_price)) * ticket_count
        )

        event.available_seats -= ticket_count

        booking = Booking(
            user_id=user_id,
            event_id=event_id,
            ticket_count=ticket_count,
            total_price=total_price,
            status="confirmed",
        )

        self.db.add(booking)

        # Save booking and seat deduction in one transaction.
        self.db.commit()
        self.db.refresh(booking)

        return booking

    def get_user_bookings(
        self,
        user_id: int,
    ) -> list[Booking]:
        statement = (
            select(Booking)
            .where(Booking.user_id == user_id)
            .order_by(
                Booking.booked_at.desc(),
                Booking.id.desc(),
            )
        )

        return list(self.db.scalars(statement).all())

    def cancel_booking(
        self,
        booking_id: int,
        user_id: int,
    ) -> Booking:
        booking = self.db.get(
            Booking,
            booking_id,
            with_for_update=True,
        )

        if booking is None or booking.user_id != user_id:
            raise LookupError("Booking not found")

        if booking.status == "cancelled":
            raise ValueError("Booking already cancelled")

        event = self.db.get(
            Event,
            booking.event_id,
            with_for_update=True,
        )

        if event is None:
            raise LookupError("Event not found")

        if event.date_time <= datetime.now(timezone.utc):
            raise ValueError(
                "Cannot cancel a booking after the event starts"
            )

        # Cancellation remains allowed for archived events
        # if the event has not started.
        booking.status = "cancelled"
        event.available_seats += booking.ticket_count

        self.db.commit()
        self.db.refresh(booking)

        return booking
