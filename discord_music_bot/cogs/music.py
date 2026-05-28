from __future__ import annotations

from typing import Iterable

import discord
from discord import app_commands
from discord.ext import commands

from discord_music_bot.config import ResponseVisibilityMode, Settings
from discord_music_bot.music.errors import QueueLimitReachedError, TrackResolutionError
from discord_music_bot.music.player import GuildMusicPlayer, MusicManager
from discord_music_bot.utils import format_duration


PUBLIC_COMMANDS_IN_MIXED_MODE = frozenset({"play", "queue", "nowplaying"})


async def send_response(
    interaction: discord.Interaction,
    content: str,
    *,
    ephemeral: bool = False,
) -> None:
    if interaction.response.is_done():
        await interaction.followup.send(content, ephemeral=ephemeral)
    else:
        await interaction.response.send_message(content, ephemeral=ephemeral)


def _voice_channel_of(interaction: discord.Interaction) -> discord.VoiceChannel | discord.StageChannel | None:
    if not isinstance(interaction.user, discord.Member):
        return None
    state = interaction.user.voice
    if state is None:
        return None
    channel = state.channel
    if isinstance(channel, (discord.VoiceChannel, discord.StageChannel)):
        return channel
    return None


def _is_same_voice_channel(interaction: discord.Interaction, player: GuildMusicPlayer) -> bool:
    user_channel = _voice_channel_of(interaction)
    bot_channel = player.voice_channel
    return user_channel is not None and bot_channel is not None and user_channel.id == bot_channel.id


def _format_queue_lines(current: str | None, queued: Iterable[str]) -> str:
    lines = []
    if current:
        lines.append(f"Now playing: {current}")
    lines.extend(queued)
    return "\n".join(lines)


def should_use_ephemeral_response(settings: Settings, command_name: str) -> bool:
    if settings.response_visibility_mode is ResponseVisibilityMode.PRIVATE:
        return True

    return command_name not in PUBLIC_COMMANDS_IN_MIXED_MODE


