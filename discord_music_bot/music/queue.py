from __future__ import annotations

import asyncio
from collections import deque

from discord_music_bot.music.errors import QueueLimitReachedError
from discord_music_bot.music.models import Track


class TrackQueue:
    def __init__(self, *, queue_limit: int) -> None:
        self.queue_limit = queue_limit
        self._items: deque[Track] = deque()
        self._condition = asyncio.Condition()

    def __len__(self) -> int:
        return len(self._items)

    @property
    def remaining_capacity(self) -> int:
        return max(0, self.queue_limit - len(self._items))

    async def put(self, track: Track) -> None:
        async with self._condition:
            if len(self._items) >= self.queue_limit:
                raise QueueLimitReachedError("Queue limit reached.")

            self._items.append(track)
            self._condition.notify(1)

    async def put_many(self, tracks: list[Track], *, allow_partial: bool = False) -> int:
        async with self._condition:
            available = self.queue_limit - len(self._items)
            if available <= 0:
                raise QueueLimitReachedError("Queue limit reached.")

            if len(tracks) > available and not allow_partial:
                raise QueueLimitReachedError("Queue limit reached.")

            selected_tracks = tracks[:available] if allow_partial else tracks
            self._items.extend(selected_tracks)
            self._condition.notify_all()
            return len(selected_tracks)

    async def get(self, *, timeout: int | None = None) -> Track:
        async with self._condition:
            if timeout is None:
                while not self._items:
                    await self._condition.wait()
            else:
                async with asyncio.timeout(timeout):
                    while not self._items:
                        await self._condition.wait()

            return self._items.popleft()

    def clear(self) -> None:
        self._items.clear()

    def snapshot(self) -> list[Track]:
        return list(self._items)
