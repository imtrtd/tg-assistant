import asyncio
import os
from datetime import UTC, datetime

from sqlalchemy import select

from tg_assistant.copy_db import copy
from tg_assistant.db import (
    GroupMember,
    GroupMessage,
    ModeratedChat,
    Note,
    User,
    create_engine,
    create_session_factory,
    run_migrations,
)
from tg_assistant.db import notes as repo


def test_copy_moves_rows_and_keeps_ids(tmp_path):
    # TEST_COPY_TARGET_URL=postgresql+asyncpg://... — проверить перенос в пустой Postgres.
    src = f"sqlite+aiosqlite:///{tmp_path / 'src.db'}"
    dst = os.environ.get("TEST_COPY_TARGET_URL", f"sqlite+aiosqlite:///{tmp_path / 'dst.db'}")
    run_migrations(src)  # миграции вызываются вне event loop
    run_migrations(dst)
    asyncio.run(_check_copy(src, dst))


async def _check_copy(src: str, dst: str) -> None:
    engine = create_engine(src)
    async with create_session_factory(engine)() as session:
        session.add(User(id=1, first_name="Аня", timezone="UTC"))
        await session.flush()
        await repo.add_note(session, 1, "a")
        await repo.add_note(session, 1, "b")
        now = datetime.now(UTC)
        session.add(
            ModeratedChat(
                chat_id=-1001234567890,
                title="Команда",
                bot_status="administrator",
                settings='{"captcha":false}',
                created_at=now,
                last_update_at=now,
            )
        )
        session.add(
            GroupMessage(
                chat_id=-1001234567890,
                message_id=55,
                user_id=1,
                username="anya",
                first_name="Аня",
                text="Сохранённое сообщение",
                media_type=None,
                created_at=now,
                deleted=False,
            )
        )
        session.add(
            GroupMember(
                chat_id=-1001234567890,
                user_id=1,
                first_name="Аня",
                username="anya",
                status="verified",
                joined_at=now,
                warning_count=2,
            )
        )
        await session.commit()
    await engine.dispose()

    counts = await copy(src, dst)

    assert counts["users"] == 1 and counts["notes"] == 2
    assert counts["moderated_chats"] == 1
    assert counts["group_messages"] == 1 and counts["group_members"] == 1
    engine = create_engine(dst)
    async with create_session_factory(engine)() as session:
        await repo.add_note(session, 1, "c")  # новые id не пересекаются со старыми
        ids = (await session.scalars(select(Note.id).order_by(Note.id))).all()
        message = await session.scalar(select(GroupMessage))
        member = await session.get(GroupMember, (-1001234567890, 1))
    await engine.dispose()
    assert ids == [1, 2, 3]
    assert message is not None and message.message_id == 55
    assert member is not None and member.warning_count == 2
