#!/usr/bin/env bash
# Обновить бота на VPS до последней версии main: копия базы, код, пересборка, перезапуск.
# Запускается таймером (deploy/auto-update.sh) и вручную: sudo deploy/update.sh
set -euo pipefail
cd "$(dirname "$0")/.."

branch="${AUTO_UPDATE_BRANCH:-main}"
./deploy/backup.sh || echo "Копию базы сделать не удалось (бот не запущен?), продолжаю" >&2

# Сервер мог остаться на другой ветке или в detached HEAD — возвращаемся на main.
current="$(git rev-parse --abbrev-ref HEAD)"
if [ "$current" != "$branch" ]; then
    echo "Ветка $current — переключаюсь на $branch" >&2
    git checkout --quiet "$branch"
fi

if ! git pull --ff-only; then
    # Локальные правки на сервере (обычно случайные) не должны останавливать обновление.
    echo "git pull не прошёл — сохраняю локальные правки в stash и пробую ещё раз" >&2
    git stash push --include-untracked -m "server $(date -u +%FT%T)" || true
    git pull --ff-only
fi

docker compose up -d --build
docker image prune -f >/dev/null
docker compose ps
