from pathlib import Path

from discord_music_bot.config import ResponseVisibilityMode, Settings


def test_settings_use_global_proxy_fallback(tmp_path: Path) -> None:
    ffmpeg_path = tmp_path / "ffmpeg.exe"
    ffmpeg_path.write_text("", encoding="utf-8")
    cookies_path = tmp_path / "cookies.txt"
    cookies_path.write_text("# Netscape HTTP Cookie File", encoding="utf-8")

    settings = Settings.from_mapping(
        {
            "DISCORD_BOT_TOKEN": "token",
            "GLOBAL_PROXY_URL": "socks5://127.0.0.1:1080",
            "YTDLP_COOKIE_FILE": str(cookies_path),
            "FFMPEG_PATH": str(ffmpeg_path),
        }
    )

    assert settings.discord_proxy_url == "socks5://127.0.0.1:1080"
    assert settings.ytdlp_proxy_url == "socks5://127.0.0.1:1080"
    assert settings.ytdlp_cookie_file == cookies_path
    assert settings.ffmpeg_path == str(ffmpeg_path)
    assert settings.voice_idle_timeout_seconds == 300
    assert settings.queue_limit == 50
    assert settings.response_visibility_mode is ResponseVisibilityMode.PRIVATE


def test_settings_allow_service_specific_overrides() -> None:
    settings = Settings.from_mapping(
        {
            "DISCORD_BOT_TOKEN": "token",
            "GLOBAL_PROXY_URL": "socks5://127.0.0.1:1080",
            "DISCORD_PROXY_URL": "socks5://127.0.0.1:2080",
            "YTDLP_PROXY_URL": "socks5://127.0.0.1:3080",
            "VOICE_IDLE_TIMEOUT_SECONDS": "120",
            "QUEUE_LIMIT": "10",
        }
    )

    assert settings.discord_proxy_url == "socks5://127.0.0.1:2080"
    assert settings.ytdlp_proxy_url == "socks5://127.0.0.1:3080"
    assert settings.voice_idle_timeout_seconds == 120
    assert settings.queue_limit == 10
    assert settings.response_visibility_mode is ResponseVisibilityMode.PRIVATE


def test_settings_parse_mixed_response_visibility_mode() -> None:
    settings = Settings.from_mapping(
        {
            "DISCORD_BOT_TOKEN": "token",
            "RESPONSE_VISIBILITY_MODE": "mixed",
        }
    )

    assert settings.response_visibility_mode is ResponseVisibilityMode.MIXED
