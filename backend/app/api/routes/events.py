from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.dependencies import require_admin
from app.db.session import get_db
from app.models.user import User
from app.repositories.event import EventRepository
from app.schemas.event import EventCreate, EventResponse
from app.services.event import EventService
from fastapi import APIRouter, Depends, HTTPException, status
from app.core.exceptions import DuplicateEventCodeError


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