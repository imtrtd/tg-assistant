# Мини-приложение внутри Telegram

Заметки, напоминания и архив чатов открываются прямо в Telegram — кнопкой **«Открыть»**
слева от поля ввода, командой `/app` или кнопкой **«🗄 Открыть переписку»** под
уведомлением об изменённом или удалённом сообщении.

Telegram открывает мини-приложения только по **HTTPS**. Есть два способа его получить.

## Способ 1. Без домена — бесплатный туннель Cloudflare

Подходит, чтобы запустить всё у себя на компьютере или на VPS без домена. Аккаунт
Cloudflare не нужен. Адрес выдаётся случайный (`https://….trycloudflare.com`) и меняется
при перезапуске туннеля — бот сам узнаёт новый адрес и обновляет кнопку в Telegram.

### Через Docker

Ничего включать не нужно. `WEB_APP_URL` оставьте пустым и `WEB_TUNNEL` — `auto`
(так и есть по умолчанию). Образ уже содержит `cloudflared`: при старте контейнер
сам открывает туннель на свой порт и ставит кнопку «Открыть».

```bash
docker compose up -d --build
docker compose logs bot | grep "Mini App"   # Mini App is available at https://….trycloudflare.com
```

Отдельный контейнер `cloudflared` нужен, только если свой процесс запускать не хотите:
`WEB_TUNNEL=off`, `COMPOSE_PROFILES=tunnel` и
`WEB_TUNNEL_METRICS_URL=http://cloudflared:2000`.

### Без Docker (Windows, macOS, Linux)

1. Скачайте `cloudflared`: https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/
   и положите его в `PATH`.
2. В `.env`: `WEB_APP_URL=` (пусто) и `WEB_TUNNEL=on`.
3. Запустите бота: `python -m tg_assistant`. Он сам запустит `cloudflared`. В логе появится
   `Mini App is available at https://….trycloudflare.com`.

Если туннель уже запущен вручную (`cloudflared tunnel --url http://localhost:8080 --metrics localhost:2000`),
укажите только `WEB_TUNNEL_METRICS_URL=http://localhost:2000` — второй процесс бот не поднимет.

Cloudflare называет такие туннели тестовыми: без гарантий доступности. Для постоянной
работы лучше способ 2.

## Способ 2. Свой домен (поддомен сайта)

Постоянный адрес поднимает Caddy на самом сервере: поддомен сайта, HTTPS и
сертификат Let's Encrypt — [domain.md](domain.md). Одна команда на сервере:

```bash
sudo bash /opt/tg-assistant/deploy/setup-domain.sh bot.imtrtd.space
```

С этим адресом бот ставит себе кнопку «Открыть», команды, описания и режимы сам,
а профиль бота меняется на сайте — @BotFather после этого не нужен (кроме аватара
и имени пользователя, см. [domain.md](domain.md)).

Без своего сервера постоянный адрес даёт Railway — см. [railway.md](railway.md).

### Свой домен, например `bot.imtrtd.space`

Во всех вариантах задайте `WEB_APP_URL=https://bot.imtrtd.space`: явный адрес важнее
домена Railway и туннеля. Затем в @BotFather выполните `/setdomain` с `bot.imtrtd.space`.

| Вариант | Где работает бот | DNS-запись у регистратора |
|---|---|---|
| Railway | Railway | Settings → Networking → **Custom Domain** → `bot.imtrtd.space`; создайте `CNAME bot` на значение, которое покажет Railway |
| VPS и Caddy | свой сервер | `A bot` на IP сервера, `WEB_DOMAIN=bot.imtrtd.space`, `COMPOSE_PROFILES=web` ([deploy.md](deploy.md)) |
| Постоянный туннель Cloudflare | любая машина, в том числе домашняя | домен в Cloudflare; Zero Trust → Tunnels → Public hostname `bot.imtrtd.space` → `http://bot:8080`; запуск `cloudflared tunnel run --token <токен>` рядом с ботом |

Для туннеля Cloudflare отключите встроенный быстрый туннель: `WEB_TUNNEL=off`.
Сертификат выдаётся автоматически во всех трёх вариантах. Адрес пишите латиницей:
в «space» буква `c` должна быть английской.

### Вход в браузере по постоянному адресу

Без @BotFather вход работает двумя способами: одноразовая ссылка из `/web` и
мини-приложение внутри Telegram. Оба обменивают вход на cookie, и браузер помнит
вас 30 дней.

Кнопка «Войти через Telegram» (Telegram Login Widget) — необязательная: ей нужен
домен, указанный в @BotFather через `/setdomain`, см. [domain.md](domain.md).

Если у бота включён режим тем, в чате с ним есть тема **📱 Приложение** с закреплённой
кнопкой — она тоже открывает мини-приложение ([topics.md](topics.md)).

## Что внутри

- **Заметки** и **напоминания** — список, поиск, создание, правка, удаление.
- **Архив** (если подключён Telegram Business, см. [archive.md](archive.md)):
  - состояние подключения, счётчики и переключатели уведомлений;
  - список чатов с поиском; внутри — переписка «пузырями», как в Telegram: изменённые
    сообщения с прежними версиями, удалённые подсвечены красным; фильтр «изменённые /
    удалённые»; подгрузка более ранних сообщений;
  - фото и статичные стикеры видны прямо в переписке, остальное (голосовые, видео, файлы)
    кнопка **«Прислать в Telegram»** отправит вам в чат с ботом;
  - вкладка «Удалённые» — всё, что стёрли собеседники, с переходом к месту в переписке.
- **Настройки** (шестерёнка) — часовой пояс и утренняя сводка.

Кнопка «Назад» Telegram возвращает из переписки к списку чатов.

## Прямые ссылки

- `https://t.me/<имя_бота>?startapp=archive` — открыть сразу архив;
  `…?startapp=archive_123456` — переписку с пользователем 123456.
  Ссылка с `startapp` работает, если в @BotFather у бота настроено основное
  мини-приложение: **Bot Settings → Configure Mini App → Main App** (укажите тот же адрес).
  С туннелем адрес меняется — для постоянной ссылки нужен свой домен.
- Аналогично `startapp=notes` и `startapp=reminders`.
