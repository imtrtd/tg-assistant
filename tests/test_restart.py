import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from tg_assistant.handlers.restart import cmd_restart


async def test_admin_can_request_restart_after_confirmation():
    message = SimpleNamespace(
        chat=SimpleNamespace(type="private"),
        from_user=SimpleNamespace(id=42),
        answer=AsyncMock(),
    )
    settings = SimpleNamespace(admin_ids=frozenset({42}))
    shutdown_event = asyncio.Event()
    restart_event = asyncio.Event()

    await cmd_restart(message, settings, shutdown_event, restart_event)

    message.answer.assert_awaited_once()
    assert shutdown_event.is_set()
    assert restart_event.is_set()


@pytest.mark.parametrize(
    ("chat_type", "user_id"),
    [("private", 7), ("group", 42)],
)
async def test_non_admin_or_group_cannot_request_restart(chat_type, user_id):
    message = SimpleNamespace(
        chat=SimpleNamespace(type=chat_type),
        from_user=SimpleNamespace(id=user_id),
        answer=AsyncMock(),
    )
    settings = SimpleNamespace(admin_ids=frozenset({42}))
    shutdown_event = asyncio.Event()
    restart_event = asyncio.Event()

    await cmd_restart(message, settings, shutdown_event, restart_event)

    message.answer.assert_not_awaited()
    assert not shutdown_event.is_set()
    assert not restart_event.is_set()
