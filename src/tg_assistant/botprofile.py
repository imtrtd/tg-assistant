"""Профиль бота: то, что раньше настраивалось только в @BotFather.

Имя, описания, команды, кнопка меню и режимы бота лежат в базе (`app_state`),
меняются в веб-интерфейсе на своём домене и применяются через Bot API — сразу
после сохранения и заново при каждом запуске. Аватар, имя пользователя и токен
Bot API не меняет: их по-прежнему задают в @BotFather (см. docs/appearance.md).
"""

import json
import logging
import re
from dataclasses import dataclass

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError
from aiogram.types import (
    BotCommand,
    BotCommandScopeAllGroupChats,
    BotCommandScopeAllPrivateChats,
    BotCommandScopeDefault,
    MenuButtonCommands,
    MenuButtonWebApp,
    WebAppInfo,
)
from sqlalchemy.ext.asyncio import AsyncSession

from .config import Settings
from .db import AppState
from .texts import (
    COMMAND_SPECS,
    DESCRIPTION_EN,
    DESCRIPTION_RU,
    PRIVATE_ONLY,
    SHORT_EN,
    SHORT_RU,
)

logger = logging.getLogger(__name__)

# Ключ в app_state: один профиль на бота, общий для всех узлов.
PROFILE_KEY = "bot_profile"
MENU_BUTTON_TEXT = "Открыть"
MAX_NAME = 64
MAX_SHORT = 120
MAX_DESCRIPTION = 512
MAX_COMMAND_DESCRIPTION = 256
MAX_COMMANDS = 100
COMMAND_RE = re.compile(r"^[a-z0-9_]{1,32}$")
# Строка команд в веб-интерфейсе: «note — Новая заметка», слэш и дефис необязательны.
COMMAND_LINE_RE = re.compile(r"^/?([a-z0-9_]{1,32})\s+[—–-]\s+(.+)$")
GROUP_SPECS = tuple(spec for spec in COMMAND_SPECS if spec[0] not in PRIVATE_ONLY)


@dataclass
class BotProfile:
    """Настройки бота, которые он ставит себе сам."""

    name: str = ""
    menu_text: str = MENU_BUTTON_TEXT
    short_ru: str = SHORT_RU
    short_en: str = SHORT_EN
    description_ru: str = DESCRIPTION_RU
    description_en: str = DESCRIPTION_EN
    commands_private: tuple[tuple[str, str], ...] = COMMAND_SPECS
    commands_group: tuple[tuple[str, str], ...] = GROUP_SPECS
    topics: bool = True
    topic_sidebar: bool = True
    business: bool = True
    inline: bool = True


def to_dict(profile: BotProfile) -> dict:
    return {
        "name": profile.name,
        "menu_text": profile.menu_text,
        "short_ru": profile.short_ru,
        "short_en": profile.short_en,
        "description_ru": profile.description_ru,
        "description_en": profile.description_en,
        "commands_private": [
            {"command": name, "description": text} for name, text in profile.commands_private
        ],
        "commands_group": [
            {"command": name, "description": text} for name, text in profile.commands_group
        ],
        "topics": profile.topics,
        "topic_sidebar": profile.topic_sidebar,
        "business": profile.business,
        "inline": profile.inline,
    }


def from_dict(data: dict) -> BotProfile:
    """Профиль из базы. Что не прочиталось — остаётся по умолчанию."""
    profile = BotProfile()
    for key in ("name", "menu_text", "short_ru", "short_en", "description_ru", "description_en"):
        value = data.get(key)
        if isinstance(value, str):
            setattr(profile, key, value)
    for key in ("topics", "topic_sidebar", "business", "inline"):
        value = data.get(key)
        if isinstance(value, bool):
            setattr(profile, key, value)
    profile.commands_private = _dict_commands(
        data.get("commands_private"), profile.commands_private
    )
    profile.commands_group = _dict_commands(data.get("commands_group"), profile.commands_group)
    return profile


def _dict_commands(value: object, fallback: tuple[tuple[str, str], ...]):
    if not isinstance(value, list):
        return fallback
    commands = []
    for item in value:
        if not isinstance(item, dict):
            return fallback
        name, text = item.get("command"), item.get("description")
        if not isinstance(name, str) or not isinstance(text, str) or not COMMAND_RE.match(name):
            return fallback
        commands.append((name, text))
    return tuple(commands)


def from_form(data: dict, base: BotProfile | None = None) -> BotProfile:
    """Профиль из того, что прислал веб-интерфейс. ValueError — что не так."""
    profile = base or BotProfile()
    fields = (
        ("name", MAX_NAME, "Имя"),
        ("menu_text", MAX_NAME, "Текст кнопки"),
        ("short_ru", MAX_SHORT, "Короткое описание (рус)"),
        ("short_en", MAX_SHORT, "Короткое описание (англ)"),
        ("description_ru", MAX_DESCRIPTION, "Описание (рус)"),
        ("description_en", MAX_DESCRIPTION, "Описание (англ)"),
    )
    for key, limit, title in fields:
        if key not in data:
            continue
        value = data[key]
        if not isinstance(value, str):
            raise ValueError(f"{title}: ожидается текст")
        value = value.strip()
        if len(value) > limit:
            raise ValueError(f"{title}: не длиннее {limit} символов")
        setattr(profile, key, value)
    for key, title in (
        ("commands_private", "Команды в личке"),
        ("commands_group", "Команды в группах"),
    ):
        if key not in data:
            continue
        value = data[key]
        if not isinstance(value, str):
            raise ValueError(f"{title}: ожидается текст")
        try:
            parsed = parse_commands(value)
        except ValueError as exc:
            raise ValueError(f"{title}: {exc}") from exc
        setattr(profile, key, parsed)
    for key in ("topics", "topic_sidebar", "business", "inline"):
        if key not in data:
            continue
        if not isinstance(data[key], bool):
            raise ValueError("Режимы бота: ожидается да или нет")
        setattr(profile, key, data[key])
    return profile


