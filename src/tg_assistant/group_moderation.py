"""Group message capture, moderation and member verification for the main bot."""

import asyncio
import html
import json
import logging
import re
import time
from collections import defaultdict
from datetime import UTC, datetime, timedelta

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError
from aiogram.types import (
    ChatPermissions,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
    WebAppInfo,
)
from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from .config import Settings
from .db import GroupMember, GroupMessage, ModeratedChat

logger = logging.getLogger(__name__)

DEFAULT_GROUP_SETTINGS = {
    "captcha": True,
    "welcome": True,
    "welcome_text": "👋 {name}, добро пожаловать в {chat}! Нажмите кнопку ниже для проверки.",
    "block_links": True,
    "block_forwards": True,
    "anti_flood": True,
    "warn_limit": 3,
    "mute_minutes": 60,
    "banned_words": "",
}
PENDING_TTL = timedelta(minutes=15)
FLOOD_LIMIT = 6
FLOOD_WINDOW = 10
_flood_hits: dict[tuple[int, int], list[float]] = defaultdict(list)
_LINK_RE = re.compile(r"(?:https?://|www\.|t\.me/)", re.IGNORECASE)
_MEDIA_FIELDS = (
    "photo",
    "video",
    "animation",
    "document",
    "audio",
    "voice",
    "video_note",
    "sticker",
    "poll",
    "location",
    "venue",
    "contact",
    "dice",
    "story",
)


def utc(value: datetime | None = None) -> datetime:
    value = value or datetime.now(UTC)
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


def group_settings(chat: ModeratedChat) -> dict:
    try:
        saved = json.loads(chat.settings or "{}")
    except (TypeError, json.JSONDecodeError):
        saved = {}
    return {**DEFAULT_GROUP_SETTINGS, **saved}


def moderator_allowed(settings: Settings, user_id: int | None) -> bool:
    return user_id is not None and user_id in settings.moderator_ids


def _text(message: Message) -> str:
    return (message.text or message.caption or "").strip()


def _media_type(message: Message) -> str | None:
    return next((name for name in _MEDIA_FIELDS if getattr(message, name, None)), None)


def _word_char(char: str) -> bool:
    return bool(char) and (char.isalnum() or char == "_")


def _banned_word(text: str, raw_words: str) -> str | None:
    haystack = text.casefold()
    words = [word.strip().casefold() for word in re.split(r"[,\n;]", raw_words) if word.strip()]
    for word in words:
        start = haystack.find(word)
        while start >= 0:
            end = start + len(word)
            if not _word_char(haystack[start - 1] if start else "") and not _word_char(
                haystack[end] if end < len(haystack) else ""
            ):
                return word
            start = haystack.find(word, start + 1)
    return None


def _has_link(message: Message) -> bool:
    entities = [*(message.entities or []), *(message.caption_entities or [])]
    if any(
        getattr(entity.type, "value", entity.type) in {"url", "text_link"} for entity in entities
    ):
        return True
    return bool(_LINK_RE.search(_text(message)))


def _has_media_or_forward(message: Message) -> bool:
    return bool(message.forward_origin or message.forward_from or message.forward_from_chat)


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


async def _touch_chat(
    session: AsyncSession,
    message: Message | None = None,
    *,
    chat=None,
    bot_status: str | None = None,
) -> ModeratedChat:
    chat = chat or (message.chat if message else None)
    if chat is None:
        raise ValueError("A group chat is required")
    row = await session.get(ModeratedChat, chat.id)
    now = utc(message.date if message else None)
    if row is None:
        row = ModeratedChat(
            chat_id=chat.id,
            title=chat.title or str(chat.id),
            bot_status=bot_status or "member",
            settings=json.dumps(DEFAULT_GROUP_SETTINGS, ensure_ascii=False),
            created_at=now,
            last_update_at=now,
        )
        session.add(row)
    else:
        row.title = chat.title or row.title
        row.last_update_at = now
        if bot_status:
            row.bot_status = bot_status
    return row


async def _record_message(session: AsyncSession, message: Message) -> None:
    if message.message_id <= 0:
        return
    existing = await session.scalar(
        select(GroupMessage).where(
            GroupMessage.chat_id == message.chat.id,
            GroupMessage.message_id == message.message_id,
        )
    )
    sender = message.from_user
    values = {
        "user_id": sender.id if sender else None,
        "username": sender.username if sender else None,
        "first_name": sender.first_name if sender else None,
        "text": _text(message) or None,
        "media_type": _media_type(message),
        "created_at": utc(message.date),
    }
    if existing is None:
        session.add(
            GroupMessage(
                chat_id=message.chat.id,
                message_id=message.message_id,
                deleted=False,
                **values,
            )
        )
    else:
        for key, value in values.items():
            setattr(existing, key, value)


async def _member(
    session: AsyncSession,
    chat_id: int,
    user_id: int,
    *,
    first_name: str | None = None,
    username: str | None = None,
    status: str | None = None,
) -> GroupMember:
    row = await session.get(GroupMember, (chat_id, user_id))
    if row is None:
        row = GroupMember(
            chat_id=chat_id,
            user_id=user_id,
            first_name=first_name,
            username=username,
            status=status or "verified",
            joined_at=datetime.now(UTC),
            warning_count=0,
        )
        session.add(row)
    else:
        if first_name is not None:
            row.first_name = first_name
        if username is not None:
            row.username = username
        if status is not None:
            row.status = status
    return row


