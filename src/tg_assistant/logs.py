"""Настройка логов и подсказки о типичных ошибках запуска."""

import logging
import os
import sys
from collections.abc import Mapping

from sqlalchemy.engine import make_url

logger = logging.getLogger("tg_assistant")

LOG_FORMAT = "%(asctime)s %(levelname)s %(name)s: %(message)s"

CONFLICT_HINT = (
    "Another copy of this bot is polling Telegram with the same TELEGRAM_BOT_TOKEN "
    "(PC, Oracle, Render or Railway). Telegram gives updates to only one of them, so "
    "messages are split between copies. Stop the other copies, or point all of them "
    "at one Postgres DATABASE_URL so only the leader runs (docs/failover.md)."
)


class ConflictHint(logging.Filter):
    """Один раз объясняет TelegramConflictError: aiogram повторяет её без пояснений."""

    def __init__(self) -> None:
        super().__init__()
        self.shown = False

    def filter(self, record: logging.LogRecord) -> bool:
        if not self.shown and "TelegramConflictError" in record.getMessage():
            self.shown = True
            logger.warning(CONFLICT_HINT)
        return True


def setup_logging(level: str) -> None:
    # Railway и Docker помечают всё из stderr как ошибки: обычные логи пишем в stdout,
    # предупреждения и ошибки — в stderr.
    formatter = logging.Formatter(LOG_FORMAT)
    out = logging.StreamHandler(sys.stdout)
    out.setFormatter(formatter)
    out.addFilter(lambda record: record.levelno < logging.WARNING)
    err = logging.StreamHandler(sys.stderr)
    err.setFormatter(formatter)
    err.setLevel(logging.WARNING)
    logging.basicConfig(level=level.upper(), handlers=[out, err], force=True)
    logging.getLogger("aiogram.dispatcher").addFilter(ConflictHint())


def ephemeral_database_warning(
    database_url: str, env: Mapping[str, str] = os.environ
) -> str | None:
    """Предупреждение, если на Railway база SQLite лежит не на томе и пропадёт при деплое."""
    if "RAILWAY_ENVIRONMENT_ID" not in env:
        return None
    url = make_url(database_url)
    if url.get_backend_name() != "sqlite":
        return None
    mount = env.get("RAILWAY_VOLUME_MOUNT_PATH")
    path = os.path.abspath(url.database or "")
    if mount and (path + os.sep).startswith(os.path.abspath(mount) + os.sep):
        return None
    return (
        f"SQLite database {path} is not on a Railway volume: notes, reminders and the "
        "archive are lost on every deploy. Add a volume mounted at /app/data and set "
        "RAILWAY_RUN_UID=0 (docs/railway.md)."
    )
