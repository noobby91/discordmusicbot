from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(slots=True, frozen=True)
class Track:
    title: str
    playback_url: str
    webpage_url: str | None
    duration_seconds: int | None
    requester_id: int
    source_label: str
    is_live: bool = False
    local_path: Path | None = None


@dataclass(slots=True, frozen=True)
class ResolvedQuery:
    tracks: tuple[Track, ...]
    is_playlist: bool
    title: str | None = None
    skipped_entries: int = 0
