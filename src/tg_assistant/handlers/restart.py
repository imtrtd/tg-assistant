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
    if (
        message.chat.type != "private"
        or message.from_user is None
        or message.from_user.id not in settings.admin_ids
    ):
        return

    await message.answer("Перезапускаю бота. Он снова станет доступен через несколько секунд.")
    restart_event.set()
    shutdown_event.set()
logger = logging.getLogger(__name__)


async def cmd_restart(message: Message, settings: Settings) -> None:
    user_id = message.from_user.id if message.from_user else None
    if user_id not in settings.admin_ids:
        await message.answer("Команда доступна только администратору.")
        return

    await message.answer("Перезапускаю бота…")
    logger.info("Admin %s requested restart", user_id)

    # Даём сообщению уйти, затем завершаем процесс.
    await asyncio.sleep(0.8)
    os.kill(os.getpid(), signal.SIGTERM)


def create_router() -> Router:
    router = Router(name="restart")
    router.message.register(cmd_restart, Command("restart"))
    return router
