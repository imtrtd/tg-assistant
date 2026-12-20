"""Команда /restart — перезапуск бота (только для админов).

Завершает процесс с кодом 0. Railway (или Docker) перезапускает контейнер.
"""

import asyncio
import logging
import os
import signal

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from ..config import Settings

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
