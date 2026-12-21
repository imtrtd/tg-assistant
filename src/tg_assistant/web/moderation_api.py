"""Authenticated API for group moderation and its searchable message archive."""

import json
from datetime import UTC, datetime, time, timedelta

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError
from aiogram.types import ChatPermissions
from aiohttp import web
from sqlalchemy import func, select

from ..db import GroupMember, GroupMessage, ModeratedChat
from ..group_moderation import group_settings
from .api import _body
from .keys import BOT, DB, SETTINGS, USER

PAGE_SIZE = 50
MAX_PAGE_SIZE = 100


def _error(status: int, message: str) -> web.Response:
    return web.json_response({"error": message}, status=status)


def _is_moderator(request: web.Request) -> bool:
    return request[USER].id in request.app[SETTINGS].moderator_ids


def _forbidden() -> web.Response:
    return _error(403, "Доступ к управлению группами закрыт")


def _when(value: datetime | None) -> str | None:
    if value is None:
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _message(row: GroupMessage) -> dict:
    return {
        "id": row.id,
        "chat_id": row.chat_id,
        "message_id": row.message_id,
        "user_id": row.user_id,
        "username": row.username,
        "first_name": row.first_name,
        "text": row.text,
        "media_type": row.media_type,
        "created_at": _when(row.created_at),
        "deleted": row.deleted,
    }


def _permissions(allowed: bool) -> ChatPermissions:
    keys = (
        "can_send_messages",
        "can_send_audios",
        "can_send_documents",
        "can_send_photos",
        "can_send_videos",
        "can_send_video_notes",
        "can_send_voice_notes",
        "can_send_polls",
        "can_send_other_messages",
        "can_add_web_page_previews",
    )
    return ChatPermissions(**{key: allowed for key in keys})


async def overview(request: web.Request) -> web.Response:
    if not _is_moderator(request):
        return _forbidden()
    session = request[DB]
    chats = await session.scalar(select(func.count()).select_from(ModeratedChat)) or 0
    messages = await session.scalar(select(func.count()).select_from(GroupMessage)) or 0
    members = await session.scalar(select(func.count()).select_from(GroupMember)) or 0
    return web.json_response({"chats": chats, "messages": messages, "members": members})


async def list_chats(request: web.Request) -> web.Response:
    if not _is_moderator(request):
        return _forbidden()
    session = request[DB]
    rows = list((await session.scalars(select(ModeratedChat).order_by(ModeratedChat.title))).all())
    items = []
    for chat in rows:
        chat_id = chat.chat_id
        messages = await session.scalar(
            select(func.count()).select_from(GroupMessage).where(GroupMessage.chat_id == chat_id)
        )
        members = await session.scalar(
            select(func.count()).select_from(GroupMember).where(GroupMember.chat_id == chat_id)
        )
        items.append(
            {
                "chat_id": chat_id,
                "title": chat.title,
                "bot_status": chat.bot_status,
                "last_update_at": _when(chat.last_update_at),
                "messages": messages or 0,
                "members": members or 0,
            }
        )
    return web.json_response({"items": items})


async def _chat(request: web.Request) -> ModeratedChat | None:
    if not _is_moderator(request):
        return None
    try:
        chat_id = int(request.match_info["chat_id"])
    except (ValueError, KeyError):
        return None
    return await request[DB].get(ModeratedChat, chat_id)


