from datetime import datetime

from aiogram.methods import SendPhoto
from aiogram.types import Chat, Message, Update
from aiogram.types import User as TgUser

from tg_assistant.db import GroupMessage, User

from .conftest import ALLOWED_ID, sent_methods, sent_texts, update_from


async def test_start_from_allowed_user_registers_and_greets(bot, dp, session_factory):
    await dp.feed_update(bot, update_from(ALLOWED_ID, "/start"))

    assert "Привет, Аня" in sent_methods(bot, SendPhoto)[0].caption
    async with session_factory() as session:
        assert await session.get(User, ALLOWED_ID) is not None


async def test_stranger_is_denied_and_not_registered(bot, dp, session_factory):
    await dp.feed_update(bot, update_from(7, "/start"))

    assert "Доступ к боту закрыт" in sent_texts(bot)[0]
    async with session_factory() as session:
        assert await session.get(User, 7) is None


async def test_group_updates_are_captured_before_personal_allowlist(bot, dp, session_factory):
    sender = TgUser(id=7, is_bot=False, first_name="Гость")
    message = Message(
        message_id=12,
        date=datetime.now(),
        chat=Chat(id=-1001234567890, type="supergroup", title="Группа"),
        from_user=sender,
        text="Сообщение в группе",
    )
    await dp.feed_update(bot, Update(update_id=2, message=message))

    assert not any("Доступ к боту закрыт" in text for text in sent_texts(bot))
    async with session_factory() as session:
        saved = await session.get(GroupMessage, 1)
        assert saved is not None and saved.text == "Сообщение в группе"


async def test_allowed_group_commands_reach_assistant_handlers(bot, dp):
    sender = TgUser(id=ALLOWED_ID, is_bot=False, first_name="Аня")
    message = Message(
        message_id=13,
        date=datetime.now(),
        chat=Chat(id=-1001234567890, type="supergroup", title="Группа"),
        from_user=sender,
        text="/help",
    )
    await dp.feed_update(bot, Update(update_id=3, message=message))

    assert sent_methods(bot, SendPhoto)


async def test_handler_error_reported_to_user(bot, dp, monkeypatch):
    from tg_assistant.handlers import common

    monkeypatch.setattr(common, "HELP_TEXT", None)  # /help падает внутри хендлера
    await dp.feed_update(bot, update_from(ALLOWED_ID, "/help"))

    assert sent_texts(bot) == ["Что-то пошло не так. Попробуйте ещё раз чуть позже."]


async def test_startup_starts_and_shutdown_stops_scheduler(bot, dp):
    data = {"dispatcher": dp, "bots": [bot], **dp.workflow_data}

    await dp.emit_startup(bot=bot, **data)
    task = dp.workflow_data["scheduler_task"]
    assert not task.done()

    await dp.emit_shutdown(bot=bot, **data)
    assert task.cancelled()
    assert "scheduler_task" not in dp.workflow_data
