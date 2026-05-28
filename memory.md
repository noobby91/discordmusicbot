# Project Memory

## Current status
- Project folder was empty at the start of work.
- Goal: build a Discord bot that can stream music into a voice channel.
- User already has a bot token.
- Actual token value is not stored here for security reasons.
- Created `.env` for local token storage.
- Created `.gitignore` with `.env` excluded.
- Created `.venv` and installed required Python dependencies.
- Implemented a working Discord music bot skeleton with slash commands and tests.

## Constraints and notes
- Use this file as the first reference for project context when details need to be recalled.
- Keep secrets out of version-controlled files.
- Next requested task: prepare a detailed implementation plan and requirements list.

## Recommended technical baseline
- Primary language: Python.
- Recommended library: `discord.py` with voice support.
- Audio playback backend: FFmpeg.
- Preferred command interface: slash commands, so the bot can work without depending on message content intent.
- Optional media extraction layer for URLs/search: `yt-dlp`.

## MVP direction
- First version should support: join, leave, play, pause, resume, skip, stop, queue, now playing.
- Safer rollout path:
- Stage 1: local files or direct audio stream URLs.
- Stage 2: external site URLs/search via `yt-dlp`.
- Token should be stored in `.env`, not in repository files.

## Implemented project structure
- Entry point: `bot.py`
- Package: `discord_music_bot/`
- Music commands: `discord_music_bot/cogs/music.py`
- Config loading: `discord_music_bot/config.py`
- Proxy handling: `discord_music_bot/proxy.py`
- Music queue/player/resolver: `discord_music_bot/music/`
- Tests: `tests/`

## Implemented behavior
- Slash commands: `/join`, `/leave`, `/play`, `/pause`, `/resume`, `/skip`, `/stop`, `/queue`, `/nowplaying`
- Per-guild queue and playback state.
- Local file playback through FFmpeg.
- URL/search playback through `yt-dlp`.
- Explicit playlist URL support: `/play` can enqueue multiple tracks when the source resolves to a playlist URL.
- Explicit playlist URLs are resolved through a fast flat-playlist path instead of full per-track extraction during `/play`.
- If a playlist is larger than the remaining queue capacity, the bot adds as many tracks as fit and reports how many were left out.
- Unavailable, removed, or hidden playlist entries are skipped automatically when possible.
- Idle disconnect now also works for the state "connected to voice but nothing was queued/started", not only through the playback loop timeout path.
- Configurable response visibility mode through `RESPONSE_VISIBILITY_MODE`.
- Default mode is `private` for maximum quietness.
- Supported modes:
- `private`: all bot replies are ephemeral.
- `mixed`: `play`, `queue`, and `nowplaying` are public; control replies stay private.
- Optional proxy config:
- `GLOBAL_PROXY_URL` is fallback for both services.
- `DISCORD_PROXY_URL` can be set separately.
- `YTDLP_PROXY_URL` can be set separately.
- For external tracks, playback uses `yt-dlp` piped into `ffmpeg`, so the extractor/downloader path keeps the `yt-dlp` proxy instead of resolving a direct media URL and bypassing it.

## Documentation
- Main README updated with installation, configuration, running, testing, playlist behavior, MIT license note, and credits block.
- Added Russian documentation file: `README_ru.md`.
- English and Russian READMEs link to each other.
- Added repository `LICENSE` file with MIT license.

## GitHub readiness
- `.gitignore` now excludes local env variants, logs, and common cookie filenames in addition to `.env` and `.venv`.
- Secret scan across tracked-style project files did not find exposed live tokens; only placeholder config snippets remain in docs and `.env.example`.
- Project initialized as a git repository on branch `main`.
- First commit created: `bb26b3a Initial commit`.
- Public GitHub repository created and pushed: `https://github.com/noobby91/discordmusicbot`

## Verification
- Virtual environment created with Python 3.11.
- Installed packages include `discord.py[voice]`, `python-dotenv`, `yt-dlp`, `aiohttp-socks`, `pytest`, `pytest-asyncio`.
- `pytest` passes: 18 tests.
