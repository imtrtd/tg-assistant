from datetime import UTC, datetime

import pytest
from aiogram.types import Chat, Message
from aiogram.types import User as TgUser
from sqlalchemy import select

from tg_assistant.config import Settings
from tg_assistant.db import GroupMember, GroupMessage
from tg_assistant.group_moderation import handle_group_message


@pytest.mark.asyncio
async def test_group_message_is_archived_and_link_is_moderated(session, bot):
    settings = Settings(
        _env_file=None,
        telegram_bot_token="42:TEST",
        allowed_user_ids=frozenset({100}),
    )
    sender = TgUser(id=200, is_bot=False, first_name="Пётр")
    message = Message(
        message_id=15,
        date=datetime.now(UTC),
        chat=Chat(id=-1001234567890, type="supergroup", title="Команда"),
        from_user=sender,
        text="https://spam.example",
    )

    await handle_group_message(bot, session, settings, message)

    saved = await session.scalar(select(GroupMessage).where(GroupMessage.message_id == 15))
    member = await session.get(GroupMember, (-1001234567890, sender.id))
    assert saved is not None and saved.deleted is True
    assert member is not None and member.warning_count == 1
    assert any(
        call.args[0].__class__.__name__ == "DeleteMessage"
        for call in bot.calls.await_args_list
    )