class MusicCog(commands.Cog):
    def __init__(self, bot: commands.Bot, manager: MusicManager, settings: Settings) -> None:
        self.bot = bot
        self.manager = manager
        self.settings = settings

    def _get_player(self, interaction: discord.Interaction) -> GuildMusicPlayer:
        if interaction.guild is None:
            raise app_commands.CheckFailure("This command can only be used in a server.")
        return self.manager.get_player(interaction.guild.id)

    async def _send_command_response(
        self,
        interaction: discord.Interaction,
        command_name: str,
        content: str,
        *,
        ephemeral: bool | None = None,
    ) -> None:
        target_ephemeral = should_use_ephemeral_response(self.settings, command_name) if ephemeral is None else ephemeral
        await send_response(interaction, content, ephemeral=target_ephemeral)

    async def _ensure_user_voice_channel(
        self,
        interaction: discord.Interaction,
        *,
        command_name: str,
    ) -> discord.VoiceChannel | discord.StageChannel | None:
        channel = _voice_channel_of(interaction)
        if channel is None:
            await self._send_command_response(
                interaction,
                command_name,
                "Join a voice channel first, then try again.",
                ephemeral=True,
            )
        return channel

    @app_commands.command(name="join", description="Connect the bot to your current voice channel.")
    @app_commands.guild_only()
    async def join(self, interaction: discord.Interaction) -> None:
        channel = await self._ensure_user_voice_channel(interaction, command_name="join")
        if channel is None:
            return

        player = self._get_player(interaction)
        await player.connect(channel)
        await self._send_command_response(interaction, "join", f"Connected to **{channel.name}**.")

    @app_commands.command(name="leave", description="Disconnect the bot and clear the queue.")
    @app_commands.guild_only()
    async def leave(self, interaction: discord.Interaction) -> None:
        player = self._get_player(interaction)
        if player.voice_channel is None:
            await self._send_command_response(
                interaction,
                "leave",
                "The bot is not connected to a voice channel.",
                ephemeral=True,
            )
            return

        if not _is_same_voice_channel(interaction, player):
            await self._send_command_response(
                interaction,
                "leave",
                "You need to be in the same voice channel as the bot.",
                ephemeral=True,
            )
            return

        await player.disconnect()
        await self._send_command_response(interaction, "leave", "Disconnected and cleared the queue.")

    @app_commands.command(name="play", description="Play a local file, URL, or search query.")
    @app_commands.describe(query="A local path, direct URL, supported site URL, or search term.")
    @app_commands.guild_only()
    async def play(self, interaction: discord.Interaction, query: str) -> None:
        channel = await self._ensure_user_voice_channel(interaction, command_name="play")
        if channel is None:
            return

        player = self._get_player(interaction)
        if player.voice_channel and player.voice_channel.id != channel.id and player.is_busy:
            await self._send_command_response(
                interaction,
                "play",
                "The bot is already busy in another voice channel.",
                ephemeral=True,
            )
            return

        await interaction.response.defer(thinking=True, ephemeral=should_use_ephemeral_response(self.settings, "play"))

        try:
            resolved = await self.manager.resolver.resolve_many(query, interaction.user)
            resolved_tracks = list(resolved.tracks)
            if resolved.is_playlist:
                if player.remaining_queue_capacity <= 0:
                    raise QueueLimitReachedError("Queue limit reached.")
                tracks = resolved_tracks
            else:
                if player.remaining_queue_capacity <= 0:
                    raise QueueLimitReachedError("Queue limit reached.")
                tracks = resolved_tracks
        except TrackResolutionError as exc:
            await self._send_command_response(
                interaction,
                "play",
                f"Could not resolve that track: {exc}",
            )
            return
        except QueueLimitReachedError:
            await self._send_command_response(
                interaction,
                "play",
                f"The queue is full. Maximum size is {self.settings.queue_limit} tracks.",
            )
            return

        await player.connect(channel)

        try:
            if resolved.is_playlist:
                position, added_count = await player.enqueue_many(tracks, allow_partial=True)
                tracks = tracks[:added_count]
                skipped_due_queue_limit = len(resolved_tracks) - added_count
            else:
                position, _ = await player.enqueue_many(tracks)
                skipped_due_queue_limit = 0
        except QueueLimitReachedError:
            await self._send_command_response(
                interaction,
                "play",
                f"The queue is full. Maximum size is {self.settings.queue_limit} tracks.",
            )
            return

        if resolved.is_playlist:
            playlist_title = resolved.title or "Playlist"
            if position == 1:
                message = (
                    f"Queued playlist **{playlist_title}** with **{len(tracks)}** tracks and playback will start shortly."
                )
            else:
                message = (
                    f"Queued playlist **{playlist_title}** with **{len(tracks)}** tracks starting at position **{position}**."
                )
            if resolved.skipped_entries:
                suffix = "item" if resolved.skipped_entries == 1 else "items"
                message += f" Skipped **{resolved.skipped_entries}** unavailable or unplayable {suffix}."
            if skipped_due_queue_limit:
                suffix = "track" if skipped_due_queue_limit == 1 else "tracks"
                message += f" **{skipped_due_queue_limit}** {suffix} could not be added because the queue is full."
        else:
            track = tracks[0]
            duration = format_duration(track.duration_seconds)
            if position == 1:
                message = f"Queued **{track.title}** (`{duration}`) and playback will start shortly."
            else:
                message = f"Queued **{track.title}** (`{duration}`) at position **{position}**."

        await self._send_command_response(interaction, "play", message)

    @app_commands.command(name="pause", description="Pause the current track.")
    @app_commands.guild_only()
    async def pause(self, interaction: discord.Interaction) -> None:
        player = self._get_player(interaction)
        if not _is_same_voice_channel(interaction, player):
            await self._send_command_response(
                interaction,
                "pause",
                "You need to be in the same voice channel as the bot.",
                ephemeral=True,
            )
            return

        if player.pause():
            await self._send_command_response(interaction, "pause", "Playback paused.")
            return

        await self._send_command_response(interaction, "pause", "Nothing is currently playing.", ephemeral=True)

    @app_commands.command(name="resume", description="Resume the paused track.")
    @app_commands.guild_only()
    async def resume(self, interaction: discord.Interaction) -> None:
        player = self._get_player(interaction)
        if not _is_same_voice_channel(interaction, player):
            await self._send_command_response(
                interaction,
                "resume",
                "You need to be in the same voice channel as the bot.",
                ephemeral=True,
            )
            return

        if player.resume():
            await self._send_command_response(interaction, "resume", "Playback resumed.")
            return

        await self._send_command_response(interaction, "resume", "Nothing is paused right now.", ephemeral=True)

    @app_commands.command(name="skip", description="Skip the current track.")
    @app_commands.guild_only()
    async def skip(self, interaction: discord.Interaction) -> None:
        player = self._get_player(interaction)
        if not _is_same_voice_channel(interaction, player):
            await self._send_command_response(
                interaction,
                "skip",
                "You need to be in the same voice channel as the bot.",
                ephemeral=True,
            )
            return

        skipped_title = player.current_track.title if player.current_track else None
        if player.skip():
            await self._send_command_response(interaction, "skip", f"Skipped **{skipped_title or 'the current track'}**.")
            return

        await self._send_command_response(interaction, "skip", "Nothing is currently playing.", ephemeral=True)

    @app_commands.command(name="stop", description="Stop playback and clear the queue.")
    @app_commands.guild_only()
    async def stop(self, interaction: discord.Interaction) -> None:
        player = self._get_player(interaction)
        if not _is_same_voice_channel(interaction, player):
            await self._send_command_response(
                interaction,
                "stop",
                "You need to be in the same voice channel as the bot.",
                ephemeral=True,
            )
            return

        if player.stop():
            await self._send_command_response(interaction, "stop", "Stopped playback and cleared the queue.")
            return

        await self._send_command_response(interaction, "stop", "There was nothing to stop.", ephemeral=True)

    @app_commands.command(name="queue", description="Show the current queue.")
    @app_commands.guild_only()
    async def queue(self, interaction: discord.Interaction) -> None:
        player = self._get_player(interaction)
        queued_tracks = player.queue_snapshot()
        if not queued_tracks and player.current_track is None:
            await self._send_command_response(interaction, "queue", "The queue is empty.")
            return

        current = None
        if player.current_track is not None:
            current = f"**{player.current_track.title}** (`{format_duration(player.current_track.duration_seconds)}`)"

        queue_lines = []
        for index, track in enumerate(queued_tracks[:10], start=1):
            queue_lines.append(
                f"{index}. **{track.title}** (`{format_duration(track.duration_seconds)}`) requested by <@{track.requester_id}>"
            )

        if len(queued_tracks) > 10:
            queue_lines.append(f"...and {len(queued_tracks) - 10} more track(s).")

        await self._send_command_response(interaction, "queue", _format_queue_lines(current, queue_lines))

    @app_commands.command(name="nowplaying", description="Show the currently playing track.")
    @app_commands.guild_only()
    async def now_playing(self, interaction: discord.Interaction) -> None:
        player = self._get_player(interaction)
        track = player.current_track
        if track is None:
            await self._send_command_response(interaction, "nowplaying", "Nothing is currently playing.")
            return

        await self._send_command_response(
            interaction,
            "nowplaying",
            f"Now playing **{track.title}** (`{format_duration(track.duration_seconds)}`) requested by <@{track.requester_id}>.",
        )
