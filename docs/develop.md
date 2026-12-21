# Инструкция для разработчиков

## Среда разработки

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

Перед коммитом (и в CI):

```bash
ruff format .      # форматирование
ruff check .       # линтер (E, F, I, UP, B, ASYNC)
pytest             # тесты
```

CI дополнительно проверяет сборку Docker-образа, применение миграций внутри образа, наличие `cloudflared` в образе, синтаксис скриптов `deploy/` и сборку обоих профилей `docker-compose` для failover.

## База и миграции

По умолчанию SQLite в `data/bot.db`. После изменения моделей в `src/tg_assistant/db/models.py`:

```bash
alembic revision --autogenerate -m "описание"
```

Миграция применяется автоматически при запуске бота. Тесты идут на SQLite и на Postgres (сервис в CI).

## Добавить команду

1. Создайте модуль `src/tg_assistant/handlers/<имя>.py` с функцией `create_router()` (не роутер на уровне модуля).
2. Подключите роутер в `handlers/__init__.py:build_router`.
3. Добавьте команду в `COMMAND_SPECS` в `texts.py` (подпись хендлера: `message, command, session, user, settings` — `session` и `user` кладёт `DbMiddleware`).
4. Команда только в личке — добавьте имя в `PRIVATE_ONLY` (`texts.py`).

Тесты — в `tests/` (`conftest.py`), запуск `pytest`. Новая функциональность без тестов не считается готовой.

## Секреты

Никогда не коммитьте `.env` и токены. Значения храните только в `.env` на сервере или в секретах хостинга (GitHub Actions Secrets для деплоя). В чат и в git секреты не попадают.

## Релиз

Ветка `main` — после зелёного CI мержить squash-коммитом без ожидания ревью. Railway и сервер Oracle обновляются автоматически (сервер — таймером раз в 10 минут; вручную — `deploy/update.sh` или кнопка «Deploy» в GitHub Actions с телефона).
