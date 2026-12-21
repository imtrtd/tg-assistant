import json
from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock

import pytest
from aiohttp.test_utils import TestClient, TestServer

from tg_assistant.config import Settings
from tg_assistant.db import GroupMember, GroupMessage, ModeratedChat
from tg_assistant.web import LoginTokens, create_web_app

from .test_web import ANYA, BORIS, STRANGER, TOKEN, tma

CHAT_ID = -1001234567890
NOW = datetime(2027, 1, 8, 12, 0, tzinfo=UTC)


@pytest.fixture
def moderation_settings(monkeypatch):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", TOKEN)
    monkeypatch.setenv("ALLOWED_USER_IDS", f"{ANYA},{BORIS}")
    monkeypatch.setenv("MODERATOR_USER_IDS", str(ANYA))
    monkeypatch.setenv("WEB_APP_URL", "https://bot.example.com")
    return Settings(_env_file=None)


@pytest.fixture
async def moderation_data(session_factory):
    async with session_factory() as session:
        session.add(
            ModeratedChat(
                chat_id=CHAT_ID,
                title="Команда",
                bot_status="administrator",
                settings="{}",
                created_at=NOW,
                last_update_at=NOW,
            )
        )
        # Postgres проверяет внешний ключ сразу: сначала группа, потом её сообщения.
        await session.flush()
        session.add_all(
            [
                GroupMessage(
                    chat_id=CHAT_ID,
                    message_id=42,
                    user_id=BORIS,
                    username="boris",
                    first_name="Борис",
                    text="Тестовое сообщение",
                    media_type=None,
                    created_at=NOW,
                    deleted=False,
                ),
                GroupMember(
                    chat_id=CHAT_ID,
                    user_id=BORIS,
                    first_name="Борис",
                    username="boris",
                    status="verified",
                    joined_at=NOW,
                    warning_count=1,
                ),
            ]
        )
        await session.commit()


@pytest.fixture
async def moderation_client(moderation_settings, session_factory, moderation_data):
    bot = MagicMock()
    for name in (
        "delete_message",
        "restrict_chat_member",
        "ban_chat_member",
        "unban_chat_member",
        "send_message",
    ):
        setattr(bot, name, AsyncMock())
    app = create_web_app(moderation_settings, session_factory, LoginTokens(), bot)
    async with TestClient(TestServer(app)) as client:
        yield client, bot


async def test_group_archive_and_export_are_team_only(moderation_client):
    client, _ = moderation_client
    denied = await client.get(f"/api/moderation/chats/{CHAT_ID}/messages", headers=tma(STRANGER))
    assert denied.status == 403

    auth = tma(ANYA)
    result = await (await client.get("/api/moderation/chats", headers=auth)).json()
    assert result["items"][0]["title"] == "Команда"
    page_response = await client.get(
        f"/api/moderation/chats/{CHAT_ID}/messages?q=Тестовое", headers=auth
    )
    page = await page_response.json()
    assert page["total"] == 1 and page["items"][0]["user_id"] == BORIS

    export = await client.get(f"/api/moderation/chats/{CHAT_ID}/export", headers=auth)
    assert export.status == 200
    payload = json.loads(await export.text())
    assert payload["format"] == "tg-assistant-group-archive/1"
    assert payload["messages"][0]["message_id"] == 42


async def test_team_can_update_rules_and_mute_member(moderation_client):
    client, bot = moderation_client
    auth = tma(ANYA)
    response = await client.put(
        f"/api/moderation/chats/{CHAT_ID}/settings",
        json={"captcha": False, "warn_limit": 4},
        headers=auth,
    )
    assert response.status == 200
    assert (await response.json())["captcha"] is False

    action = await client.post(
        f"/api/moderation/chats/{CHAT_ID}/members/action",
        json={"user_id": BORIS, "action": "mute", "minutes": 15},
        headers=auth,
    )
    assert action.status == 200
    bot.restrict_chat_member.assert_awaited_once()


async def test_moderation_page_assets_are_served(moderation_client):
    client, _ = moderation_client
    html = await (await client.get("/")).text()
    assert 'id="panel-moderation"' in html
    assert html.index("/static/moderation.js") < html.index("/static/app.js")
    assert (await client.get("/static/moderation.js")).status == 200
