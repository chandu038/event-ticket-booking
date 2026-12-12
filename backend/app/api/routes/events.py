from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.dependencies import require_admin
from app.db.session import get_db
from app.models.user import User
from app.repositories.event import EventRepository
from app.schemas.event import EventCreate, EventResponse
from app.services.event import EventService
from fastapi import APIRouter, Depends, HTTPException, Query, status
from app.core.exceptions import DuplicateEventCodeError
from app.api.dependencies import get_current_user, require_admin
from app.schemas.event import EventCategory
from datetime import datetime
from decimal import Decimal

router = APIRouter(
    prefix="/api/events",
    tags=["Events"],
)


def get_event_service(
    db: Session = Depends(get_db),
) -> EventService:
    repository = EventRepository(db)
    return EventService(repository)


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

    if name is not None:
        events = service.search_events_by_name(name)

    elif venue is not None:
        events = service.search_events_by_venue(venue)

    elif category is not None:
        events = service.search_events_by_category(category.value)

    elif date_from is not None or date_to is not None:
        events = service.search_events_by_date_range(
            date_from=date_from,
            date_to=date_to,
        )

    elif min_price is not None or max_price is not None:
        events = service.search_events_by_price_range(
            min_price=min_price,
            max_price=max_price,
        )

    else:
        events = []

    return [
        EventResponse.model_validate(event)
        for event in events
    ]