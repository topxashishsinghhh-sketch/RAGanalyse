"""Time helpers. Everything is India time (Asia/Kolkata), stored naive."""
from datetime import datetime
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")


def now_ist() -> datetime:
    """Current time as a naive datetime in India time."""
    return datetime.now(IST).replace(tzinfo=None)


def to_ist_naive(value: datetime | None) -> datetime | None:
    """Coerce an aware/naive datetime to a naive India-time datetime."""
    if value is None:
        return None
    if value.tzinfo is not None:
        return value.astimezone(IST).replace(tzinfo=None)
    return value


def compute_status(start_at: datetime | None, end_at: datetime | None, now: datetime | None = None) -> str:
    """Derive the status from the dates: expired / scheduled / active."""
    now = now or now_ist()
    start = to_ist_naive(start_at)
    end = to_ist_naive(end_at)
    if end is not None and now > end:
        return "expired"
    if start is not None and now < start:
        return "scheduled"
    return "active"


def is_current(notice, now: datetime | None = None) -> bool:
    """True if the notice's date window includes now (start<=now<=end)."""
    now = now or now_ist()
    start = to_ist_naive(notice.start_at)
    end = to_ist_naive(notice.end_at)
    if start is not None and now < start:
        return False
    if end is not None and now > end:
        return False
    return True
