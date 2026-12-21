# Справочник веб-API

Веб-интерфейс работает в том же процессе, что и бот (сервер aiohttp на `WEB_HOST:WEB_PORT`), страница в `src/tg_assistant/web/static/` без сборки.

## Вход и авторизация

Два способа:

1. **Мини-приложение Telegram** — подписанная строка `initData` в заголовке `Authorization: tma <initData>` (жива 24 часа).
2. **Обычный браузер** — кнопка «Войти через Telegram» (Telegram Login Widget на постоянном домене) или одноразовая ссылка из команды `/web`. Оба обмениваются на подписанную cookie `tga_session` (30 дней).

Запрос с другого сайта (Origin) для небезопасных методов отклоняется (403). Ответ об ошибке — JSON `{"error": "…"}` с кодом 400/401/403/404. На все ответы установлены заголовки безопасности (CSP, `X-Content-Type-Options`, `Referrer-Policy`, `Cache-Control: no-store` для API).

## Точки входа

### Вход

| Метод | Путь | Тело | Ответ |
|---|---|---|---|
| `POST` | `/api/login` | `{"token": "…"}` | `{id, first_name, timezone, local_time, digest_time, is_admin}` + cookie сессии |
| `POST` | `/api/logout` | — | `{ok: true}` + удаление cookie |
| `GET` | `/api/login-options` | — | `{bot_username: "…"}`; без `TELEGRAM_BOT_TOKEN` ещё и `error` |
| `GET` | `/api/me` | — | то же, что `/api/login` |

### Пользовательские настройки

| Метод | Путь | Тело | Ответ |
|---|---|---|---|
| `PUT` | `/api/settings` | `{"timezone": "Europe/Moscow", "digest_time": "08:00"}` | текущие настройки пользователя |
| | | `digest_time: null` — выключить сводку | |

### Заметки

| Метод | Путь | Тело | Ответ |
|---|---|---|---|
| `GET` | `/api/notes?q=&offset=` | — | `{items[{id, text, created_at, updated_at}], total}` |
| `POST` | `/api/notes` | `{"text": "…"}` (до 4000 знаков) | заметка, код 201 |
| `PUT` | `/api/notes/{id}` | `{"text": "…"}` | обновлённая заметка |
| `DELETE` | `/api/notes/{id}` | — | `{ok: true}` |

Поиск по `q` — по словам и тегам, до 50 результатов; без `q` — страница по 20.

### Напоминания

| Метод | Путь | Тело | Ответ |
|---|---|---|---|
| `GET` | `/api/reminders` | — | `{items[{id, text, remind_at, when, repeat}]}` |
| `POST` | `/api/reminders` | `{"text": "завтра в 9 …"}` | напоминание, код 201; 400, если время не разобрано |
| `DELETE` | `/api/reminders/{id}` | — | `{ok: true}` |

### Профиль бота (только администратор, `ADMIN_IDS`)

| Метод | Путь | Тело | Ответ |
|---|---|---|---|
| `GET` | `/api/admin/bot` | — | имя, описания, команды, режимы, `web_app_url`, `bot_username` |
| `PUT` | `/api/admin/bot` | поля формы профиля | сохранено и применено через Bot API; поле `errors` — что Telegram не принял |

### Архив чатов (Telegram Business)

| Метод | Путь | Ответ |
|---|---|---|
| `GET` | `/api/archive` | `{connected, chats, messages, edited, deleted, notify_edits, notify_deletes}` |
| `PUT` | `/api/archive/settings` | `{"notify_edits": bool, "notify_deletes": bool}` → обзор |
| `GET` | `/api/archive/chats` | `{items[{chat_id, title, messages, deleted, last_at}]}` |
| `GET` | `/api/archive/chats/{chat_id}?before=` | `{title, items[{…, edits[{text, replaced_at}]}], has_more}` |
| `GET` | `/api/archive/deleted` | `{items[{…}]}` — последние удалённые |
| `GET` | `/api/archive/messages/{id}/media` | картинка (`image/jpeg`) или стикер (`image/webp`), до 10 МБ |
| `POST` | `/api/archive/messages/{id}/send` | `{ok: true}` — прислать сообщение владельцу в личку |

Все выборки архива — только по владельцу текущей сессии. Медиа хранится как `file_id` Telegram: фото и статичные стикеры показываются на странице, остальное (голосовые, видео, файлы) кнопкой «Прислать в Telegram».

## Пример запроса

```bash
curl -X POST https://bot.imtrtd.space/api/notes \
  -H "Authorization: tma <initData>" \
  -H "Content-Type: application/json" \
  -d '{"text": "Купить хлеб"}'
```
