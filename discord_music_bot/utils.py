from __future__ import annotations

from urllib.parse import urlparse


def is_probable_url(value: str) -> bool:
    parsed = urlparse(value)
    return bool(parsed.scheme and parsed.netloc)


def format_duration(duration_seconds: int | None) -> str:
    if duration_seconds is None:
        return "live"

    hours, remainder = divmod(duration_seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{seconds:02d}"
    return f"{minutes}:{seconds:02d}"
