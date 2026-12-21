import pytest
from pydantic import ValidationError

from tg_assistant.config import Settings


def make(monkeypatch, **env):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "x")
    for key, value in env.items():
        monkeypatch.setenv(key, value)
    return Settings(_env_file=None)


def test_allowed_ids_parsed_from_comma_list(monkeypatch):
    assert make(monkeypatch, ALLOWED_USER_IDS=" 1, 22 ,").allowed_user_ids == {1, 22}


def test_allowed_ids_empty_by_default(monkeypatch):
    assert make(monkeypatch).allowed_user_ids == frozenset()


def test_moderator_ids_grant_team_access_only(monkeypatch):
    settings = make(monkeypatch, ALLOWED_USER_IDS="1", MODERATOR_USER_IDS="3, 4")
    settings.approved_user_ids.add(5)
    assert settings.moderator_ids == {1, 3, 4}
    assert settings.has_access(3) and 3 not in settings.approver_ids
    assert settings.has_access(5) and 5 not in settings.moderator_ids


def test_invalid_timezone_rejected(monkeypatch):
    with pytest.raises(ValidationError):
        make(monkeypatch, DEFAULT_TIMEZONE="Mars/Olympus")


def test_port_from_hosting_env(monkeypatch):
    monkeypatch.delenv("WEB_PORT", raising=False)
    assert make(monkeypatch, PORT="9000").web_port == 9000


def test_web_port_wins_over_port(monkeypatch):
    assert make(monkeypatch, PORT="9000", WEB_PORT="8081").web_port == 8081


def test_railway_domain_becomes_web_app_url(monkeypatch):
    monkeypatch.delenv("WEB_APP_URL", raising=False)
    settings = make(monkeypatch, RAILWAY_PUBLIC_DOMAIN="bot.up.railway.app")
    assert settings.web_app_url == "https://bot.up.railway.app"
    assert settings.mini_app_enabled


def test_explicit_web_app_url_wins_over_railway(monkeypatch):
    settings = make(
        monkeypatch, RAILWAY_PUBLIC_DOMAIN="bot.up.railway.app", WEB_APP_URL="https://my.example"
    )
    assert settings.web_app_url == "https://my.example"


def test_bot_token_alias_and_research_switch(monkeypatch):
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    monkeypatch.setenv("BOT_TOKEN", "1:from-alias")
    monkeypatch.setenv("API_ID", "42")
    monkeypatch.setenv("API_HASH", "hash")
    monkeypatch.setenv("TELEGRAM_SESSION", "string-session")
    settings = Settings(_env_file=None)
    assert settings.telegram_bot_token.get_secret_value() == "1:from-alias"
    assert settings.telegram_api_id == 42
    assert settings.research_enabled


def test_web_tunnel_mode(monkeypatch):
    assert make(monkeypatch).web_tunnel == "auto"
    assert make(monkeypatch, WEB_TUNNEL=" ON ").web_tunnel == "on"
    with pytest.raises(ValidationError):
        make(monkeypatch, WEB_TUNNEL="maybe")


def test_blank_research_secrets_keep_search_off(monkeypatch):
    settings = make(monkeypatch, API_ID="", API_HASH="", TELEGRAM_SESSION="")
    assert settings.telegram_api_id is None
    assert settings.telegram_api_hash is None
    assert not settings.research_enabled


def test_star_opens_access_to_everyone(monkeypatch):
    settings = make(
        monkeypatch,
        ALLOWED_USER_IDS="*",
        ADMIN_IDS="",
        MODERATOR_USER_IDS="",
    )
    assert settings.open_access and settings.has_access(123)
    assert not settings.has_access(None)
    assert 123 not in settings.moderator_ids


def test_whitelist_still_restricts(monkeypatch):
    settings = make(monkeypatch, ALLOWED_USER_IDS="1")
    assert settings.has_access(1) and not settings.has_access(2)


def test_cloud_run_runs_web_only_without_bot_token(monkeypatch):
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    monkeypatch.delenv("BOT_TOKEN", raising=False)
    monkeypatch.setenv("K_SERVICE", "tg-assistant")
    settings = Settings(_env_file=None)
    assert settings.web_only_mode
    assert settings.telegram_bot_token.get_secret_value() == ""


def test_bot_mode_by_default(monkeypatch):
    monkeypatch.delenv("K_SERVICE", raising=False)
    monkeypatch.delenv("WEB_ONLY", raising=False)
    assert not make(monkeypatch).web_only_mode
