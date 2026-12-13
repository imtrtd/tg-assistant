from unittest.mock import AsyncMock, MagicMock

from aiogram.types import Update

from tg_assistant.middlewares import AccessMiddleware


def tg_user(user_id):
    user = MagicMock()
    user.id = user_id
    return user


async def test_allowed_user_passes():
    handler = AsyncMock(return_value="ok")
    middleware = AccessMiddleware({42}.__contains__)

    result = await middleware(handler, MagicMock(), {"event_from_user": tg_user(42)})

    assert result == "ok"
    handler.assert_awaited_once()


async def test_denied_user_gets_own_id_and_handler_skipped():
    handler = AsyncMock()
    update = MagicMock()
    update.__class__ = Update
    update.callback_query = None
    update.business_message = update.edited_business_message = None
    update.deleted_business_messages = None
    update.message.answer = AsyncMock()
    middleware = AccessMiddleware({42}.__contains__)

    await middleware(handler, update, {"event_from_user": tg_user(7)})

    handler.assert_not_awaited()
    assert "7" in update.message.answer.await_args.args[0]


async def test_update_without_user_is_dropped():
    handler = AsyncMock()

    await AccessMiddleware({42}.__contains__)(handler, MagicMock(), {})

    handler.assert_not_awaited()


async def test_business_message_from_stranger_passes_without_reply():
    """Собеседник владельца — не пользователь бота: ни отказа, ни ответа ему."""
    handler = AsyncMock(return_value="ok")
    update = MagicMock()
    update.__class__ = Update
    update.message = None
    update.message_answer = AsyncMock()
    update.business_message = MagicMock()
    update.edited_business_message = update.deleted_business_messages = None

    result = await AccessMiddleware({42}.__contains__)(
        handler, update, {"event_from_user": tg_user(7)}
    )

    assert result == "ok"
    handler.assert_awaited_once()


async def test_own_bot_updates_are_ignored_silently():
    """Служебные сообщения самого бота (например, «тема создана») — без отказа и ответа."""
    handler = AsyncMock()
    update = MagicMock()
    update.__class__ = Update
    update.business_message = update.edited_business_message = None
    update.deleted_business_messages = None
    update.message.answer = AsyncMock()
    bot = MagicMock()
    bot.id = 999

    result = await AccessMiddleware({42}.__contains__)(
        handler, update, {"event_from_user": tg_user(999), "bot": bot}
    )

    assert result is None
    handler.assert_not_awaited()
    update.message.answer.assert_not_awaited()


async def test_stranger_hook_handles_update_without_denial():
    handler = AsyncMock()
    update = MagicMock()
    update.__class__ = Update
    update.business_message = update.edited_business_message = None
    update.deleted_business_messages = None
    update.message.answer = AsyncMock()
    hook = AsyncMock(return_value=True)

    await AccessMiddleware({42}.__contains__, hook)(
        handler, update, {"event_from_user": tg_user(7)}
    )

    hook.assert_awaited_once()
    handler.assert_not_awaited()
    update.message.answer.assert_not_awaited()
