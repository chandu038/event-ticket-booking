
from datetime import datetime
from decimal import Decimal
from enum import Enum

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    computed_field,
    field_validator,
    model_validator,
)

from app.services.event_status import (
    EventStatus,
    calculate_event_status,
)


class EventCategory(str, Enum):
    concert = "concert"
    conference = "conference"
    sports = "sports"
    theatre = "theatre"


class EventCreate(BaseModel):
    code: str = Field(min_length=1, max_length=50)
    name: str = Field(min_length=1, max_length=200)
    venue: str = Field(min_length=1, max_length=200)
    category: EventCategory

    date_time: datetime
    end_time: datetime | None = None

    ticket_price: Decimal = Field(
        ge=0,
        max_digits=10,
        decimal_places=2,
    )

    total_seats: int = Field(ge=1)

    @field_validator("date_time", "end_time")
    @classmethod
    def validate_timezone(
        cls,
        value: datetime | None,
    ) -> datetime | None:
        if value is None:
            return None

        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError(
                "Event date and time must include a timezone"
            )

        return value

    @model_validator(mode="after")
    def validate_end_time(self):
        if (
            self.end_time is not None
            and self.end_time <= self.date_time
        ):
            raise ValueError(
                "Event end time must be after start time"
            )

        return self


class EventResponse(BaseModel):
    id: int
    code: str
    name: str
    venue: str
    category: EventCategory

    date_time: datetime
    end_time: datetime | None = None

    ticket_price: Decimal
    total_seats: int
    available_seats: int

    model_config = ConfigDict(from_attributes=True)

    @computed_field
    @property
    def status(self) -> EventStatus:
        """Calculate the event status from its start and end times."""
        return calculate_event_status(
            start_time=self.date_time,
            end_time=self.end_time,
        )


class AddSeatsRequest(BaseModel):
    seats: int = Field(gt=0)
