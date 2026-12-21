#!/usr/bin/env bash
# Поддомен своего сайта под бота: HTTPS, мини-приложение в Telegram и вход в браузере.
# Запуск от root на сервере, после deploy/setup-vps.sh:
#   sudo bash /opt/tg-assistant/deploy/setup-domain.sh bot.imtrtd.space
# Скрипт можно запускать повторно: он обновит адрес в .env и перезапустит бота с Caddy.
# Менять настройки бота в @BotFather после этого не нужно, см. docs/domain.md.
set -euo pipefail

DOMAIN="${1:-${WEB_DOMAIN:-}}"
APP_DIR="${APP_DIR:-/opt/tg-assistant}"
# Сколько ждать сертификат Let's Encrypt: первый выпуск занимает до минуты.
WAIT_SECONDS="${WAIT_SECONDS:-120}"

if [ "$(id -u)" -ne 0 ]; then
    echo "Запустите скрипт от root: sudo bash $0 bot.imtrtd.space" >&2
    exit 1
fi
if [ -z "$DOMAIN" ]; then
    echo "Укажите поддомен: sudo bash $0 bot.imtrtd.space" >&2
    exit 1
fi

# Принимаем и https://bot.imtrtd.space, и bot.imtrtd.space/.
DOMAIN="${DOMAIN#*://}"
DOMAIN="${DOMAIN%%/*}"
DOMAIN="$(printf '%s' "$DOMAIN" | tr '[:upper:]' '[:lower:]')"
if ! printf '%s' "$DOMAIN" | grep -Eq \
    '^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+$'; then
    echo "«$DOMAIN» не похоже на домен. Пример: bot.imtrtd.space" >&2
    exit 1
fi

cd "$APP_DIR"
if [ ! -f .env ]; then
    echo "Нет $APP_DIR/.env — сначала запустите deploy/setup-vps.sh" >&2
    exit 1
fi

# Значение ключа заменяется целиком, новый ключ дописывается в конец.
set_env() {
    local key="$1" value="$2"
    if grep -qE "^${key}=" .env; then
        awk -v k="$key" -v v="$value" '
            BEGIN { FS = "=" }
            $1 == k { print k "=" v; next }
            { print }
        ' .env > .env.new
        mv .env.new .env
    else
        printf '%s=%s\n' "$key" "$value" >> .env
    fi
    chmod 600 .env
}

# COMPOSE_PROFILES — список через запятую: добавляем свой, чужой убираем.
set_profile() {
    local action="$1" profile="$2" current rest
    current="$(grep -E '^COMPOSE_PROFILES=' .env | tail -n 1 | cut -d= -f2- || true)"
    rest=""
    local item
    for item in ${current//,/ }; do
        [ "$item" = "$profile" ] && continue
        rest="${rest:+${rest},}${item}"
    done
    if [ "$action" = "add" ]; then
        rest="${rest:+${rest},}${profile}"
    fi
    set_env COMPOSE_PROFILES "$rest"
}

echo "==> Домен $DOMAIN"
set_env WEB_APP_URL "https://$DOMAIN"
set_env WEB_DOMAIN "$DOMAIN"
# Свой HTTPS есть — бесплатный туннель Cloudflare больше не нужен.
set_env WEB_TUNNEL off
set_profile remove tunnel
set_profile add web

echo "==> Порты 80 и 443"
if command -v ufw >/dev/null 2>&1 && ufw status | grep -q 'Status: active'; then
    ufw allow 80/tcp
    ufw allow 443/tcp
fi

echo "==> Пересборка и перезапуск: бот и Caddy"
docker compose up -d --build

echo "==> Ждём сертификат для $DOMAIN (до ${WAIT_SECONDS} с)"
deadline=$((SECONDS + WAIT_SECONDS))
while [ "$SECONDS" -lt "$deadline" ]; do
    if curl -fsS -o /dev/null --max-time 5 "https://$DOMAIN/" 2>/dev/null; then
        cat <<MSG
Готово: https://$DOMAIN отвечает по HTTPS.

Дальше ничего настраивать не нужно: бот сам ставит себе кнопку «Открыть»,
команды, описания и режимы. Профиль бота меняется на самом сайте (шестерёнка →
«Бот в Telegram»).
MSG
        exit 0
    fi
    sleep 5
done

cat <<MSG
HTTPS пока не отвечает. Проверьте по порядку:

  1. A-запись $DOMAIN → IP этого сервера. В Cloudflare — «DNS only» (серый),
     иначе проверка Let's Encrypt может не пройти.
  2. Порты 80 и 443 открыты в Security List (или NSG) облака: Oracle Console →
     Networking → VCN → Security Lists → Default.
  3. Журнал Caddy: docker compose logs --tail=50 caddy

Когда https://$DOMAIN/ ответит, перезапускать ничего не нужно: бот увидит адрес
при следующей проверке туннеля и обновит кнопку сам.
MSG
exit 1
