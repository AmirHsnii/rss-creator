from datetime import datetime
from zoneinfo import ZoneInfo

from dateutil import parser

TEHRAN_TZ = ZoneInfo("Asia/Tehran")


def normalize_to_tehran(value: str | None) -> datetime | None:
    if not value:
        return None
    dt = parser.parse(value)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=TEHRAN_TZ)
    return dt.astimezone(TEHRAN_TZ)


def to_rfc822(dt: datetime | None) -> str | None:
    if not dt:
        return None
    return dt.strftime("%a, %d %b %Y %H:%M:%S %z")