async def stats(request: web.Request) -> web.Response:
    if not _is_moderator(request):
        return _forbidden()
    chat = await _chat(request)
    if chat is None:
        return _error(404, "Группа не найдена")
    session = request[DB]
    now = datetime.now(UTC)
    chat_id = chat.chat_id
    day_ago = now - timedelta(days=1)
    group_total = select(func.count()).select_from(GroupMessage)
    members_total = select(func.count()).select_from(GroupMember)
    messages = await session.scalar(group_total.where(GroupMessage.chat_id == chat_id))
    recent = await session.scalar(
        group_total.where(GroupMessage.chat_id == chat_id, GroupMessage.created_at >= day_ago)
    )
    members = await session.scalar(members_total.where(GroupMember.chat_id == chat_id))
    pending = await session.scalar(
        members_total.where(GroupMember.chat_id == chat_id, GroupMember.status == "pending")
    )
    messages = messages or 0
    recent = recent or 0
    members = members or 0
    pending = pending or 0
    return web.json_response(
        {
            "messages": messages,
            "last_day": recent,
            "members": members,
            "pending": pending,
            "bot_status": chat.bot_status,
            "last_update_at": _when(chat.last_update_at),
        }
    )


def _date(value: str | None, *, end: bool = False) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError as exc:
        raise web.HTTPBadRequest(reason="Некорректный диапазон дат") from exc
    if len(value) == 10:
        parsed = datetime.combine(parsed.date(), time.max if end else time.min)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


async def list_messages(request: web.Request) -> web.Response:
    if not _is_moderator(request):
        return _forbidden()
    chat = await _chat(request)
    if chat is None:
        return _error(404, "Группа не найдена")
    session = request[DB]
    stmt = select(GroupMessage).where(GroupMessage.chat_id == chat.chat_id)
    query = request.query.get("q", "").strip()
    if query:
        escaped = query.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        stmt = stmt.where(GroupMessage.text.ilike(f"%{escaped}%", escape="\\"))
    try:
        user_id = request.query.get("user_id")
        if user_id:
            stmt = stmt.where(GroupMessage.user_id == int(user_id))
        before = request.query.get("from")
        after = request.query.get("to")
        if before:
            stmt = stmt.where(GroupMessage.created_at >= _date(before))
        if after:
            stmt = stmt.where(GroupMessage.created_at <= _date(after, end=True))
    except ValueError as exc:
        raise web.HTTPBadRequest(reason="Некорректный ID автора") from exc
    media = request.query.get("media", "").strip()
    if media == "none":
        stmt = stmt.where(GroupMessage.media_type.is_(None))
    elif media:
        stmt = stmt.where(GroupMessage.media_type == media)
    try:
        limit = max(1, min(int(request.query.get("limit", PAGE_SIZE)), MAX_PAGE_SIZE))
        offset = max(0, int(request.query.get("offset", 0)))
    except ValueError as exc:
        raise web.HTTPBadRequest(reason="Некорректные параметры страницы") from exc
    total = await session.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = list(
        (
            await session.scalars(stmt.order_by(GroupMessage.id.desc()).limit(limit).offset(offset))
        ).all()
    )
    return web.json_response(
        {
            "items": [_message(row) for row in rows],
            "total": total,
            "has_more": offset + len(rows) < total,
        }
    )


async def list_members(request: web.Request) -> web.Response:
    if not _is_moderator(request):
        return _forbidden()
    chat = await _chat(request)
    if chat is None:
        return _error(404, "Группа не найдена")
    query = request.query.get("q", "").strip()
    stmt = select(GroupMember).where(GroupMember.chat_id == chat.chat_id)
    if query:
        escaped = query.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        stmt = stmt.where(
            GroupMember.first_name.ilike(f"%{escaped}%", escape="\\")
            | GroupMember.username.ilike(f"%{escaped.lstrip('@')}%", escape="\\")
        )
    rows = list((await request[DB].scalars(stmt.order_by(GroupMember.first_name).limit(200))).all())
    return web.json_response(
        {
            "items": [
                {
                    "user_id": row.user_id,
                    "first_name": row.first_name,
                    "username": row.username,
                    "status": row.status,
                    "joined_at": _when(row.joined_at),
                    "warning_count": row.warning_count,
                }
                for row in rows
            ]
        }
    )


