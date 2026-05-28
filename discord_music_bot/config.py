from __future__ import annotations

import os
import shutil
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Mapping

from dotenv import load_dotenv


class ConfigError(ValueError):
    pass


class ResponseVisibilityMode(str, Enum):
    PRIVATE = "private"
    MIXED = "mixed"


def _clean_optional(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None


def _parse_positive_int(raw: str | None, *, field_name: str, default: int | None = None) -> int | None:
    value = _clean_optional(raw)
    if value is None:
        return default

    try:
        parsed = int(value)
    except ValueError as exc:
        raise ConfigError(f"{field_name} must be an integer.") from exc

    if parsed <= 0:
        raise ConfigError(f"{field_name} must be greater than zero.")

    return parsed


def _resolve_ffmpeg_path(raw: str | None) -> str:
    candidate = _clean_optional(raw) or "ffmpeg"
    if Path(candidate).exists():
        return candidate

    resolved = shutil.which(candidate)
    return resolved or candidate


def _parse_response_visibility_mode(raw: str | None) -> ResponseVisibilityMode:
    value = (_clean_optional(raw) or ResponseVisibilityMode.PRIVATE.value).lower()
    try:
        return ResponseVisibilityMode(value)
    except ValueError as exc:
        valid_values = ", ".join(mode.value for mode in ResponseVisibilityMode)
        raise ConfigError(f"RESPONSE_VISIBILITY_MODE must be one of: {valid_values}.") from exc


@dataclass(frozen=True, slots=True)
class Settings:
    discord_bot_token: str
    app_command_guild_id: int | None
    log_level: str
    ffmpeg_path: str
    discord_proxy_url: str | None
    ytdlp_proxy_url: str | None
    ytdlp_cookie_file: Path | None
    voice_idle_timeout_seconds: int
    queue_limit: int
    response_visibility_mode: ResponseVisibilityMode

    @classmethod
    def from_mapping(cls, env: Mapping[str, str | None]) -> "Settings":
        token = _clean_optional(env.get("DISCORD_BOT_TOKEN"))
        if token is None:
            raise ConfigError("DISCORD_BOT_TOKEN is required.")

        global_proxy = _clean_optional(env.get("GLOBAL_PROXY_URL"))
        discord_proxy = _clean_optional(env.get("DISCORD_PROXY_URL")) or global_proxy
        ytdlp_proxy = _clean_optional(env.get("YTDLP_PROXY_URL")) or global_proxy

        cookie_file_raw = _clean_optional(env.get("YTDLP_COOKIE_FILE"))
        cookie_file = Path(cookie_file_raw).expanduser() if cookie_file_raw else None

        guild_id = _parse_positive_int(
            env.get("APP_COMMAND_GUILD_ID"),
            field_name="APP_COMMAND_GUILD_ID",
        )
        voice_idle_timeout_seconds = _parse_positive_int(
            env.get("VOICE_IDLE_TIMEOUT_SECONDS"),
            field_name="VOICE_IDLE_TIMEOUT_SECONDS",
            default=300,
        )
        queue_limit = _parse_positive_int(
            env.get("QUEUE_LIMIT"),
            field_name="QUEUE_LIMIT",
            default=50,
        )

        return cls(
            discord_bot_token=token,
            app_command_guild_id=guild_id,
            log_level=(_clean_optional(env.get("LOG_LEVEL")) or "INFO").upper(),
            ffmpeg_path=_resolve_ffmpeg_path(env.get("FFMPEG_PATH")),
            discord_proxy_url=discord_proxy,
            ytdlp_proxy_url=ytdlp_proxy,
            ytdlp_cookie_file=cookie_file,
            voice_idle_timeout_seconds=voice_idle_timeout_seconds or 300,
            queue_limit=queue_limit or 50,
            response_visibility_mode=_parse_response_visibility_mode(env.get("RESPONSE_VISIBILITY_MODE")),
        )


def load_settings() -> Settings:
    load_dotenv(override=False)
    return Settings.from_mapping(os.environ)
