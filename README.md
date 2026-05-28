# Discord Music Bot

[Русская версия](README_ru.md)

Discord music bot with slash commands, per-server queues, optional SOCKS proxy support, and playlist-aware playback via `yt-dlp`.

## Features
- Slash-command based music controls.
- Playback in Discord voice channels with `discord.py`.
- Per-server queue and current track tracking.
- Local file playback.
- URL and search playback through `yt-dlp`.
- Explicit playlist URL support: playlist links are added as multiple queue items.
- Optional proxy support for Discord and `yt-dlp`.
- Configurable response visibility: fully private or mixed mode.

## Commands
- `/join`
- `/leave`
- `/play query:<url | playlist url | search | local path>`
- `/pause`
- `/resume`
- `/skip`
- `/stop`
- `/queue`
- `/nowplaying`

## Requirements
- Python `3.11` or newer
- `ffmpeg` available in `PATH` or configured via `FFMPEG_PATH`
- A Discord application with a bot token

## Installation
1. Clone or download the project.
2. Create a virtual environment:

```powershell
py -3.11 -m venv .venv
```

3. Activate it:

```powershell
.\.venv\Scripts\Activate.ps1
```

4. Install dependencies:

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

5. Install `ffmpeg`.
6. Copy `.env.example` to `.env`.
7. Fill in your bot token and optional settings.

## Discord Bot Setup
1. Open the Discord Developer Portal: `https://discord.com/developers/applications`
2. Create or select an application.
3. Open the `Bot` section.
4. Copy the bot token and place it into `.env` as `DISCORD_BOT_TOKEN=...`
5. Invite the bot to your server with these scopes:
- `bot`
- `applications.commands`

Recommended permissions:
- `View Channels`
- `Send Messages`
- `Connect`
- `Speak`
- `Use Application Commands`
- `Read Message History`

## Configuration
All runtime settings live in `.env`.

```env
DISCORD_BOT_TOKEN=
APP_COMMAND_GUILD_ID=
LOG_LEVEL=INFO
FFMPEG_PATH=ffmpeg
GLOBAL_PROXY_URL=
DISCORD_PROXY_URL=
YTDLP_PROXY_URL=
YTDLP_COOKIE_FILE=
VOICE_IDLE_TIMEOUT_SECONDS=300
QUEUE_LIMIT=50
RESPONSE_VISIBILITY_MODE=private
```

### Important Settings
- `DISCORD_BOT_TOKEN`: required bot token from Discord Developer Portal.
- `APP_COMMAND_GUILD_ID`: optional server ID for faster slash-command sync on a test server.
- `FFMPEG_PATH`: path to `ffmpeg` if it is not available through `PATH`.
- `QUEUE_LIMIT`: maximum number of queued upcoming tracks per server.
- `VOICE_IDLE_TIMEOUT_SECONDS`: how long the bot stays connected while idle.

### Response Visibility Modes
- `private`: all command responses are ephemeral. This is the default and quietest mode.
- `mixed`: `play`, `queue`, and `nowplaying` are public; control responses remain private.

### Proxy Settings
If all proxy fields are empty, the bot works directly without a proxy.

`GLOBAL_PROXY_URL` acts as a fallback for both Discord and `yt-dlp`.

Examples:

```env
GLOBAL_PROXY_URL=socks5://127.0.0.1:1080
DISCORD_PROXY_URL=socks5://user:pass@127.0.0.1:1080
YTDLP_PROXY_URL=socks5://127.0.0.1:1080
```

`YTDLP_COOKIE_FILE` is optional and can point to a Netscape-format cookie file if a source site requires cookies.

## Playback Notes
- `/play` with a local file path queues that file directly.
- `/play` with a normal URL queues one track.
- `/play` with an explicit playlist URL queues all playable entries from that playlist.
- Explicit playlist URLs are resolved in a fast playlist mode so large playlists are added much faster.
- If the playlist is larger than the remaining queue capacity, the bot adds only the tracks that fit and reports how many were left out.
- Unavailable, removed, or hidden playlist entries are skipped automatically when possible.
- `/play` with a search query uses `yt-dlp` search and queues the first matching result.
- For external media, the bot uses `yt-dlp` piped into `ffmpeg`, which keeps `yt-dlp` proxy settings active during playback.

## Running The Bot
Start the bot from the activated virtual environment:

```powershell
python bot.py
```

## Running Tests
```powershell
python -m pytest
```

## License
This project is licensed under the MIT License.

Third-party dependencies keep their own licenses. This repository's MIT license applies to the project code in this repository, not to bundled or installed third-party packages.

## Credits
Vibe-coded with ChatGPT / GPT-5.
