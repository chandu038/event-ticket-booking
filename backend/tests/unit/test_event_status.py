
from datetime import datetime, timedelta, timezone

import pytest

from app.services.event_status import calculate_event_status


@pytest.mark.parametrize(
    "start_offset,end_offset,expected",
    [
        (timedelta(hours=2), timedelta(hours=5), "upcoming"),
        (timedelta(hours=-1), timedelta(hours=2), "live"),
        (timedelta(hours=-5), timedelta(hours=-2), "closed"),
    ],
)
def test_calculate_event_status(
    start_offset,
    end_offset,
    expected,
):
    now = datetime.now(timezone.utc)

    start_time = now + start_offset
    end_time = now + end_offset

    status = calculate_event_status(
        start_time=start_time,
        end_time=end_time,
        now=now,
    )

    assert status == expected


def test_event_without_end_time_is_not_assumed_closed():
    now = datetime.now(timezone.utc)

    status = calculate_event_status(
        start_time=now - timedelta(hours=1),
        end_time=None,
        now=now,
    )

    assert status == "started"