async def get_settings(request: web.Request) -> web.Response:
    if not _is_moderator(request):
        return _forbidden()
    chat = await _chat(request)
    if chat is None:
        return _error(404, "Группа не найдена")
    return web.json_response(group_settings(chat))


async def update_settings(request: web.Request) -> web.Response:
    if not _is_moderator(request):
        return _forbidden()
    chat = await _chat(request)
    if chat is None:
        return _error(404, "Группа не найдена")
    data = await _body(request)
    options = group_settings(chat)
    for key in ("captcha", "welcome", "block_links", "block_forwards", "anti_flood"):
        if key in data:
            if not isinstance(data[key], bool):
                return _error(400, f"{key}: ожидается true или false")
            options[key] = data[key]
    if "welcome_text" in data:
        if not isinstance(data["welcome_text"], str) or len(data["welcome_text"]) > 512:
            return _error(400, "Текст приветствия должен быть не длиннее 512 символов")
        options["welcome_text"] = data["welcome_text"]
    if "banned_words" in data:
        if not isinstance(data["banned_words"], str) or len(data["banned_words"]) > 2000:
            return _error(400, "Список стоп-слов должен быть не длиннее 2000 символов")
        options["banned_words"] = data["banned_words"]
    for key, low, high in (("warn_limit", 1, 20), ("mute_minutes", 1, 10080)):
        if key in data:
            if (
                isinstance(data[key], bool)
                or not isinstance(data[key], int)
                or not low <= data[key] <= high
            ):
                return _error(400, f"{key}: значение от {low} до {high}")
            options[key] = data[key]
    chat.settings = json.dumps(options, ensure_ascii=False)
    await request[DB].commit()
    return web.json_response(options)


async def member_action(request: web.Request) -> web.Response:
    if not _is_moderator(request):
        return _forbidden()
    chat = await _chat(request)
    if chat is None:
        return _error(404, "Группа не найдена")
    data = await _body(request)
    try:
        user_id = int(data.get("user_id"))
    except (TypeError, ValueError):
        return _error(400, "Нужен корректный ID участника")
    if not user_id:
        return _error(400, "Нужен корректный ID участника")
    action = data.get("action")
    session = request[DB]
    member = await session.get(GroupMember, (chat.chat_id, user_id))
    if member is None:
        member = GroupMember(
            chat_id=chat.chat_id,
            user_id=user_id,
            status="verified",
            joined_at=datetime.now(UTC),
            warning_count=0,
        )
        session.add(member)
    bot: Bot | None = request.app.get(BOT)
    if bot is None:
        return _error(503, "Бот недоступен")
    try:
        if action == "warn":
            member.warning_count += 1
            options = group_settings(chat)
            limit = int(options["warn_limit"])
            if member.warning_count >= limit:
                duration = int(options["mute_minutes"])
                await bot.restrict_chat_member(
                    chat.chat_id,
                    user_id,
                    permissions=_permissions(False),
                    until_date=datetime.now(UTC) + timedelta(minutes=duration),
                )
                member.warning_count = 0
                member.status = "restricted"
                text = f"Мут на {duration} мин.: достигнут лимит предупреждений."
            else:
                text = f"Предупреждение {member.warning_count}/{limit}."
            await bot.send_message(chat.chat_id, text)
        elif action == "mute":
            duration = data.get("minutes", int(group_settings(chat)["mute_minutes"]))
            if (
                isinstance(duration, bool)
                or not isinstance(duration, int)
                or not 1 <= duration <= 10080
            ):
                return _error(400, "Время мута: от 1 до 10080 минут")
            await bot.restrict_chat_member(
                chat.chat_id,
                user_id,
                permissions=_permissions(False),
                until_date=datetime.now(UTC) + timedelta(minutes=duration),
            )
            member.status = "restricted"
            text = f"Мут на {duration} мин."
        elif action == "unmute":
            await bot.restrict_chat_member(chat.chat_id, user_id, permissions=_permissions(True))
            member.status = "verified"
            text = "Ограничения сняты."
        elif action == "ban":
            await bot.ban_chat_member(chat.chat_id, user_id)
            member.status = "banned"
            text = "Участник заблокирован."
        elif action == "unban":
            await bot.unban_chat_member(chat.chat_id, user_id, only_if_banned=True)
            member.status = "verified"
            text = "Блокировка снята."
        elif action == "clearwarns":
            member.warning_count = 0
            text = "Предупреждения сброшены."
        else:
            return _error(400, "Неизвестное действие")
    except TelegramAPIError:
        return _error(502, "Telegram не выполнил действие. Проверьте права бота в группе.")
    await session.commit()
    return web.json_response({"ok": True, "message": text})