def _welcome(settings: dict, member, chat) -> str:
    text = str(settings.get("welcome_text") or DEFAULT_GROUP_SETTINGS["welcome_text"])
    return text.replace(
        "{name}", html.escape(member.first_name or member.username or "друг")
    ).replace("{chat}", html.escape(chat.title or "группу"))


async def _new_members(
    bot: Bot, session: AsyncSession, message: Message, settings: Settings
) -> None:
    chat_row = await session.get(ModeratedChat, message.chat.id)
    options = group_settings(chat_row) if chat_row else DEFAULT_GROUP_SETTINGS
    for member in message.new_chat_members or []:
        if member.is_bot:
            continue
        trusted = moderator_allowed(settings, member.id)
        status = "verified" if trusted or not options["captcha"] else "pending"
        await _member(
            session,
            message.chat.id,
            member.id,
            first_name=member.first_name,
            username=member.username,
            status=status,
        )
        if status == "pending":
            try:
                await bot.restrict_chat_member(
                    message.chat.id, member.id, permissions=_permissions(False)
                )
                keyboard = InlineKeyboardMarkup(
                    inline_keyboard=[
                        [
                            InlineKeyboardButton(
                                text="Я не робот", callback_data=f"gverify:{member.id}"
                            )
                        ]
                    ]
                )
                await bot.send_message(
                    message.chat.id,
                    _welcome(options, member, message.chat),
                    reply_markup=keyboard,
                    parse_mode="HTML",
                )
            except TelegramAPIError:
                logger.exception("Could not start captcha for %s in %s", member.id, message.chat.id)
        elif options["welcome"] and not trusted:
            try:
                await bot.send_message(
                    message.chat.id, _welcome(options, member, message.chat), parse_mode="HTML"
                )
            except TelegramAPIError:
                logger.exception("Could not welcome %s in %s", member.id, message.chat.id)


async def _punish(
    bot: Bot,
    session: AsyncSession,
    message: Message,
    reason: str,
    options: dict,
    *,
    mute_minutes: int | None = None,
) -> None:
    deleted = False
    try:
        await bot.delete_message(message.chat.id, message.message_id)
        deleted = True
    except TelegramAPIError:
        logger.warning("Could not delete message %s in %s", message.message_id, message.chat.id)
    saved = await session.scalar(
        select(GroupMessage).where(
            GroupMessage.chat_id == message.chat.id,
            GroupMessage.message_id == message.message_id,
        )
    )
    if saved is not None:
        saved.deleted = deleted
    sender = message.from_user
    if sender is None:
        await session.commit()
        return
    member = await _member(
        session,
        message.chat.id,
        sender.id,
        first_name=sender.first_name,
        username=sender.username,
        status="verified",
    )
    member.warning_count += 1
    limit = max(1, int(options.get("warn_limit") or 3))
    duration = mute_minutes or (
        int(options.get("mute_minutes") or 60) if member.warning_count >= limit else None
    )
    text = (
        f"Предупреждение {member.warning_count}/{limit}: сообщение удалено ({html.escape(reason)})."
    )
    if duration:
        try:
            await bot.restrict_chat_member(
                message.chat.id,
                sender.id,
                permissions=_permissions(False),
                until_date=datetime.now(UTC) + timedelta(minutes=duration),
            )
            member.warning_count = 0
            text = f"Сообщение удалено ({html.escape(reason)}); мут на {duration} мин."
        except TelegramAPIError:
            logger.exception("Could not mute %s in %s", sender.id, message.chat.id)
    await session.commit()
    try:
        await bot.send_message(
            message.chat.id,
            f'<a href="tg://user?id={sender.id}">{html.escape(sender.first_name)}</a>: {text}',
            parse_mode="HTML",
        )
    except TelegramAPIError:
        logger.exception("Could not report moderation in %s", message.chat.id)


