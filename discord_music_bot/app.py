from __future__ import annotations

import asyncio
import logging

import discord
from discord.ext import commands

from discord_music_bot.cogs.music import MusicCog
from discord_music_bot.config import load_settings
from discord_music_bot.logging_utils import configure_logging
from discord_music_bot.music.player import MusicManager
from discord_music_bot.proxy import build_discord_proxy_settings


log = logging.getLogger(__name__)


class MusicBot(commands.Bot):
    def __init__(self) -> None:
        self.settings = load_settings()
        proxy_settings = build_discord_proxy_settings(self.settings.discord_proxy_url)

        intents = discord.Intents(guilds=True, voice_states=True)
        super().__init__(
            command_prefix=commands.when_mentioned,
            help_command=None,
            intents=intents,
            connector=proxy_settings.connector,
            proxy=proxy_settings.proxy,
            proxy_auth=proxy_settings.proxy_auth,
        )

        self.music_manager = MusicManager(self.settings)

    async def setup_hook(self) -> None:
        await self.add_cog(MusicCog(self, self.music_manager, self.settings))

        if self.settings.app_command_guild_id:
            guild = discord.Object(id=self.settings.app_command_guild_id)
            self.tree.copy_global_to(guild=guild)
            synced = await self.tree.sync(guild=guild)
            log.info("Synced %s app commands to guild %s.", len(synced), guild.id)
            return

        synced = await self.tree.sync()
        log.info("Synced %s global app commands.", len(synced))

    async def close(self) -> None:
        await self.music_manager.shutdown()
        await super().close()


async def run_bot() -> None:
    bot = MusicBot()
    try:
        async with bot:
            await bot.start(bot.settings.discord_bot_token)
    except discord.LoginFailure as exc:
        raise SystemExit(
            "Discord rejected DISCORD_BOT_TOKEN. Check that you copied the bot token from the Discord Developer Portal "
            "(Bot -> Reset Token / Copy) and that there are no extra spaces or quotes in .env."
        ) from exc


def main() -> None:
    settings = load_settings()
    configure_logging(settings.log_level)
    asyncio.run(run_bot())
