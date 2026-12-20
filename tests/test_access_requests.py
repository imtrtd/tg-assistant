import pytest

from tg_assistant.bot import create_dispatcher
from tg_assistant.config import Settings
from tg_assistant.db import AccessRequest

from .conftest import ALLOWED_ID, callback_from, sent_texts, update_from


@pytest.fixture
def dp_requests(session_factory, monkeypatch):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "42:TEST")
    monkeypatch.setenv("ALLOWED_USER_IDS", str(ALLOWED_ID))
    monkeypatch.setenv("ACCESS_REQUESTS", "true")
    return create_dispatcher(Settings(_env_file=None), session_factory)


async def test_request_is_sent_to_owner_and_approval_opens_access(
    bot, dp_requests, session_factory
):
    await dp_requests.feed_update(bot, update_from(7, "/start"))

    texts = sent_texts(bot)
    assert "Заявка на доступ отправлена" in texts[0]
    assert "Заявка на доступ к боту" in texts[1] and "<code>7</code>" in texts[1]
    async with session_factory() as session:
        assert (await session.get(AccessRequest, 7)).status == "pending"

    await dp_requests.feed_update(bot, callback_from(ALLOWED_ID, "acc:ok:7"))
    bot.calls.reset_mock()
    await dp_requests.feed_update(bot, update_from(7, "/help"))

    assert "Доступ к боту закрыт" not in "".join(sent_texts(bot))
    assert sent_texts(bot)


async def test_denied_stranger_stays_out_and_only_owner_can_decide(
    bot, dp_requests, session_factory
):
    await dp_requests.feed_update(bot, update_from(7, "/start"))
    await dp_requests.feed_update(bot, callback_from(ALLOWED_ID, "acc:no:7"))
    bot.calls.reset_mock()

    await dp_requests.feed_update(bot, update_from(7, "/start"))
    assert "отклонил" in sent_texts(bot)[0]

    await dp_requests.feed_update(bot, update_from(8, "/start"))
    await dp_requests.feed_update(bot, callback_from(8, "acc:ok:8"))
    async with session_factory() as session:
        assert (await session.get(AccessRequest, 8)).status == "pending"
