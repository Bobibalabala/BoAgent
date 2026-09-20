"""UTC 时钟：日期、时刻、ISO、毫秒与纳秒时间戳。"""

from datetime import datetime
from datetime import timezone
import time


def current_date() -> str:
    """Return the UTC calendar date as ``YYYY-MM-DD``."""
    return datetime.now(timezone.utc).date().isoformat()


def current_time() -> str:
    """Return the UTC time of day with millisecond precision."""
    return datetime.now(timezone.utc).time().isoformat(timespec='milliseconds')


def now_iso() -> str:
    """Return a UTC ISO-8601 datetime with millisecond precision."""
    return datetime.now(timezone.utc).isoformat(timespec='milliseconds')


def now_ms() -> int:
    """Return Unix epoch milliseconds."""
    return time.time_ns() // 1_000_000


def now_ns() -> int:
    """Return Unix epoch nanoseconds."""
    return time.time_ns()


def now() -> datetime:
    """返回当前 UTC datetime 对象。"""
    return datetime.now(timezone.utc)


def now_s() -> int:
    """返回 Unix 秒时间戳（JWT 标准）。"""
    return int(datetime.now(timezone.utc).timestamp())
