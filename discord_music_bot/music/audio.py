from __future__ import annotations

import subprocess
import sys

import discord

from discord_music_bot.config import Settings
from discord_music_bot.music.models import Track


CREATE_NO_WINDOW = 0x08000000 if sys.platform == "win32" else 0


class ProxiedYTDLFFmpegAudio(discord.FFmpegOpusAudio):
    def __init__(self, track: Track, settings: Settings) -> None:
        self._ytdlp_process = self._spawn_ytdlp_process(track, settings)
        stdout = self._ytdlp_process.stdout
        if stdout is None:
            raise discord.ClientException("yt-dlp failed to provide stdout for piping.")

        super().__init__(
            stdout,
            pipe=True,
            executable=settings.ffmpeg_path,
            before_options="-nostdin",
            options="-vn",
            stderr=None,
        )

    @staticmethod
    def _spawn_ytdlp_process(track: Track, settings: Settings) -> subprocess.Popen[bytes]:
        command = [
            sys.executable,
            "-m",
            "yt_dlp",
            "--quiet",
            "--no-warnings",
            "--no-progress",
            "--no-playlist",
            "--format",
            "bestaudio/best",
            "--extractor-retries",
            "3",
            "--fragment-retries",
            "3",
            "--output",
            "-",
        ]

        if settings.ytdlp_proxy_url:
            command.extend(["--proxy", settings.ytdlp_proxy_url])

        if settings.ytdlp_cookie_file:
            command.extend(["--cookies", str(settings.ytdlp_cookie_file)])

        command.extend(["--", track.playback_url])

        return subprocess.Popen(
            command,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            creationflags=CREATE_NO_WINDOW,
        )

    def cleanup(self) -> None:
        super().cleanup()
        process = getattr(self, "_ytdlp_process", None)
        if process is None:
            return

        try:
            if process.poll() is None:
                process.kill()
                process.communicate()
        except OSError:
            pass


def build_audio_source(track: Track, settings: Settings) -> discord.AudioSource:
    if track.local_path is not None:
        return discord.FFmpegOpusAudio(
            str(track.local_path),
            executable=settings.ffmpeg_path,
            before_options="-nostdin",
            options="-vn",
            stderr=None,
        )

    return ProxiedYTDLFFmpegAudio(track, settings)
