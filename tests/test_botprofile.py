import pytest
from aiogram.methods import (
    SetChatMenuButton,
    SetMyCommands,
    SetMyDescription,
    SetMyName,
    SetMySettings,
    SetMyShortDescription,
)
from aiogram.types import MenuButtonWebApp

from tg_assistant import botprofile
from tg_assistant.config import Settings
from tg_assistant.db import AppState
from tg_assistant.texts import COMMAND_SPECS, DESCRIPTION_RU, SHORT_RU

from .conftest import sent_methods


def _settings(monkeypatch, **env) -> Settings:
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "42:TEST")
    for key, value in env.items():
        monkeypatch.setenv(key, value)
    return Settings(_env_file=None)


def test_default_profile_repeats_the_texts():
    profile = botprofile.BotProfile()
    assert profile.description_ru == DESCRIPTION_RU and profile.short_ru == SHORT_RU
    assert profile.commands_private == COMMAND_SPECS
    names = [name for name, _ in profile.commands_group]
    assert "note" in names and "web" not in names


def test_parse_commands_takes_slash_and_any_dash():
    commands = botprofile.parse_commands("note — Новая заметка\n/remind - Напоминание\n\n")

    assert commands == (("note", "Новая заметка"), ("remind", "Напоминание"))


def test_parse_commands_rejects_what_telegram_would_not_take():
    with pytest.raises(ValueError):
        botprofile.parse_commands("просто текст")
    with pytest.raises(ValueError):
        botprofile.parse_commands("big name — Описание")
    with pytest.raises(ValueError):
        botprofile.parse_commands("note — первая\nnote — вторая")
    with pytest.raises(ValueError):
        botprofile.parse_commands(f"note — {'я' * (botprofile.MAX_COMMAND_DESCRIPTION + 1)}")


def test_from_form_checks_limits_and_types():
    with pytest.raises(ValueError):
        botprofile.from_form({"short_ru": "я" * (botprofile.MAX_SHORT + 1)})
    with pytest.raises(ValueError):
        botprofile.from_form({"name": 42})
    with pytest.raises(ValueError):
        botprofile.from_form({"topics": "да"})

    profile = botprofile.from_form({"name": "  Ассистент ", "topics": False}, base=None)
    assert profile.name == "Ассистент" and profile.topics is False
    # Остальное осталось прежним.
    assert profile.description_ru == DESCRIPTION_RU


async def test_profile_survives_a_roundtrip_through_the_database(session):
    profile = botprofile.BotProfile(
        name="Ассистент",
        menu_text="Открыть",
        commands_group=(("note", "Заметка"),),
        inline=False,
    )
    await botprofile.save(session, profile)
    await session.commit()

    loaded = await botprofile.load(session)
    assert loaded == profile


async def test_broken_profile_in_database_falls_back_to_defaults(session):
    session.add(AppState(key=botprofile.PROFILE_KEY, value="не json"))
    await session.commit()

    loaded = await botprofile.load(session)
    assert loaded.name == "" and loaded.commands_private == COMMAND_SPECS


async def test_apply_sets_the_whole_profile(bot, monkeypatch):
    settings = _settings(monkeypatch, WEB_APP_URL="https://bot.example.com")
    profile = botprofile.BotProfile(name="Ассистент", menu_text="Открыть", topics=False)

    assert await botprofile.apply(bot, settings, profile) == []

    assert sent_methods(bot, SetMyName)[0].name == "Ассистент"
    descriptions = sent_methods(bot, SetMyDescription)
    assert descriptions[0].description == DESCRIPTION_RU and not descriptions[0].language_code
    assert descriptions[1].language_code == "en"
    assert len(sent_methods(bot, SetMyShortDescription)) == 2
    assert len(sent_methods(bot, SetMyCommands)) == 3
    (menu,) = sent_methods(bot, SetChatMenuButton)
    assert isinstance(menu.menu_button, MenuButtonWebApp)
    assert menu.menu_button.web_app.url == "https://bot.example.com"
    (modes,) = sent_methods(bot, SetMySettings)
    assert modes.has_topics_enabled is False
    assert modes.allows_users_to_create_topics is False


async def test_menu_button_is_the_command_list_without_https(bot, monkeypatch):
    settings = _settings(monkeypatch, WEB_APP_URL="http://localhost:8080")

    await botprofile.apply(bot, settings, botprofile.BotProfile())

    (menu,) = sent_methods(bot, SetChatMenuButton)
    assert not isinstance(menu.menu_button, MenuButtonWebApp)