async def handle_group_message(
    bot: Bot, session: AsyncSession, settings: Settings, message: Message
) -> None:
    await _touch_chat(session, message)
    await _record_message(session, message)
    sender = message.from_user
    if sender is not None and not sender.is_bot:
        await _member(
            session,
            message.chat.id,
            sender.id,
            first_name=sender.first_name,
            username=sender.username,
        )
    await session.commit()

    if message.new_chat_members:
        await _new_members(bot, session, message, settings)
        await session.commit()

    sender = message.from_user
    text = _text(message)
    if sender is None or sender.is_bot:
        return
    command = text.split(maxsplit=1)[0].split("@")[0].lower() if text else ""
    if command == "/id":
        await bot.send_message(
            message.chat.id,
            f"Чат: <code>{message.chat.id}</code>\nТы: <code>{sender.id}</code>",
            parse_mode="HTML",
        )
        return
    if text.startswith("/") or moderator_allowed(settings, sender.id):
        return

    chat = await session.get(ModeratedChat, message.chat.id)
    options = group_settings(chat) if chat else DEFAULT_GROUP_SETTINGS
    member = await session.get(GroupMember, (message.chat.id, sender.id))
    if options["captcha"] and member is not None and member.status == "pending":
        try:
            await bot.delete_message(message.chat.id, message.message_id)
        except TelegramAPIError:
            pass
        return

    reason = None
    if options["banned_words"] and (word := _banned_word(text, options["banned_words"])):
        reason = f"стоп-слово «{word}»"
    elif options["block_links"] and _has_link(message):
        reason = "ссылка"
    elif options["block_forwards"] and _has_media_or_forward(message):
        reason = "пересылка"
    elif options["anti_flood"]:
        now = time.monotonic()
        key = (message.chat.id, sender.id)
        recent = [stamp for stamp in _flood_hits[key] if now - stamp <= FLOOD_WINDOW]
        recent.append(now)
        _flood_hits[key] = recent
        if len(recent) > FLOOD_LIMIT:
            _flood_hits.pop(key, None)
            reason = "флуд"
    if len(_flood_hits) > 5000:
        _flood_hits.clear()
    if reason:
        await _punish(
            bot,
            session,
            message,
            reason,
            options,
            mute_minutes=10 if reason == "флуд" else None,
        )


async def handle_verification(
    bot: Bot, session: AsyncSession, callback, settings: Settings
) -> None:
    try:
        target_id = int(str(callback.data).split(":", 1)[1])
    except (ValueError, IndexError):
        await callback.answer("Проверка недействительна", show_alert=True)
        return
    chat_id = callback.message.chat.id if callback.message else None
    if chat_id is None or callback.from_user.id != target_id:
        await callback.answer("Эта проверка не для вас", show_alert=True)
        return
    member = await session.get(GroupMember, (chat_id, target_id))
    if member is None or member.status != "pending":
        await callback.answer("Проверка уже завершена", show_alert=True)
        return
    chat = await session.get(ModeratedChat, chat_id)
    if chat is None:
        await callback.answer("Группа не найдена", show_alert=True)
        return
    try:
        await bot.restrict_chat_member(chat_id, target_id, permissions=_permissions(True))
        member.status = "verified"
        await session.commit()
        if callback.message:
            await callback.message.delete()
        await callback.answer("Проверка пройдена")
    except TelegramAPIError:
        logger.exception("Could not verify %s in %s", target_id, chat_id)
        await callback.answer(
            "Не удалось снять ограничение. Обратитесь к администратору.",
            show_alert=True,
        )


async def handle_bot_membership(
    bot: Bot, session: AsyncSession, update, settings: Settings
) -> None:
    event = update.my_chat_member
    chat = event.chat
    if chat.type not in {"group", "supergroup"}:
        return
    member = event.new_chat_member
    status = member.status
    was_active = event.old_chat_member.status in {
        "member",
        "administrator",
        "creator",
        "restricted",
    }
    row = await _touch_chat(session, chat=chat, bot_status=status)
    await session.commit()
    is_active = status in {"member", "administrator", "creator", "restricted"}
    if not is_active or was_active:
        return
    text = (
        "Бот подключён. Он сохраняет новые сообщения и применяет настройки модерации.\n\n"
        f"ID группы: <code>{chat.id}</code>. Выдайте боту права удалять сообщения, "
        "ограничивать и блокировать участников."
    )
    markup = None
    if settings.mini_app_enabled:
        markup = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(
                        text="Открыть управление группами",
                        web_app=WebAppInfo(url=settings.app_url(open="moderation")),
                    )
                ]
            ]
        )
    if row:
        try:
            await bot.send_message(chat.id, text, parse_mode="HTML", reply_markup=markup)
        except TelegramAPIError:
            logger.exception("Could not announce group moderation in %s", chat.id)


async def run_pending_cleanup(
    bot: Bot,
    session_factory: async_sessionmaker[AsyncSession],
    interval_seconds: int = 300,
) -> None:
    """Kick members who never completed the group captcha."""
    while True:
        try:
            await _cleanup_pending_once(bot, session_factory)
        except asyncio.CancelledError:
            raise
        except Exception:  # база может быть уже закрыта при остановке или недоступна
            logger.warning("Group captcha cleanup pass failed", exc_info=True)
        await asyncio.sleep(interval_seconds)


async def _cleanup_pending_once(
    bot: Bot, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    cutoff = datetime.now(UTC) - PENDING_TTL
    async with session_factory() as session:
        pending = list(
            (
                await session.scalars(
                    select(GroupMember)
                    .where(and_(GroupMember.status == "pending", GroupMember.joined_at < cutoff))
                    .limit(100)
                )
            ).all()
        )
        for row in pending:
            try:
                await bot.ban_chat_member(row.chat_id, row.user_id)
                await bot.unban_chat_member(row.chat_id, row.user_id, only_if_banned=True)
                row.status = "kicked"
            except TelegramAPIError:
                logger.warning("Could not remove unverified %s from %s", row.user_id, row.chat_id)
        if pending:
            await session.commit()