async def delete_message(request: web.Request) -> web.Response:
    if not _is_moderator(request):
        return _forbidden()
    chat = await _chat(request)
    if chat is None:
        return _error(404, "Группа не найдена")
    try:
        message_id = int(request.match_info["message_id"])
    except ValueError:
        return _error(400, "Некорректный ID сообщения")
    session = request[DB]
    row = await session.scalar(
        select(GroupMessage).where(
            GroupMessage.chat_id == chat.chat_id, GroupMessage.message_id == message_id
        )
    )
    if row is None:
        return _error(404, "Сообщение не найдено")
    bot: Bot | None = request.app.get(BOT)
    if bot is None:
        return _error(503, "Бот недоступен")
    try:
        await bot.delete_message(chat.chat_id, message_id)
    except TelegramAPIError:
        return _error(502, "Telegram не удалил сообщение. Проверьте права бота в группе.")
    row.deleted = True
    await session.commit()
    return web.json_response({"ok": True})


async def export_archive(request: web.Request) -> web.StreamResponse:
    if not _is_moderator(request):
        return _forbidden()
    chat = await _chat(request)
    if chat is None:
        return _error(404, "Группа не найдена")
    response = web.StreamResponse(
        headers={
            "Content-Type": "application/json; charset=utf-8",
            "Content-Disposition": f'attachment; filename="group-archive-{chat.chat_id}.json"',
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
        }
    )
    await response.prepare(request)
    await response.write(
        json.dumps(
            {
                "format": "tg-assistant-group-archive/1",
                "chat_id": chat.chat_id,
                "title": chat.title,
                "messages": [],
            },
            ensure_ascii=False,
        )[:-2].encode()
    )
    rows = await request[DB].stream_scalars(
        select(GroupMessage).where(GroupMessage.chat_id == chat.chat_id).order_by(GroupMessage.id)
    )
    first = True
    async for row in rows:
        encoded = json.dumps(_message(row), ensure_ascii=False, separators=(",", ":"))
        chunk = ("" if first else ",") + encoded
        await response.write(chunk.encode())
        first = False
    await response.write(b"]}")
    return response


def setup_routes(app: web.Application) -> None:
    router = app.router
    router.add_get("/api/moderation/overview", overview)
    router.add_get("/api/moderation/chats", list_chats)
    router.add_get(r"/api/moderation/chats/{chat_id:-?\d+}/stats", stats)
    router.add_get(r"/api/moderation/chats/{chat_id:-?\d+}/messages", list_messages)
    router.add_get(r"/api/moderation/chats/{chat_id:-?\d+}/members", list_members)
    router.add_get(r"/api/moderation/chats/{chat_id:-?\d+}/settings", get_settings)
    router.add_put(r"/api/moderation/chats/{chat_id:-?\d+}/settings", update_settings)
    router.add_post(r"/api/moderation/chats/{chat_id:-?\d+}/members/action", member_action)
    router.add_delete(
        r"/api/moderation/chats/{chat_id:-?\d+}/messages/{message_id:\d+}",
        delete_message,
    )
    router.add_get(r"/api/moderation/chats/{chat_id:-?\d+}/export", export_archive)
