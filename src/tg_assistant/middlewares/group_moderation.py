from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, Update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from ..config import Settings
from ..group_moderation import handle_bot_membership, handle_group_message, handle_verification
from ..texts import GROUP_COMMANDS

GROUP_COMMAND_NAMES = frozenset(command.command for command in GROUP_COMMANDS)


class GroupModerationMiddleware(BaseMiddleware):
    """Consume group updates before the personal-assistant access whitelist."""

    def __init__(
        self,
        settings: Settings,
        session_factory: async_sessionmaker[AsyncSession],
    ) -> None:
        self.settings = settings
        self.session_factory = session_factory

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        if not isinstance(event, Update):
            return await handler(event, data)
        bot = data.get("bot")
        if bot is None:
            return await handler(event, data)

        message = event.message
        if message is not None and message.chat.type in {"group", "supergroup"}:
            async with self.session_factory() as session:
                await handle_group_message(bot, session, self.settings, message)
            sender = message.from_user
            text = message.text or ""
            command = ""
            if text.startswith("/"):
                command = text.split(maxsplit=1)[0][1:].split("@", 1)[0].lower()
            if (
                sender is not None
                and self.settings.has_access(sender.id)
                and command in GROUP_COMMAND_NAMES
            ):
                return await handler(event, data)
            return None

        callback = event.callback_query
        callback_message = callback.message if callback else None
        if (
            callback is not None
            and callback_message is not None
            and callback_message.chat.type in {"group", "supergroup"}
            and str(callback.data or "").startswith("gverify:")
        ):
            async with self.session_factory() as session:
                await handle_verification(bot, session, callback, self.settings)
            return None

        membership = event.my_chat_member
        if membership is not None and membership.chat.type in {"group", "supergroup"}:
            async with self.session_factory() as session:
                await handle_bot_membership(bot, session, event, self.settings)
            return None
        return await handler(event, data)
