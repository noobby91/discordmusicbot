from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import SplitResult, urlsplit, urlunsplit

import aiohttp
from aiohttp_socks import ProxyConnector


SOCKS_SCHEMES = {"socks4", "socks4a", "socks5", "socks5h"}
HTTP_SCHEMES = {"http", "https"}


@dataclass(slots=True)
class DiscordProxySettings:
    connector: aiohttp.BaseConnector | None = None
    proxy: str | None = None
    proxy_auth: aiohttp.BasicAuth | None = None


def _strip_auth(parts: SplitResult) -> str:
    host = parts.hostname or ""
    if ":" in host and not host.startswith("["):
        host = f"[{host}]"
    port = f":{parts.port}" if parts.port else ""
    netloc = f"{host}{port}"
    return urlunsplit((parts.scheme, netloc, parts.path, parts.query, parts.fragment))


def build_discord_proxy_settings(proxy_url: str | None) -> DiscordProxySettings:
    if not proxy_url:
        return DiscordProxySettings()

    parts = urlsplit(proxy_url)
    scheme = parts.scheme.lower()

    if scheme in SOCKS_SCHEMES:
        return DiscordProxySettings(connector=ProxyConnector.from_url(proxy_url))

    if scheme in HTTP_SCHEMES:
        auth = None
        if parts.username:
            auth = aiohttp.BasicAuth(parts.username, parts.password or "")
        return DiscordProxySettings(proxy=_strip_auth(parts), proxy_auth=auth)

    raise ValueError(
        "Unsupported Discord proxy scheme. Use socks4, socks4a, socks5, socks5h, http, or https."
    )
