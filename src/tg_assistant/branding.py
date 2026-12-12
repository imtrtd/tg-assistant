"""Меню команд, описание бота и кнопка меню. Вызывается при каждом старте.

Тексты берутся из профиля бота (`botprofile.py`): его меняют на сайте, а не в
@BotFather, и он же применяется сразу после сохранения. Аватар и картинку описания
Bot API не ставит — эти два файла загружают в @BotFather, см. docs/appearance.md.
"""

import logging
from pathlib import Path

from aiogram import Bot

from .botprofile import MENU_BUTTON_TEXT, BotProfile, apply, apply_menu_button
from .config import Settings

logger = logging.getLogger(__name__)

ASSETS = Path(__file__).resolve().parent / "assets"


def banner_file(section: str) -> Path:
    return ASSETS / "banners" / f"{section}.png"


async def setup_bot_profile(
    bot: Bot, settings: Settings, profile: BotProfile | None = None
) -> None:
    # Неудачные вызовы только пишутся в лог: бот должен запуститься и без них.
    await apply(bot, settings, profile or BotProfile())


async def setup_menu_button(
    bot: Bot, settings: Settings, text: str = MENU_BUTTON_TEXT
) -> None:
    """Кнопка слева от поля ввода: мини-приложение при HTTPS-адресе, иначе список команд."""
    await apply_menu_button(bot, settings, text)
