from datetime import datetime
from decimal import Decimal
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, field_validator
from pydantic import BaseModel, Field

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
    ticket_price: Decimal = Field(ge=0, max_digits=10, decimal_places=2)
    total_seats: int = Field(ge=1)

    @field_validator("date_time")
    @classmethod
    def validate_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Event date and time must include a timezone")
        return value


class EventResponse(BaseModel):
    id: int
    code: str
    name: str
    venue: str
    category: EventCategory
    date_time: datetime
    ticket_price: Decimal
    total_seats: int
    available_seats: int

    model_config = ConfigDict(from_attributes=True)
    
class AddSeatsRequest(BaseModel):
    seats: int = Field(gt=0)