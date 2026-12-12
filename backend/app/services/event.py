
from datetime import datetime
from decimal import Decimal
from typing import Literal

from app.models.event import Event
from app.repositories.event import EventRepository
from app.schemas.event import EventCreate


EventStatusFilter = Literal[
    "upcoming",
    "live",
    "closed",
    "started",
]


class EventService:
    def __init__(self, event_repository: EventRepository):
        self.event_repository = event_repository

    def create_event(self, data: EventCreate) -> Event:
        return self.event_repository.create(
            code=data.code,
            name=data.name,
            venue=data.venue,
            category=data.category.value,
            date_time=data.date_time,
            end_time=data.end_time,
            ticket_price=data.ticket_price,
            total_seats=data.total_seats,
        )

    def get_upcoming_events(self) -> list[Event]:
        return self.event_repository.get_upcoming_events()

    def get_events_by_status(
        self,
        event_status: EventStatusFilter,
    ) -> list[Event]:
        return self.event_repository.get_events_by_status(
            event_status
        )

    def search_events_by_name(self, name: str) -> list[Event]:
        return self.event_repository.search_by_name(name)

    def search_events_by_venue(self, venue: str) -> list[Event]:
        return self.event_repository.search_by_venue(venue)

    def search_events_by_category(
        self,
        category: str,
    ) -> list[Event]:
        return self.event_repository.search_by_category(category)

    def search_events_by_date_range(
        self,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
    ) -> list[Event]:
        return self.event_repository.search_by_date_range(
            date_from=date_from,
            date_to=date_to,
        )

    def search_events_by_price_range(
        self,
        min_price: Decimal | None = None,
        max_price: Decimal | None = None,
    ) -> list[Event]:
        return self.event_repository.search_by_price_range(
            min_price=min_price,
            max_price=max_price,
        )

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
        return self.event_repository.search_events(
            name=name,
            venue=venue,
            category=category,
            date_from=date_from,
            date_to=date_to,
            min_price=min_price,
            max_price=max_price,
        )

    def update_event(
        self,
        event_id: int,
        data: EventCreate,
    ) -> Event | None:
        return self.event_repository.update(event_id, data)

    
    def delete_event(self, event_id: int) -> bool:
        return self.event_repository.delete(event_id)


    def add_seats(
        self,
        event_id: int,
        seats: int,
    ) -> Event | None:
        return self.event_repository.add_seats(event_id, seats)
    