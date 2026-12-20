from unittest.mock import AsyncMock

from aiogram.types import Update
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from tg_assistant.middlewares import TracingMiddleware

from .conftest import update_from


def make_tracer():
    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    return provider, exporter, provider.get_tracer("test")


async def test_update_span_wraps_handler_spans():
    provider, exporter, tracer = make_tracer()
    update = update_from(100, "привет")

    async def handler(event, data):
        with tracer.start_as_current_span("db.query"):
            return "ok"

    result = await TracingMiddleware(tracer)(handler, update, {})
    provider.shutdown()

    assert result == "ok"
    spans = {span.name: span for span in exporter.get_finished_spans()}
    update_span = spans["telegram.update message"]
    assert spans["db.query"].parent.span_id == update_span.context.span_id
    assert update_span.attributes["telegram.update_id"] == 1
    assert update_span.attributes["telegram.update_type"] == "message"


async def test_update_without_known_type_still_traced():
    provider, exporter, tracer = make_tracer()
    handler = AsyncMock(return_value="ok")

    result = await TracingMiddleware(tracer)(handler, Update(update_id=5), {})
    provider.shutdown()

    assert result == "ok"
    (span,) = exporter.get_finished_spans()
    assert span.name == "telegram.update unknown"
    assert span.attributes["telegram.update_id"] == 5
