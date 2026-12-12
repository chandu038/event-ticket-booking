
from datetime import datetime, timezone
from typing import Literal


EventStatus = Literal[
    "upcoming",
    "live",
    "closed",
    "started",
]


def calculate_event_status(
    start_time: datetime,
    end_time: datetime | None,
    now: datetime | None = None,
) -> EventStatus:
    """
    Calculate an event's status using its start and end times.

    upcoming: Event has not started.
    live: Event has started but has not ended.
    closed: Event has ended.
    started: Event started, but its end time is unknown.
    """

    if now is None:
        now = datetime.now(timezone.utc)

    if (
        start_time.tzinfo is None
        or start_time.utcoffset() is None
    ):
        raise ValueError("Start time must include a timezone")

    if (
        now.tzinfo is None
        or now.utcoffset() is None
    ):
        raise ValueError("Current time must include a timezone")

    if end_time is not None:
        if (
            end_time.tzinfo is None
            or end_time.utcoffset() is None
        ):
            raise ValueError("End time must include a timezone")

        if end_time <= start_time:
            raise ValueError(
                "End time must be later than start time"
            )

    if now < start_time:
        return "upcoming"

    if end_time is None:
        return "started"

    if now < end_time:
        return "live"

    return "closed"
