import logging
from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, Update
from aiogram.types import User as TgUser

from ..texts import ACCESS_ALERT, access_denied
from .business import is_business_chat_update

logger = logging.getLogger(__name__)


class AccessMiddleware(BaseMiddleware):
    """Пропускает только апдейты от пользователей из белого списка."""

    def __init__(
        self,
        has_access: Callable[[int | None], bool],
        on_stranger: Callable[[Update, TgUser, dict[str, Any]], Awaitable[bool]] | None = None,
    ) -> None:
        self.has_access = has_access
        # Принимает заявку от чужого; True — ответ уже отправлен, отказ не нужен.
        self.on_stranger = on_stranger

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        if is_business_chat_update(event):
            # Доступ проверяет обработчик по владельцу подключения. Отвечать здесь нельзя:
            # ответ ушёл бы собеседнику от имени владельца.
            return await handler(event, data)

        user: TgUser | None = data.get("event_from_user")
        if user is not None and self.has_access(user.id):
            return await handler(event, data)

        bot = data.get("bot")
        if user is not None and bot is not None and user.id == bot.id:
            # Собственные служебные сообщения бота (например, «тема создана» в личке
            # с включёнными темами). Это не чужой пользователь: молча пропускаем,
            # без предупреждения в логе и без ответа «нет доступа».
            return None

        if user is not None and isinstance(event, Update) and self.on_stranger is not None:
            if await self.on_stranger(event, user, data):
                return None

        if user is not None:
            logger.warning("Access denied for user %s (@%s)", user.id, user.username)
        if isinstance(event, Update):
            if event.message is not None:
                user_id = user.id if user else "?"
                await event.message.answer(access_denied(user_id), parse_mode="HTML")
            elif event.callback_query is not None:
                await event.callback_query.answer(ACCESS_ALERT, show_alert=True)
        return None
