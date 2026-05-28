from discord_music_bot.cogs.music import should_use_ephemeral_response
from discord_music_bot.config import ResponseVisibilityMode, Settings


def make_settings(mode: ResponseVisibilityMode) -> Settings:
    return Settings.from_mapping(
        {
            "DISCORD_BOT_TOKEN": "token",
            "RESPONSE_VISIBILITY_MODE": mode.value,
        }
    )


def test_private_mode_keeps_all_commands_ephemeral() -> None:
    settings = make_settings(ResponseVisibilityMode.PRIVATE)

    assert should_use_ephemeral_response(settings, "play") is True
    assert should_use_ephemeral_response(settings, "pause") is True
    assert should_use_ephemeral_response(settings, "queue") is True


def test_mixed_mode_makes_public_commands_visible() -> None:
    settings = make_settings(ResponseVisibilityMode.MIXED)

    assert should_use_ephemeral_response(settings, "play") is False
    assert should_use_ephemeral_response(settings, "queue") is False
    assert should_use_ephemeral_response(settings, "nowplaying") is False
    assert should_use_ephemeral_response(settings, "pause") is True
    assert should_use_ephemeral_response(settings, "skip") is True
