# Справочник базы данных

Бот использует SQLAlchemy 2.0 (asyncio). По умолчанию SQLite в `data/bot.db`; при `DATABASE_URL` на Postgres — Postgres. Миграции Alembic применяются автоматически при каждом запуске; новая миграция:

```bash
alembic revision --autogenerate -m "описание"
```

## Таблицы

| Таблица | Что хранит |
|---|---|
| `users` | Пользователи бота: id, имя, часовой пояс, время сводки, пароль `/wipe` (хеш scrypt) |
| `notes` | Заметки: текст, `search_text` (текст в нижнем регистре для поиска), время создания и правки |
| `reminders` | Напоминания: время (UTC), повтор `daily` / `weekdays` / `weekly`, флаг активности |
| `business_connections` | Подключения Telegram Business: владелец, включено/выключено |
| `archived_messages` | Сообщения из личных чатов владельца: текст, медиа (`file_id`), даты отправки, правки, удаления |
| `message_edits` | Предыдущие версии текста при правке («было») |
| `user_topics` | Постоянные темы в чате с ботом (режим тем Telegram) |
| `cluster_nodes` | Узлы при общем Postgres (лидерство, приоритет, последняя отметка) |
| `app_state` | Служебное состояние: профиль бота (`bot_profile`), время последнего бэкапа |
| `research_watches` | Наблюдения за упоминаниями (`/watch`) |
| `research_seen_posts` | Уже отправленные посты наблюдений (чтобы не присылать дважды) |

## Соглашения о времени

- Время в базе — UTC, без часового пояса; в хендлерах переводится в `ZoneInfo(user.timezone)`.
- Поиск по заметкам работает по `search_text` (поиск по словам и тегам).

## Бэкап и восстановление

Бэкап всей базы в один файл `.json.gz` (одинаково для SQLite и Postgres), таблица `cluster_nodes` пропускается (живое состояние узлов не переносится):

```bash
python -m tg_assistant.backup export backup.json.gz
python -m tg_assistant.backup restore backup.json.gz   # в пустую базу по DATABASE_URL
```

Бот сам присылает такой файл администраторам (`ADMIN_IDS`) раз в `BACKUP_INTERVAL_HOURS`. Перенос между базами (например, SQLite → Postgres):

```bash
python -m tg_assistant.copy_db sqlite+aiosqlite:///data/bot.db postgresql+asyncpg://…
```

Целевая база должна быть пустой; обе базы приводятся к последней схеме миграциями.
