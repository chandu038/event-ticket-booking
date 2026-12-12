

from app.models.booking import Booking
from app.repositories.booking import BookingRepository


class BookingService:
    def __init__(self, booking_repository: BookingRepository):
        self.booking_repository = booking_repository

    def book_tickets(
        self,
        user_id: int,
        event_id: int,
        ticket_count: int,
    ) -> Booking:
        return self.booking_repository.create_booking(
            user_id=user_id,
            event_id=event_id,
            ticket_count=ticket_count,
        )
    def get_my_bookings(self, user_id: int) -> list[Booking]:
        return self.booking_repository.get_user_bookings(user_id)
    def cancel_booking(
        self,
        booking_id: int,
        user_id: int,
    ) -> Booking:
        return self.booking_repository.cancel_booking(
            booking_id=booking_id,
            user_id=user_id,
        )