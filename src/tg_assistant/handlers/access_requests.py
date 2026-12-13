"""Заявки на доступ: чужой пишет боту, владелец одобряет или отклоняет кнопкой."""

import html
import logging

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramAPIError
from aiogram.filters.callback_data import CallbackData
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message, Update
from aiogram.types import User as TgUser
from aiogram.utils.keyboard import InlineKeyboardBuilder
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from ..config import Settings
from ..db import AccessRequest
from ..db import access as repo
from ..texts import ACCESS_ALERT
from ..topics import HOME, topic_kind

logger = logging.getLogger(__name__)

SENT = "Заявка на доступ отправлена владельцу. Когда её рассмотрят, я напишу."
WAITING = "Заявка уже отправлена, ждём решения владельца."
REJECTED = "Владелец отклонил заявку на доступ."
GRANTED = "Доступ открыт. Нажмите /start."


class AccessDecision(CallbackData, prefix="acc"):
    action: str  # ok | no
    user_id: int


def _label(request: AccessRequest) -> str:
    handle = f" @{request.username}" if request.username else ""
    return f"{html.escape(request.first_name)}{handle} (<code>{request.user_id}</code>)"


def _keyboard(user_id: int) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="✅ Одобрить", callback_data=AccessDecision(action="ok", user_id=user_id))
    kb.button(text="⛔ Отклонить", callback_data=AccessDecision(action="no", user_id=user_id))
    return kb.as_markup()


def make_handler(settings: Settings, session_factory: async_sessionmaker[AsyncSession]):
    async def on_stranger(update: Update, tg_user: TgUser, data: dict) -> bool:
        bot: Bot | None = data.get("bot")
        message = update.message
        if bot is None or message is None or message.chat.type != "private":
            return False
        if not settings.approver_ids:
            return False
        async with session_factory() as session:
            request = await repo.get_request(session, tg_user.id)
            if request is None:
                request = await repo.create_request(
                    session, tg_user.id, tg_user.username, tg_user.first_name
                )
                text = SENT
                notify = True
            else:
                text = REJECTED if request.status == repo.DENIED else WAITING
                notify = False
            label = _label(request)
        await message.answer(text)
        if notify:
            for approver in settings.approver_ids:
                try:
                    with topic_kind(HOME):
                        await bot.send_message(
                            approver,
                            f"Заявка на доступ к боту: {label}",
                            parse_mode="HTML",
                            reply_markup=_keyboard(tg_user.id),
                        )
                except TelegramAPIError:
                    logger.exception("Failed to notify approver %s", approver)
        return True

    return on_stranger


async def decide(
    query: CallbackQuery,
    callback_data: AccessDecision,
    bot: Bot,
    session: AsyncSession,
    settings: Settings,
) -> None:
    if query.from_user.id not in settings.approver_ids:
        await query.answer(ACCESS_ALERT, show_alert=True)
        return
    approved = callback_data.action == "ok"
    request = await repo.set_status(
        session, callback_data.user_id, repo.APPROVED if approved else repo.DENIED
    )
    if request is None:
        await query.answer("Заявка не найдена", show_alert=True)
        return
    if approved:
        settings.approved_user_ids.add(request.user_id)
    else:
        settings.approved_user_ids.discard(request.user_id)
    verdict = "✅ Одобрено" if approved else "⛔ Отклонено"
    if isinstance(query.message, Message):
        await query.message.edit_text(f"{verdict}: {_label(request)}", parse_mode="HTML")
    await query.answer(verdict)
    try:
        await bot.send_message(request.user_id, GRANTED if approved else REJECTED)
    except TelegramAPIError:
        logger.warning("Cannot notify applicant %s", request.user_id)


def create_router() -> Router:
    router = Router(name="access_requests")
    router.callback_query.register(decide, AccessDecision.filter(F.action.in_({"ok", "no"})))
    return router
