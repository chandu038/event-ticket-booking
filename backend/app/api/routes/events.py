
from datetime import datetime
from decimal import Decimal
from typing import Literal

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    status,
)
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, require_admin
from app.core.exceptions import DuplicateEventCodeError
from app.db.session import get_db
from app.models.user import User
from app.repositories.booking import BookingRepository
from app.repositories.event import EventRepository
from app.schemas.booking import BookingCreate, BookingResponse
from app.schemas.event import (
    AddSeatsRequest,
    EventCategory,
    EventCreate,
    EventResponse,
)
from app.services.booking import BookingService
from app.services.event import EventService


router = APIRouter(
    prefix="/api/events",
    tags=["Events"],
)


def get_event_service(
    db: Session = Depends(get_db),
) -> EventService:
    repository = EventRepository(db)
    return EventService(repository)


def get_booking_service(
    db: Session = Depends(get_db),
) -> BookingService:
    repository = BookingRepository(db)
    return BookingService(repository)


@router.post(
    "",
    response_model=EventResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_event(
    data: EventCreate,
    current_user: User = Depends(require_admin),
    service: EventService = Depends(get_event_service),
) -> EventResponse:
    try:
        event = service.create_event(data)

    except DuplicateEventCodeError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Event code already exists",
        ) from exc

    return EventResponse.model_validate(event)


@router.get(
    "",
    response_model=list[EventResponse],
    status_code=status.HTTP_200_OK,
)
def list_upcoming_events(
    current_user: User = Depends(get_current_user),
    service: EventService = Depends(get_event_service),
) -> list[EventResponse]:
    events = service.get_upcoming_events()

    return [
        EventResponse.model_validate(event)
        for event in events
    ]


@router.get(
    "/search",
    response_model=list[EventResponse],
    status_code=status.HTTP_200_OK,
)
def search_events(
    name: str | None = Query(default=None, min_length=1),
    venue: str | None = Query(default=None, min_length=1),
    category: EventCategory | None = Query(default=None),
    date_from: datetime | None = Query(default=None),
    date_to: datetime | None = Query(default=None),
    min_price: Decimal | None = Query(default=None, ge=0),
    max_price: Decimal | None = Query(default=None, ge=0),
    current_user: User = Depends(get_current_user),
    service: EventService = Depends(get_event_service),
) -> list[EventResponse]:
    if (
        min_price is not None
        and max_price is not None
        and min_price > max_price
    ):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="min_price must be less than or equal to max_price",
        )

    events = service.search_events(
        name=name,
        venue=venue,
        category=(
            category.value if category is not None else None
        ),
        date_from=date_from,
        date_to=date_to,
        min_price=min_price,
        max_price=max_price,
    )

    return [
        EventResponse.model_validate(event)
        for event in events
    ]


# IMPORTANT:
# Register this static route before dynamic /{event_id} routes.
@router.get(
    "/by-status",
    response_model=list[EventResponse],
    status_code=status.HTTP_200_OK,
)
def list_events_by_status(
    event_status: Literal[
        "upcoming",
        "live",
        "closed",
        "started",
    ] = Query(alias="status"),
    current_user: User = Depends(get_current_user),
    service: EventService = Depends(get_event_service),
) -> list[EventResponse]:
    events = service.get_events_by_status(event_status)

    return [
        EventResponse.model_validate(event)
        for event in events
    ]


@router.put(
    "/{event_id}",
    response_model=EventResponse,
    status_code=status.HTTP_200_OK,
)
def update_event(
    event_id: int,
    data: EventCreate,
    current_user: User = Depends(require_admin),
    service: EventService = Depends(get_event_service),
) -> EventResponse:
    try:
        event = service.update_event(event_id, data)

    except DuplicateEventCodeError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Event code already exists",
        ) from exc

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc

    if event is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found",
        )

    return EventResponse.model_validate(event)


@router.delete(
    "/{event_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_event(
    event_id: int,
    current_user: User = Depends(require_admin),
    service: EventService = Depends(get_event_service),
) -> None:
    try:
        deleted = service.delete_event(event_id)

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found",
        )


@router.post(
    "/{event_id}/add-seats",
    response_model=EventResponse,
    status_code=status.HTTP_200_OK,
)
def add_seats(
    event_id: int,
    data: AddSeatsRequest,
    current_user: User = Depends(require_admin),
    service: EventService = Depends(get_event_service),
) -> EventResponse:
    event = service.add_seats(event_id, data.seats)

    if event is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found",
        )

    return EventResponse.model_validate(event)


@router.post(
    "/{event_id}/book",
    response_model=BookingResponse,
    status_code=status.HTTP_201_CREATED,
)
def book_tickets(
    event_id: int,
    data: BookingCreate,
    current_user: User = Depends(get_current_user),
    service: BookingService = Depends(get_booking_service),
) -> BookingResponse:
    try:
        booking = service.book_tickets(
            user_id=current_user.id,
            event_id=event_id,
            ticket_count=data.ticket_count,
        )

    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    return BookingResponse.model_validate(booking)
