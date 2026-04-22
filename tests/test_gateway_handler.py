import asyncio

import pytest

from hermes.gateway.base import GatewayMessage
from hermes.gateway.handler import _CHANNEL_HISTORY, make_handler, reset_history


@pytest.fixture(autouse=True)
def _clean_state():
    reset_history()
    yield
    reset_history()


def test_handler_routes_message_through_fake_provider(monkeypatch):
    monkeypatch.setenv("HERMES_MODEL_PROVIDER", "fake")
    from hermes.config import settings as s
    s.get_settings.cache_clear()

    handler = make_handler()
    reply = asyncio.run(handler(GatewayMessage(channel="c1", author="u1", text="hi there")))
    assert reply and "hi there" in reply


def test_handler_records_channel_history(monkeypatch):
    monkeypatch.setenv("HERMES_MODEL_PROVIDER", "fake")
    from hermes.config import settings as s
    s.get_settings.cache_clear()

    handler = make_handler()

    async def two_turns():
        await handler(GatewayMessage(channel="c2", author="u", text="first"))
        await handler(GatewayMessage(channel="c2", author="u", text="second"))

    asyncio.run(two_turns())
    hist = list(_CHANNEL_HISTORY["c2"])
    # two user turns + two assistant turns
    roles = [r for r, _ in hist]
    assert roles.count("user") == 2
    assert roles.count("assistant") == 2


def test_reset_history_per_channel(monkeypatch):
    monkeypatch.setenv("HERMES_MODEL_PROVIDER", "fake")
    from hermes.config import settings as s
    s.get_settings.cache_clear()

    handler = make_handler()
    asyncio.run(handler(GatewayMessage(channel="a", author="u", text="x")))
    asyncio.run(handler(GatewayMessage(channel="b", author="u", text="y")))
    assert "a" in _CHANNEL_HISTORY and "b" in _CHANNEL_HISTORY
    reset_history("a")
    assert "a" not in _CHANNEL_HISTORY
    assert "b" in _CHANNEL_HISTORY


def test_handler_returns_provider_error_when_provider_missing(monkeypatch):
    # Make load() blow up by pointing to an unknown provider name.
    monkeypatch.setenv("HERMES_MODEL_PROVIDER", "fake")
    from hermes.config import settings as s
    s.get_settings.cache_clear()

    handler = make_handler(provider="does_not_exist")
    reply = asyncio.run(handler(GatewayMessage(channel="c", author="u", text="x")))
    assert reply.startswith("⚠️ provider error")
