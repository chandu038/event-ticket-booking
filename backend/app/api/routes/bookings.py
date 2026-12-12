from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.models.user import User
from app.repositories.booking import BookingRepository
from app.schemas.booking import BookingResponse
from app.services.booking import BookingService

# Use the same import paths as your existing events.py router.
from app.api.dependencies import get_current_user
from app.db.session import get_db
from fastapi import APIRouter, Depends, HTTPException, status

router = APIRouter(prefix="/api/bookings", tags=["Bookings"])


def get_booking_service(
    db: Session = Depends(get_db),
) -> BookingService:
    return BookingService(BookingRepository(db))


@router.get("/me", response_model=list[BookingResponse])
def get_my_bookings(
    current_user: User = Depends(get_current_user),
    service: BookingService = Depends(get_booking_service),
) -> list[BookingResponse]:

    bookings = service.get_my_bookings(current_user.id)

    return [
        BookingResponse.model_validate(booking)
        for booking in bookings
    ]


@router.post(
    "/{booking_id}/cancel",
    response_model=BookingResponse,
    status_code=status.HTTP_200_OK,
)
def cancel_booking(
    booking_id: int,
    current_user: User = Depends(get_current_user),
    service: BookingService = Depends(get_booking_service),
) -> BookingResponse:
    try:
        booking = service.cancel_booking(
            booking_id=booking_id,
            user_id=current_user.id,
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
