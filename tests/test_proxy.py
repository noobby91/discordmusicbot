import aiohttp
from aiohttp_socks import ProxyConnector
import pytest

from discord_music_bot.proxy import build_discord_proxy_settings


@pytest.mark.asyncio
async def test_build_discord_proxy_settings_for_socks() -> None:
    settings = build_discord_proxy_settings("socks5://127.0.0.1:1080")

    assert isinstance(settings.connector, ProxyConnector)
    assert settings.proxy is None
    assert settings.proxy_auth is None
    await settings.connector.close()


def test_build_discord_proxy_settings_for_http_with_auth() -> None:
    settings = build_discord_proxy_settings("http://user:pass@127.0.0.1:8080")

    assert settings.connector is None
    assert settings.proxy == "http://127.0.0.1:8080"
    assert isinstance(settings.proxy_auth, aiohttp.BasicAuth)
    assert settings.proxy_auth.login == "user"
    assert settings.proxy_auth.password == "pass"
