# Справочник запуска

## Запуск бота

```bash
python -m tg_assistant
```

Применяет миграции базы и начинает polling. При `DATABASE_URL` на Postgres включается выбор лидера: работает только один узел (см. [ПК + облако](failover.md)).

## CLI-модули

| Команда | Зачем |
|---|---|
| `python -m tg_assistant.research.login` | Выдаёт строку сессии Telethon для публичного поиска (телефон, код, 2FA) |
| `python -m tg_assistant.ops healthcheck` | Проверка файла heartbeat (код выхода 0 — всё хорошо; для Docker HEALTHCHECK) |
| `python -m tg_assistant.backup export файл` | Экспорт всей базы в `.json.gz` |
| `python -m tg_assistant.backup restore файл` | Восстановление в пустую базу |
| `python -m tg_assistant.copy_db SRC DST` | Перенос данных из одной базы в другую (SQLite → Postgres) |
| `alembic revision --autogenerate -m "…"` | Новая миграция после изменения моделей |

## Скрипты деплоя (`deploy/`)

| Скрипт | Зачем |
|---|---|
| `deploy/setup-vps.sh` | Установка Docker и клонирование репозитория на сервер |
| `deploy/setup-domain.sh <поддомен>` | Включение домена и HTTPS (Caddy, Let's Encrypt) |
| `deploy/update.sh` | Резервная копия, `git pull`, пересборка, перезапуск |
| `deploy/backup.sh` | Резервная копия базы в `backups/` (последние 14) |
| `deploy/auto-update.sh` | Автообновление сервера раз в 10 минут (таймер `tg-assistant-update`) |
| `deploy/failover/compose.sh` | Два экземпляра на одной базе Postgres (ПК + облако) |

## Docker

```bash
docker compose up -d --build
```

База — том `./data` (без `VOLUME` в образе; Railway требует своего тома). Контейнер работает от uid 1000. Веб-интерфейс доступен только с сервера (`127.0.0.1:8080`); наружу его отдаёт Caddy при профиле `web`.
