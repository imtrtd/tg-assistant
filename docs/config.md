# Справочник конфигурации

Все настройки — через переменные окружения и файл `.env` (класс `Settings`, pydantic-settings). Секреты не коммитить; `.env.example` — шаблон без значений.

## Основные

| Переменная | По умолчанию | Что делает |
|---|---|---|
| `TELEGRAM_BOT_TOKEN` (синоним `BOT_TOKEN`) | пусто (боту обязателен) | Токен бота от @BotFather |
| `ALLOWED_USER_IDS` | пусто (доступ закрыт всем) | Telegram id через запятую; свой id бот покажет сам |
| `ADMIN_IDS` | пусто | Кому присылать ошибки, запуск узла и бэкапы |
| `DATABASE_URL` | `sqlite+aiosqlite:///data/bot.db` | База: SQLite по умолчанию, или `postgresql+asyncpg://…` |
| `DEFAULT_TIMEZONE` | `Europe/Moscow` | Часовой пояс новых пользователей |
| `LOG_LEVEL` | `INFO` | `DEBUG`, `INFO`, `WARNING`, `ERROR` |

## Веб-интерфейс и мини-приложение

| Переменная | По умолчанию | Что делает |
|---|---|---|
| `WEB_APP_URL` | пусто | Адрес веб-интерфейса и мини-приложения. Пусто — веб выключен; в Docker бот сам откроет туннель Cloudflare |
| `WEB_TUNNEL` | `auto` | `auto` — туннель в Docker без своего HTTPS; `on` — и вне Docker, если `cloudflared` в `PATH`; `off` — не запускать |
| `WEB_TUNNEL_METRICS_URL` | пусто | Адрес метрик чужого `cloudflared` (например `http://cloudflared:2000`) |
| `WEB_DOMAIN` | пусто | Домен для Caddy (ставится одной командой `deploy/setup-domain.sh`) |
| `WEB_HOST` | `0.0.0.0` | Хост веб-сервера |
| `WEB_PORT` (синонимы `WEB_PORT`, `PORT`) | `8080` | Порт веб-сервера (хостинги передают через `PORT`) |
| `WEB_ONLY` | `false` | Только веб-интерфейс без Telegram-бота и туннеля; сам включается в Cloud Run (`K_SERVICE`) |
| `RAILWAY_PUBLIC_DOMAIN` | пусто | Если `WEB_APP_URL` пуст, адрес берётся отсюда (Railway) |
| `BOT_USERNAME` | пусто | Имя бота без `@` для кнопки «Войти через Telegram». Пусто — бот узнаёт его сам при старте |
| `BOT_SETTINGS_SYNC` | `true` | Бот сам ставит себе команды, описания, кнопку меню и режимы через Bot API; `false` — только в @BotFather |

## Два экземпляра на одной базе (ПК + облако)

| Переменная | По умолчанию | Что делает |
|---|---|---|
| `NODE_NAME` | имя хоста | Имя узла в логах и таблице `cluster_nodes` |
| `NODE_PRIORITY` | `0` | Кто главный: ПК — `10`, облако — `0` |
| `LEADER_INTERVAL` | `10` | Секунды между отметками узлов о лидерстве |

## Надёжность

| Переменная | По умолчанию | Что делает |
|---|---|---|
| `HEARTBEAT_FILE` | `data/heartbeat` | Файл отметок живости для сторожа и `HEALTHCHECK` |
| `HEALTHCHECK_PING_URL` | пусто | Адрес проверки на healthchecks.io (бесплатно) |
| `BACKUP_INTERVAL_HOURS` | `24` | Как часто присылать бэкап базы админам; `0` — выключить |

## Публичный поиск (Telethon)

Поиск выключен, пока не заданы все три секрета: `API_ID`, `API_HASH`, `TELEGRAM_SESSION` (синоним `SESSION_STRING`). Строку сессии получайте локально: `python -m tg_assistant.research.login`.

| Переменная | Синонимы | По умолчанию | Что делает |
|---|---|---|---|
| `API_ID` | `TELEGRAM_API_ID` | пусто | Число с https://my.telegram.org |
| `API_HASH` | `TELEGRAM_API_HASH` | пусто | Строка с той же страницы |
| `TELEGRAM_SESSION` | `SESSION_STRING` | пусто | Строка `StringSession`, не файл `.session` |
| `RESEARCH_WATCH_INTERVAL_SECONDS` | `WATCH_INTERVAL_SECONDS` | `300` | Секунды между проверками наблюдений |
| `RESEARCH_SEARCH_LIMIT` | `SEARCH_LIMIT` | `20` | Лимит постов в `/search` |
| `RESEARCH_FIND_LIMIT` | `FIND_LIMIT` | `20` | Лимит каналов в `/sources` |
| `RESEARCH_CHANNEL_HISTORY_LIMIT` | `CHANNEL_HISTORY_LIMIT` | `100` | Глубина истории канала в `/channel` |
| `RESEARCH_FLOOD_MAX_WAIT_SECONDS` | `FLOOD_MAX_WAIT_SECONDS` | `120` | Максимальный FloodWait, который пережидаем |
| `RESEARCH_FLOOD_RETRIES` | `FLOOD_RETRIES` | `5` | Повторов при длинном FloodWait |
| `RESEARCH_RATE_LIMIT_COMMANDS` | `RATE_LIMIT_COMMANDS` | `8` | Команд поиска на пользователя |
| `RESEARCH_RATE_LIMIT_WINDOW_SECONDS` | `RATE_LIMIT_WINDOW_SECONDS` | `60` | Окно лимита команд, секунды |

## Имена ключей в коде

В Python настройки читаются через `config.Settings`, например `settings.telegram_bot_token`, `settings.allowed_user_ids`, `settings.database_url`. Алиасы переменных окружения работают в обе стороны (например, `BOT_TOKEN` вместо `TELEGRAM_BOT_TOKEN`).
