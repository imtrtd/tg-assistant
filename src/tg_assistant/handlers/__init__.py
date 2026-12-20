from aiogram import Router

from . import (
    access_requests,
    archive,
    business,
    capture,
    common,
    extras,
    mention,
    notes,
    reminders,
    research,
    restart,
    topics,
    web,
    wipe,
)
from .common import BOT_COMMANDS
from .errors import on_error

__all__ = ["BOT_COMMANDS", "build_router", "on_error"]


def build_router() -> Router:
    router = Router()
    # До common: /start inline перехватывается раньше обычного /start.
    router.include_router(access_requests.create_router())
    router.include_router(mention.create_router())
    router.include_router(common.create_router())
    router.include_router(notes.create_router())
    router.include_router(reminders.create_router())
    router.include_router(web.create_router())
    router.include_router(extras.create_router())
    router.include_router(restart.create_router())
    router.include_router(archive.create_router())
    router.include_router(business.create_router())
    router.include_router(topics.create_router())
    router.include_router(research.create_router())
    router.include_router(wipe.create_router())
    router.include_router(restart.create_router())
    # Последним: ловит всё, что не разобрали обработчики выше.
    router.include_router(capture.create_router())
    return router
