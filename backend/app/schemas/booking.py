
from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from pydantic import AliasChoices, BaseModel, Field

class BookingCreate(BaseModel):
    ticket_count: int = Field(
        ge=1,
        strict=True,
        validation_alias=AliasChoices("tickets", "ticket_count"),
    )


class BookingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    event_id: int
    ticket_count: int
    total_price: Decimal
    booked_at: datetime
    status: Literal["confirmed", "cancelled"]
