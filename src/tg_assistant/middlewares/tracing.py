"""Спан OpenTelemetry на апдейт Telegram.

Спаны БД и исходящих HTTP-запросов становятся его детьми: в трейсе видно, что именно
обработало сообщение или нажатие кнопки.
"""

from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, Update
from aiogram.types.update import UpdateTypeLookupError
from opentelemetry import trace
from opentelemetry.trace import Tracer


class TracingMiddleware(BaseMiddleware):
    """Открывает спан на каждый апдейт Telegram."""

    def __init__(self, tracer: Tracer | None = None) -> None:
        self.tracer = tracer or trace.get_tracer("tg_assistant.bot")

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        update_type = "unknown"
        attributes: dict[str, int | str] = {}
        if isinstance(event, Update):
            attributes["telegram.update_id"] = event.update_id
            try:
                update_type = event.event_type
            except UpdateTypeLookupError:
                pass
        attributes["telegram.update_type"] = update_type
        with self.tracer.start_as_current_span(
            f"telegram.update {update_type}", attributes=attributes
        ):
            return await handler(event, data)