def parse_commands(text: str) -> tuple[tuple[str, str], ...]:
    """Разобрать строки «команда — описание» из поля в веб-интерфейсе."""
    commands: list[tuple[str, str]] = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        match = COMMAND_LINE_RE.match(line)
        if match is None:
            raise ValueError(f"«{line}» — нужна строка вида «note — Новая заметка»")
        name, description = match.group(1), match.group(2).strip()
        if not 1 <= len(description) <= MAX_COMMAND_DESCRIPTION:
            raise ValueError(f"/{name}: описание от 1 до {MAX_COMMAND_DESCRIPTION} символов")
        if any(name == seen for seen, _ in commands):
            raise ValueError(f"/{name} указана дважды")
        commands.append((name, description))
    if len(commands) > MAX_COMMANDS:
        raise ValueError(f"Команд не больше {MAX_COMMANDS}")
    return tuple(commands)


def format_commands(commands: tuple[tuple[str, str], ...]) -> str:
    return "\n".join(f"{name} — {description}" for name, description in commands)


async def load(session: AsyncSession) -> BotProfile:
    state = await session.get(AppState, PROFILE_KEY)
    if state is None:
        return BotProfile()
    try:
        data = json.loads(state.value)
    except ValueError:
        logger.warning("Bot profile in app_state is not JSON; using defaults")
        return BotProfile()
    return from_dict(data) if isinstance(data, dict) else BotProfile()


async def save(session: AsyncSession, profile: BotProfile) -> None:
    value = json.dumps(to_dict(profile), ensure_ascii=False)
    await session.merge(AppState(key=PROFILE_KEY, value=value))


def menu_button(settings: Settings, text: str):
    """Кнопка слева от поля ввода: мини-приложение при HTTPS-адресе, иначе команды."""
    if settings.mini_app_enabled:
        return MenuButtonWebApp(
            text=text or MENU_BUTTON_TEXT, web_app=WebAppInfo(url=settings.web_app_url)
        )
    return MenuButtonCommands()


async def apply(bot: Bot, settings: Settings, profile: BotProfile) -> list[str]:
    """Поставить профиль боту. Возвращает названия того, что Telegram не принял."""
    failed: list[str] = []
    if profile.name:
        await _call(failed, "имя", bot.set_my_name(profile.name))
    for language, text in ((None, profile.description_ru), ("en", profile.description_en)):
        await _call(
            failed,
            f"описание ({language or 'рус'})",
            bot.set_my_description(text, language_code=language),
        )
    for language, text in ((None, profile.short_ru), ("en", profile.short_en)):
        await _call(
            failed,
            f"короткое описание ({language or 'рус'})",
            bot.set_my_short_description(text, language_code=language),
        )
    private = _commands(profile.commands_private)
    group = _commands(profile.commands_group)
    await _call(
        failed,
        "команды (все чаты)",
        bot.set_my_commands(private, scope=BotCommandScopeDefault()),
    )
    await _call(
        failed,
        "команды (личка)",
        bot.set_my_commands(private, scope=BotCommandScopeAllPrivateChats()),
    )
    await _call(
        failed,
        "команды (группы)",
        bot.set_my_commands(group, scope=BotCommandScopeAllGroupChats()),
    )
    await apply_menu_button(bot, settings, profile.menu_text, failed)
    if settings.bot_settings_sync:
        await _call(
            failed,
            "режимы бота",
            bot.set_my_settings(
                has_topics_enabled=profile.topics,
                # Иначе Telegram заводит новую тему на каждое сообщение вне тем.
                allows_users_to_create_topics=False,
                has_topic_sidebar=profile.topic_sidebar,
                can_connect_to_business=profile.business,
                supports_inline_queries=profile.inline,
            ),
        )
    return failed


async def apply_menu_button(
    bot: Bot, settings: Settings, text: str = MENU_BUTTON_TEXT, failed: list[str] | None = None
) -> None:
    await _call(
        failed if failed is not None else [],
        "кнопка меню",
        bot.set_chat_menu_button(menu_button=menu_button(settings, text)),
    )


def _commands(commands: tuple[tuple[str, str], ...]) -> list[BotCommand]:
    return [BotCommand(command=name, description=text) for name, text in commands]


async def _call(failed: list[str], label: str, call) -> None:
    try:
        await call
    except TelegramAPIError:
        logger.exception("Bot profile: failed to set %s", label)
        failed.append(label)
