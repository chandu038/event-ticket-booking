from sqlalchemy.orm import Session

from app.models.event import Event


class EventRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(
        self,
        code: str,
        name: str,
        venue: str,
        category: str,
        date_time,
        ticket_price,
        total_seats: int,
    ) -> Event:
        event = Event(
            code=code,
            name=name,
            venue=venue,
            category=category,
            date_time=date_time,
            ticket_price=ticket_price,
            total_seats=total_seats,
            available_seats=total_seats,
        )

        self.db.add(event)
        self.db.commit()
        self.db.refresh(event)

        return event