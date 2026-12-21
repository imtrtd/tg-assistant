import asyncio

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from ..config import Settings


async def cmd_restart(
    message: Message,
    settings: Settings,
    shutdown_event: asyncio.Event,
    restart_event: asyncio.Event,
) -> None:
    """Перезапуск бота из лички администратором.

    Процесс завершается сам: супервизор (Docker, Railway, systemd) поднимет его заново.
    """
    if (
        message.chat.type != "private"
        or message.from_user is None
        or message.from_user.id not in settings.admin_ids
    ):
        return

    await message.answer("Перезапускаю бота. Он снова станет доступен через несколько секунд.")
    restart_event.set()
    shutdown_event.set()


def create_router() -> Router:
    router = Router(name="restart")
    router.message.register(cmd_restart, Command("restart"))
    return router
