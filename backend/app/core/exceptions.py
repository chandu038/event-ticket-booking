from fastapi import Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


class DuplicateEmailError(Exception):
    """Raised when an email address is already registered."""

    pass


async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    errors = [
        {
            "type": error["type"],
            "loc": error["loc"],
            "msg": error["msg"],
        }
        for error in exc.errors()
    ]

    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content={"detail": errors},
    )
class InvalidCredentialsError(Exception):
    """Raised when login credentials are invalid."""

    pass

class DuplicateEventCodeError(Exception):
    """Raised when an event code already exists."""
    pass