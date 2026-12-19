import logging

from tg_assistant.logs import CONFLICT_HINT, ConflictHint, ephemeral_database_warning, setup_logging

RAILWAY = {"RAILWAY_ENVIRONMENT_ID": "env"}


def test_no_warning_outside_railway():
    assert ephemeral_database_warning("sqlite+aiosqlite:////app/data/bot.db", {}) is None


def test_warns_on_railway_without_volume():
    warning = ephemeral_database_warning("sqlite+aiosqlite:////app/data/bot.db", RAILWAY)
    assert warning and "/app/data/bot.db" in warning


def test_no_warning_with_volume():
    env = {**RAILWAY, "RAILWAY_VOLUME_MOUNT_PATH": "/app/data"}
    assert ephemeral_database_warning("sqlite+aiosqlite:////app/data/bot.db", env) is None


def test_warns_when_volume_elsewhere():
    env = {**RAILWAY, "RAILWAY_VOLUME_MOUNT_PATH": "/app/data2"}
    assert ephemeral_database_warning("sqlite+aiosqlite:////app/data/bot.db", env)


def test_no_warning_for_postgres():
    url = "postgresql+asyncpg://u:p@db/bot"
    assert ephemeral_database_warning(url, RAILWAY) is None


def test_conflict_hint_once(caplog):
    hint = ConflictHint()
    record = logging.LogRecord(
        "aiogram.dispatcher",
        logging.ERROR,
        "",
        0,
        "Failed to fetch updates - TelegramConflictError: Conflict",
        None,
        None,
    )
    with caplog.at_level(logging.WARNING, logger="tg_assistant"):
        assert hint.filter(record)
        assert hint.filter(record)
    assert [r.getMessage() for r in caplog.records].count(CONFLICT_HINT) == 1


def test_info_goes_to_stdout(capsys):
    setup_logging("info")
    logging.getLogger("tg_assistant.test").info("hello")
    logging.getLogger("tg_assistant.test").warning("careful")
    out, err = capsys.readouterr()
    assert "hello" in out and "hello" not in err
    assert "careful" in err and "careful" not in out
