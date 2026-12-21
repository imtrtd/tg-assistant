# tg-assistant

Telegram-бот для личной рутины: заметки, напоминания, архив чатов и поиск по публичным каналам. Работает в чате, в мини-приложении Telegram и в браузере.

## Зачем

Заметки, напоминания и важные сообщения обычно разбросаны по разным приложениям. Здесь всё в одном боте: написал ему текст, а он предложит сохранить заметку или поставить напоминание.

## Возможности

**Заметки и напоминания**
- `/note`, `/notes`, `/find` (по словам и #тегам), `/edit`, `/del`
- `/remind завтра в 9 …`, повторы («каждый день», «по будням»), кнопки «Готово» и «Отложить»
- `/digest 8:00` — утренняя сводка плана на день
- `/export` — все заметки одним .txt

**Архив чатов** (через Telegram Business)
- Сохраняет сообщения из личных чатов
- Присылает, если собеседник изменил (было → стало) или удалил сообщение, вместе с фото, голосовыми и файлами
- Подключение: [docs/archive.md](docs/archive.md)

**Публичный поиск** (нужна сессия Telethon)
- `/search` по постам открытых каналов, `/sources`, `/channel @имя`
- `/watch`, `/unwatch`, `/watches` — наблюдение за упоминаниями
- Телефоны, история ников и слитые базы не ищутся
- Подробно: [docs/research.md](docs/research.md)

**Интерфейс**
- Мини-приложение в Telegram (`/app`) и веб-версия (`/web`)
- Светлая и тёмная темы, два столбца на широком экране
- Меню команд на русском, баннеры разделов, темы в чате с ботом
- Свой поддомен сайта (`https://bot.imtrtd.space`): вход в браузере, мини-приложение
  и всё управление ботом — имя, описания, команды, кнопка меню и режимы.
  Инструкция — [docs/domain.md](docs/domain.md)

## Быстрый старт

Нужен Python 3.11+ и токен от [@BotFather](https://t.me/BotFather).

```bash
git clone https://github.com/imtrtd/tg-assistant.git
cd tg-assistant
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env   # впишите TELEGRAM_BOT_TOKEN
python -m tg_assistant
```

## Мини-приложение в Telegram

Всё — заметки, напоминания и **архив чатов** с правками и удалениями — открывается
внутри Telegram. Нужен HTTPS: в Docker, если `WEB_APP_URL` пуст, контейнер сам
поднимает бесплатный туннель Cloudflare и ставит кнопку «Открыть». Инструкция —
[docs/mini-app.md](docs/mini-app.md).

Постоянный адрес — поддомен своего сайта. Одна команда на сервере, и по нему же
меняется профиль бота (имя, описания, команды, кнопка, режимы) — @BotFather
после этого нужен только для аватара и имени пользователя:

```bash
sudo bash /opt/tg-assistant/deploy/setup-domain.sh bot.imtrtd.space
```

Пошагово — [docs/domain.md](docs/domain.md).

## Запуск на сервере

Бесплатная постоянно включённая машина под бота и проверку упоминаний —
[docs/oracle.md](docs/oracle.md) (Oracle Cloud Always Free, ВМ AMD). Railway из браузера:
[docs/railway.md](docs/railway.md). Docker и скрипты для любого VPS: [docs/deploy.md](docs/deploy.md).
Два экземпляра (ПК + облако) на общей базе Postgres, чтобы бот работал при выключенном
компьютере: [docs/failover.md](docs/failover.md). Сторож зависаний, healthchecks.io и бэкапы
базы в Telegram: [docs/watchdog.md](docs/watchdog.md). Локально в Docker:

```bash
docker compose up -d --build
```

## Публичный поиск на бесплатной машине

Пошаговый запуск на Oracle Cloud Always Free (ВМ не засыпает, в отличие от Render,
Koyeb и Hugging Face Spaces) — в [docs/oracle.md](docs/oracle.md). Команды поиска —
в [docs/research.md](docs/research.md).

Секреты, которые нужно задать в `.env` на сервере (значения придумываете и храните только вы):

| Переменная | Зачем |
|---|---|
| `TELEGRAM_BOT_TOKEN` (синоним `BOT_TOKEN`) | Токен @BotFather |
| `API_ID`, `API_HASH` | Приложение с https://my.telegram.org |
| `TELEGRAM_SESSION` (синоним `SESSION_STRING`) | Строка сессии Telethon, не файл |
| `ALLOWED_USER_IDS` | Кто может писать боту |
| `DATABASE_URL` | Необязательно. Пусто или SQLite на диске ВМ; для эфемерного диска — `postgresql+asyncpg://…` (например Neon) |

Строку сессии получают локально: `python -m tg_assistant.research.login`.

## Разработка

```bash
ruff format .   # форматирование
ruff check .    # линтер
pytest          # тесты

alembic revision --autogenerate -m "описание"   # новая миграция после изменения моделей
```

Структура:

```
src/tg_assistant/
  __main__.py      # точка входа: миграции + запуск polling
  bot.py           # сборка диспетчера
  branding.py      # меню команд, описание бота, кнопка меню
  botprofile.py    # профиль бота из базы: имя, описания, команды, режимы (сайт)
  texts.py         # тексты ответов
  assets/          # аватар, картинка описания, баннеры, иконки
  config.py        # настройки из окружения / .env
  db/              # модели SQLAlchemy, движок, работа с пользователями
  middlewares/     # доступ по белому списку, сессия БД и текущий пользователь
  reminders/       # разбор времени, планировщик отправки напоминаний
  research/        # публичный поиск: Telethon, разбор запросов, наблюдения
  web/             # веб-интерфейс: сервер aiohttp, JSON API, вход, static/ со страницей
  handlers/        # обработчики команд и ошибок
  migrations/      # миграции Alembic
tests/             # тесты
deploy/            # скрипты для VPS: установка, обновление, резервные копии
docs/deploy.md     # инструкция по запуску на сервере
docs/README.md     # обзор документации: руководство, справочники, инструкции, объяснения
```

## Статус

Проект на начальной стадии разработки.

## Лицензия

MIT
