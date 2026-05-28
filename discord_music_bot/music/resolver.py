from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any

import discord
import yt_dlp

from discord_music_bot.config import Settings
from discord_music_bot.music.errors import TrackResolutionError
from discord_music_bot.music.models import ResolvedQuery, Track
from discord_music_bot.utils import is_probable_url


class SourceResolver:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    async def resolve(self, query: str, requester: discord.abc.User) -> Track:
        resolved = await self.resolve_many(query, requester)
        return resolved.tracks[0]

    async def resolve_many(self, query: str, requester: discord.abc.User) -> ResolvedQuery:
        local_path = Path(query).expanduser()
        if local_path.exists() and local_path.is_file():
            return ResolvedQuery(
                tracks=(
                    Track(
                        title=local_path.stem,
                        playback_url=str(local_path),
                        webpage_url=None,
                        duration_seconds=None,
                        requester_id=requester.id,
                        source_label="local",
                        local_path=local_path.resolve(),
                    ),
                ),
                is_playlist=False,
                title=local_path.stem,
            )

        info = await asyncio.to_thread(self._extract_info, query)
        return self._resolved_query_from_info(info, query, requester.id)

    def _extract_info(self, query: str) -> dict[str, Any]:
        options: dict[str, Any] = {
            "format": "bestaudio/best",
            "quiet": True,
            "no_warnings": True,
            "skip_download": True,
            "default_search": "ytsearch1",
            "extract_flat": False,
            "cachedir": False,
        }

        if self.settings.ytdlp_proxy_url:
            options["proxy"] = self.settings.ytdlp_proxy_url

        if self.settings.ytdlp_cookie_file:
            options["cookiefile"] = str(self.settings.ytdlp_cookie_file)

        try:
            with yt_dlp.YoutubeDL(options) as ydl:
                info = ydl.extract_info(query, download=False)
        except yt_dlp.utils.DownloadError as exc:
            raise TrackResolutionError(str(exc)) from exc
        except Exception as exc:
            raise TrackResolutionError("Unexpected extractor error.") from exc

        if info is None:
            raise TrackResolutionError("No media information was returned.")

        return info

    def _resolved_query_from_info(self, info: dict[str, Any], query: str, requester_id: int) -> ResolvedQuery:
        if self._is_explicit_playlist_result(query, info):
            entries = [entry for entry in info.get("entries", []) if entry]
            if not entries:
                raise TrackResolutionError("No playable entries were found in that playlist.")

            tracks = tuple(self._track_from_info(entry, query, requester_id) for entry in entries)
            return ResolvedQuery(
                tracks=tracks,
                is_playlist=True,
                title=info.get("title") or "Playlist",
            )

        if "entries" in info:
            entries = [entry for entry in info["entries"] if entry]
            if not entries:
                raise TrackResolutionError("No playable entries were found.")
            info = entries[0]

        return ResolvedQuery(
            tracks=(self._track_from_info(info, query, requester_id),),
            is_playlist=False,
            title=info.get("title"),
        )

    @staticmethod
    def _is_explicit_playlist_result(query: str, info: dict[str, Any]) -> bool:
        if not is_probable_url(query):
            return False

        info_type = str(info.get("_type") or "").lower()
        if info_type in {"playlist", "multi_video", "compat_list"}:
            return True

        return False

    @staticmethod
    def _track_from_info(info: dict[str, Any], query: str, requester_id: int) -> Track:
        title = info.get("title") or "Unknown title"
        duration = info.get("duration")
        webpage_url = info.get("webpage_url") or info.get("original_url")

        playback_url = webpage_url or info.get("url")
        if not playback_url and is_probable_url(query):
            playback_url = query

        if not playback_url:
            raise TrackResolutionError("The extractor did not return a playback URL.")

        return Track(
            title=title,
            playback_url=playback_url,
            webpage_url=webpage_url,
            duration_seconds=int(duration) if isinstance(duration, (int, float)) else None,
            requester_id=requester_id,
            source_label=info.get("extractor_key") or info.get("extractor") or "external",
            is_live=bool(info.get("is_live")),
        )
