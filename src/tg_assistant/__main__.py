import asyncio
import contextlib
import logging
import signal

from aiogram import Bot

from .bot import create_dispatcher
from .config import Settings
from .db import create_engine, create_session_factory, run_migrations
from .leader import create_lock_engine, run_with_leadership, uses_leader_election
from .ops import Heartbeat, cancel
from .web import LoginTokens, create_web_app, start_web_server

logger = logging.getLogger(__name__)


async def run(settings: Settings) -> bool:
    engine = create_engine(settings.database_url)
    bot = Bot(token=settings.telegram_bot_token.get_secret_value())
    shutdown = asyncio.Event()
    restart_requested = asyncio.Event()
    dp = create_dispatcher(
        settings,
        create_session_factory(engine),
        shutdown_event=shutdown,
        restart_event=restart_requested,
    )

    async def run_bot(stop: asyncio.Event) -> None:
        polling = asyncio.create_task(
            dp.start_polling(
                bot,
                handle_signals=False,
                close_bot_session=False,
                allowed_updates=[*dp.resolve_used_update_types(), "my_chat_member"],
            )
        )
        stopper = asyncio.create_task(stop.wait())
        await asyncio.wait({polling, stopper}, return_when=asyncio.FIRST_COMPLETED)
        stopper.cancel()
        if not polling.done():
            try:
                await dp.stop_polling()
            except RuntimeError:  # ещё не успел запуститься
                polling.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await polling

    heartbeat = Heartbeat(settings.heartbeat_file)
    heartbeat.beat()
    heartbeat.start_watchdog()
    heartbeat_task = asyncio.create_task(heartbeat.run())

    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        with contextlib.suppress(NotImplementedError):  # Windows
            loop.add_signal_handler(sig, shutdown.set)
    try:
        if uses_leader_election(settings.database_url):
            lock_engine = create_lock_engine(settings.database_url)
            try:
                await run_with_leadership(
                    lock_engine,
                    run_bot,
                    shutdown,
                    name=settings.node_name,
                    priority=settings.node_priority,
                    interval=settings.leader_interval,
                    ttl=settings.leader_interval * 3,
                )
            finally:
                await lock_engine.dispose()
        else:
            await run_bot(shutdown)
    finally:
        await cancel(heartbeat_task)
        await bot.session.close()
        await engine.dispose()
    return restart_requested.is_set()


async def run_web(settings: Settings) -> None:
    """Только веб-интерфейс: слушает PORT и не запускает Telegram-бота.

    Так контейнер публикуется как веб-приложение (Cloud Run): порт открыт сразу,
    даже если TELEGRAM_BOT_TOKEN ещё не задан.
    """
    engine = create_engine(settings.database_url)
    bot = (
        Bot(token=settings.telegram_bot_token.get_secret_value())
        if settings.telegram_bot_token.get_secret_value()
        else None
    )
    app = create_web_app(settings, create_session_factory(engine), LoginTokens(), bot)
    runner = await start_web_server(app, settings.web_host, settings.web_port)
    heartbeat = Heartbeat(settings.heartbeat_file)
    heartbeat.beat()
    heartbeat.start_watchdog()
    heartbeat_task = asyncio.create_task(heartbeat.run())
    shutdown = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        with contextlib.suppress(NotImplementedError):  # Windows
            loop.add_signal_handler(sig, shutdown.set)
    try:
        await shutdown.wait()
    finally:
        await cancel(heartbeat_task)
        await runner.cleanup()
        if bot is not None:
            await bot.session.close()
        await engine.dispose()


def main() -> None:
    settings = Settings()
    logging.basicConfig(
        level=settings.log_level.upper(),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    if settings.web_only_mode:
        if not settings.telegram_bot_token.get_secret_value():
            logger.warning("TELEGRAM_BOT_TOKEN is empty: login via Telegram is unavailable")
        run_migrations(settings.database_url)
        asyncio.run(run_web(settings))
        return
    if not settings.allowed_user_ids and not settings.open_access:
        logger.warning("ALLOWED_USER_IDS is empty: the bot will deny access to everyone")
    if settings.access_requests and not settings.approver_ids:
        logger.warning("ACCESS_REQUESTS is on but ALLOWED_USER_IDS and ADMIN_IDS are empty")
    run_migrations(settings.database_url)
    while asyncio.run(run(settings)):
        logger.info("Restart requested from Telegram; restarting bot")


if __name__ == "__main__":
    main()
