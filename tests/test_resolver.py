from pathlib import Path
from types import SimpleNamespace

import pytest

from discord_music_bot.config import Settings
from discord_music_bot.music.resolver import SourceResolver


@pytest.mark.asyncio
async def test_resolver_handles_local_file(tmp_path: Path) -> None:
    audio_file = tmp_path / "song.mp3"
    audio_file.write_bytes(b"fake audio")

    settings = Settings.from_mapping({"DISCORD_BOT_TOKEN": "token"})
    resolver = SourceResolver(settings)

    track = await resolver.resolve(str(audio_file), SimpleNamespace(id=42))

    assert track.title == "song"
    assert track.local_path == audio_file.resolve()
    assert track.playback_url == str(audio_file)
    assert track.requester_id == 42


@pytest.mark.asyncio
async def test_resolver_handles_explicit_playlist(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = Settings.from_mapping({"DISCORD_BOT_TOKEN": "token"})
    resolver = SourceResolver(settings)

    playlist_info = {
        "_type": "playlist",
        "title": "My Playlist",
        "entries": [
            {
                "title": "First Track",
                "duration": 120,
                "webpage_url": "https://example.com/track1",
                "extractor": "Example",
            },
            {
                "title": "Second Track",
                "duration": 180,
                "webpage_url": "https://example.com/track2",
                "extractor": "Example",
            },
        ],
    }

    monkeypatch.setattr(resolver, "_extract_info", lambda query: playlist_info)
    resolved = await resolver.resolve_many("https://example.com/playlist/123", SimpleNamespace(id=42))

    assert resolved.is_playlist is True
    assert resolved.title == "My Playlist"
    assert len(resolved.tracks) == 2
    assert resolved.tracks[0].title == "First Track"
    assert resolved.tracks[1].playback_url == "https://example.com/track2"


@pytest.mark.asyncio
async def test_resolver_keeps_search_results_as_single_track(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = Settings.from_mapping({"DISCORD_BOT_TOKEN": "token"})
    resolver = SourceResolver(settings)

    search_info = {
        "_type": "playlist",
        "title": "Search Results",
        "entries": [
            {
                "title": "Found Track",
                "duration": 200,
                "webpage_url": "https://example.com/track-found",
                "extractor": "Example",
            }
        ],
    }

    monkeypatch.setattr(resolver, "_extract_info", lambda query: search_info)
    resolved = await resolver.resolve_many("some search query", SimpleNamespace(id=7))

    assert resolved.is_playlist is False
    assert len(resolved.tracks) == 1
    assert resolved.tracks[0].title == "Found Track"
