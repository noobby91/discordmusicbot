# Discord Music Bot

[English version](README.md)

Discord-бот для музыки со slash-командами, очередями по серверам, опциональной поддержкой SOCKS-прокси и воспроизведением через `yt-dlp`, включая явные ссылки на плейлисты.

## Возможности
- Управление музыкой через slash-команды.
- Воспроизведение в голосовых каналах Discord через `discord.py`.
- Отдельная очередь и текущее состояние для каждого сервера.
- Проигрывание локальных файлов.
- Проигрывание URL и поисковых запросов через `yt-dlp`.
- Поддержка явных ссылок на плейлисты: треки из плейлиста добавляются в очередь по отдельности.
- Опциональные прокси для Discord и `yt-dlp`.
- Настраиваемый режим видимости ответов бота: полностью приватный или смешанный.

## Команды
- `/join`
- `/leave`
- `/play query:<url | ссылка на плейлист | поиск | локальный путь>`
- `/pause`
- `/resume`
- `/skip`
- `/stop`
- `/queue`
- `/nowplaying`

## Требования
- Python `3.11` или новее
- Установленный `ffmpeg`, доступный через `PATH`, либо путь в `FFMPEG_PATH`
- Discord-приложение с bot token

## Установка
1. Склонируй или скачай проект.
2. Создай виртуальное окружение:

```powershell
py -3.11 -m venv .venv
```

3. Активируй его:

```powershell
.\.venv\Scripts\Activate.ps1
```

4. Установи зависимости:

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

5. Установи `ffmpeg`.
6. Скопируй `.env.example` в `.env`.
7. Заполни токен бота и при необходимости остальные настройки.

## Настройка Бота В Discord
1. Открой Discord Developer Portal: `https://discord.com/developers/applications`
2. Создай новое приложение или выбери существующее.
3. Перейди в раздел `Bot`.
4. Скопируй bot token и помести его в `.env` как `DISCORD_BOT_TOKEN=...`
5. Пригласи бота на сервер со scope:
- `bot`
- `applications.commands`

Рекомендуемые права:
- `View Channels`
- `Send Messages`
- `Connect`
- `Speak`
- `Use Application Commands`
- `Read Message History`

## Конфигурация
Все настройки запуска лежат в `.env`.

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

### Важные Настройки
- `DISCORD_BOT_TOKEN`: обязательный токен бота из Discord Developer Portal.
- `APP_COMMAND_GUILD_ID`: необязательный ID сервера для быстрой синхронизации slash-команд на тестовом сервере.
- `FFMPEG_PATH`: путь к `ffmpeg`, если он не доступен через `PATH`.
- `QUEUE_LIMIT`: максимальное количество ожидающих треков в очереди на сервер.
- `VOICE_IDLE_TIMEOUT_SECONDS`: сколько секунд бот остается в голосовом канале без музыки.

### Режимы Видимости Ответов
- `private`: все ответы бота приватные. Это режим по умолчанию и самый тихий вариант.
- `mixed`: `play`, `queue` и `nowplaying` видны всем, а служебные ответы управления остаются приватными.

### Настройки Прокси
Если все proxy-поля пустые, бот работает напрямую без прокси.

`GLOBAL_PROXY_URL` используется как запасное значение и для Discord, и для `yt-dlp`.

Примеры:

```env
GLOBAL_PROXY_URL=socks5://127.0.0.1:1080
DISCORD_PROXY_URL=socks5://user:pass@127.0.0.1:1080
YTDLP_PROXY_URL=socks5://127.0.0.1:1080
```

`YTDLP_COOKIE_FILE` необязателен и может указывать на cookie-файл в Netscape-формате, если источник требует cookies.

## Особенности Воспроизведения
- `/play` с локальным путем ставит в очередь локальный файл.
- `/play` с обычной ссылкой ставит в очередь один трек.
- `/play` с явной ссылкой на плейлист ставит в очередь все доступные записи плейлиста.
- `/play` с поисковым запросом использует поиск `yt-dlp` и добавляет первый найденный результат.
- Для внешних источников бот использует связку `yt-dlp -> ffmpeg`, поэтому настройки прокси `yt-dlp` сохраняются и на этапе фактического воспроизведения.

## Запуск Бота
Запусти бота из активированного виртуального окружения:

```powershell
python bot.py
```

## Запуск Тестов
```powershell
python -m pytest
```

## Лицензия
Проект распространяется по лицензии MIT.

Сторонние зависимости сохраняют свои собственные лицензии. Лицензия MIT в этом репозитории относится к коду проекта, а не к установленным или подключенным сторонним пакетам.

## Credits
Vibe-coded with ChatGPT / GPT-5.
