from __future__ import annotations

import asyncio
import logging
from contextlib import suppress

import discord

from discord_music_bot.config import Settings
from discord_music_bot.music.audio import build_audio_source
from discord_music_bot.music.models import Track
from discord_music_bot.music.queue import TrackQueue
from discord_music_bot.music.resolver import SourceResolver


log = logging.getLogger(__name__)


class GuildMusicPlayer:
    def __init__(self, guild_id: int, settings: Settings) -> None:
        self.guild_id = guild_id
        self.settings = settings
        self.queue = TrackQueue(queue_limit=settings.queue_limit)
        self.voice_client: discord.VoiceClient | None = None
        self.current_track: Track | None = None
        self._playback_task: asyncio.Task[None] | None = None
        self._idle_disconnect_task: asyncio.Task[None] | None = None
        self._operation_lock = asyncio.Lock()

    @property
    def voice_channel(self) -> discord.abc.Connectable | None:
        if self.voice_client is None:
            return None
        return self.voice_client.channel

    @property
    def is_busy(self) -> bool:
        return self.current_track is not None or len(self.queue) > 0

    @property
    def remaining_queue_capacity(self) -> int:
        return self.queue.remaining_capacity

    @property
    def _has_active_playback_task(self) -> bool:
        return self._playback_task is not None and not self._playback_task.done()

    async def connect(self, channel: discord.abc.Connectable) -> None:
        async with self._operation_lock:
            if self.voice_client is not None and self.voice_client.is_connected():
                if self.voice_client.channel.id != channel.id:
                    await self.voice_client.move_to(channel)
                self._ensure_idle_disconnect_task()
                return

            self.voice_client = await channel.connect(self_deaf=True)
            self._ensure_idle_disconnect_task()

    async def enqueue(self, track: Track) -> int:
        position = len(self.queue) + (1 if self.current_track is not None else 0) + 1
        await self.queue.put(track)
        self._ensure_playback_task()
        return position

    async def enqueue_many(self, tracks: list[Track], *, allow_partial: bool = False) -> tuple[int, int]:
        if not tracks:
            raise ValueError("tracks must not be empty")

        position = len(self.queue) + (1 if self.current_track is not None else 0) + 1
        added_count = await self.queue.put_many(tracks, allow_partial=allow_partial)
        self._ensure_playback_task()
        return position, added_count

    def pause(self) -> bool:
        if self.voice_client is None or not self.voice_client.is_playing():
            return False
        self.voice_client.pause()
        return True

    def resume(self) -> bool:
        if self.voice_client is None or not self.voice_client.is_paused():
            return False
        self.voice_client.resume()
        return True

    def skip(self) -> bool:
        if self.voice_client is None:
            return False
        if not (self.voice_client.is_playing() or self.voice_client.is_paused()):
            return False
        self.voice_client.stop()
        return True

    def stop(self) -> bool:
        had_state = self.current_track is not None or len(self.queue) > 0
        self.queue.clear()
        if self.voice_client and (self.voice_client.is_playing() or self.voice_client.is_paused()):
            self.voice_client.stop()
            return True
        return had_state

    def queue_snapshot(self) -> list[Track]:
        return self.queue.snapshot()

    async def disconnect(self) -> None:
        self._cancel_idle_disconnect_task()
        self.queue.clear()
        self.current_track = None

        if self.voice_client and (self.voice_client.is_playing() or self.voice_client.is_paused()):
            self.voice_client.stop()

        if self._playback_task is not None:
            self._playback_task.cancel()
            with suppress(asyncio.CancelledError):
                await self._playback_task
            self._cancel_idle_disconnect_task()

        if self.voice_client and self.voice_client.is_connected():
            await self.voice_client.disconnect(force=True)

        self.voice_client = None

    def _ensure_playback_task(self) -> None:
        self._cancel_idle_disconnect_task()
        if self._playback_task is None or self._playback_task.done():
            self._playback_task = asyncio.create_task(self._playback_loop(), name=f"music-player-{self.guild_id}")

    def _ensure_idle_disconnect_task(self) -> None:
        if not self._is_idle_and_connected():
            return

        if self._idle_disconnect_task is None or self._idle_disconnect_task.done():
            self._idle_disconnect_task = asyncio.create_task(
                self._idle_disconnect_loop(),
                name=f"music-idle-{self.guild_id}",
            )

    def _cancel_idle_disconnect_task(self) -> None:
        if self._idle_disconnect_task is None:
            return

        if not self._idle_disconnect_task.done():
            self._idle_disconnect_task.cancel()

        self._idle_disconnect_task = None

    def _is_idle_and_connected(self) -> bool:
        return (
            self.voice_client is not None
            and self.voice_client.is_connected()
            and self.current_track is None
            and len(self.queue) == 0
            and not self._has_active_playback_task
        )

    async def _playback_loop(self) -> None:
        try:
            while True:
                try:
                    track = await self.queue.get(timeout=self.settings.voice_idle_timeout_seconds)
                except TimeoutError:
                    await self._disconnect_after_idle()
                    return

                if self.voice_client is None or not self.voice_client.is_connected():
                    self.current_track = None
                    return

                self.current_track = track
                finished = asyncio.Event()
                playback_error: Exception | None = None
                loop = asyncio.get_running_loop()

                def after(error: Exception | None) -> None:
                    nonlocal playback_error
                    playback_error = error
                    loop.call_soon_threadsafe(finished.set)

                try:
                    source = build_audio_source(track, self.settings)
                    self.voice_client.play(source, after=after)
                except Exception:
                    log.exception("Failed to start playback for track %s in guild %s.", track.title, self.guild_id)
                    self.current_track = None
                    continue

                await finished.wait()
                if playback_error is not None:
                    log.exception(
                        "Playback finished with an error for track %s in guild %s.",
                        track.title,
                        self.guild_id,
                        exc_info=playback_error,
                    )

                self.current_track = None
        except asyncio.CancelledError:
            raise
        finally:
            self.current_track = None
            self._playback_task = None
            self._ensure_idle_disconnect_task()

    async def _idle_disconnect_loop(self) -> None:
        try:
            await asyncio.sleep(self.settings.voice_idle_timeout_seconds)
            async with self._operation_lock:
                if self._is_idle_and_connected():
                    await self._disconnect_after_idle()
        except asyncio.CancelledError:
            raise
        finally:
            if self._idle_disconnect_task is not None and asyncio.current_task() is self._idle_disconnect_task:
                self._idle_disconnect_task = None

    async def _disconnect_after_idle(self) -> None:
        if self.voice_client and self.voice_client.is_connected():
            await self.voice_client.disconnect(force=True)
        self.voice_client = None


class MusicManager:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.resolver = SourceResolver(settings)
        self._players: dict[int, GuildMusicPlayer] = {}

    def get_player(self, guild_id: int) -> GuildMusicPlayer:
        player = self._players.get(guild_id)
        if player is None:
            player = GuildMusicPlayer(guild_id, self.settings)
            self._players[guild_id] = player
        return player

    async def shutdown(self) -> None:
        players = list(self._players.values())
        self._players.clear()
        for player in players:
            await player.disconnect()
