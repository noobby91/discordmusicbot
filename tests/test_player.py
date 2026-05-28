import asyncio

import pytest

from discord_music_bot.config import Settings
from discord_music_bot.music.player import GuildMusicPlayer


class FakeVoiceClient:
    def __init__(self, channel) -> None:
        self.channel = channel
        self._connected = True
        self.disconnected = False

    def is_connected(self) -> bool:
        return self._connected

    async def disconnect(self, *, force: bool = False) -> None:
        self._connected = False
        self.disconnected = True

    def is_playing(self) -> bool:
        return False

    def is_paused(self) -> bool:
        return False


class FakeChannel:
    def __init__(self, channel_id: int) -> None:
        self.id = channel_id
        self.name = "Test Channel"
        self.voice_client = FakeVoiceClient(self)

    async def connect(self, *, self_deaf: bool = True):
        return self.voice_client


@pytest.mark.asyncio
async def test_player_disconnects_after_idle_timeout_when_only_connected() -> None:
    settings = Settings.from_mapping(
        {
            "DISCORD_BOT_TOKEN": "token",
            "VOICE_IDLE_TIMEOUT_SECONDS": "1",
        }
    )
    player = GuildMusicPlayer(guild_id=1, settings=settings)
    channel = FakeChannel(channel_id=123)

    await player.connect(channel)
    assert player.voice_client is channel.voice_client

    await asyncio.sleep(1.2)

    assert channel.voice_client.disconnected is True
    assert player.voice_client is None
