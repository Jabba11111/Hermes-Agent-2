import asyncio

import pytest

from hermes.agent.messages import Message, Role, ToolCall
from hermes.providers import available, load
from hermes.providers.base import (
    ProviderError,
    messages_to_openai,
    openai_tool_schemas,
    parse_openai_response,
)


def test_registry_lists_expected():
    names = set(available())
    assert {"fake", "anthropic", "openai", "openrouter", "gemini", "nvidia_nim", "huggingface", "custom"} <= names


def test_fake_provider_roundtrip():
    p = load("fake")
    out = asyncio.run(p.complete([Message(role=Role.user, content="hi")]))
    assert "hi" in out.content


def test_anthropic_requires_key(monkeypatch):
    monkeypatch.delenv("HERMES_ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    with pytest.raises(ProviderError):
        load("anthropic")


def test_custom_requires_base_url(monkeypatch):
    monkeypatch.delenv("HERMES_CUSTOM_BASE_URL", raising=False)
    with pytest.raises(ProviderError):
        load("custom")


def test_openai_message_conversion_includes_tool_calls():
    msgs = [
        Message(role=Role.user, content="hi"),
        Message(
            role=Role.assistant,
            content="",
            tool_calls=[ToolCall(id="c1", name="clock", arguments={})],
        ),
    ]
    converted = messages_to_openai(msgs)
    assert converted[1]["tool_calls"][0]["function"]["name"] == "clock"


def test_openai_tool_schemas_wraps_as_function():
    wrapped = openai_tool_schemas([{"name": "t", "description": "d", "input_schema": {}}])
    assert wrapped[0]["type"] == "function"
    assert wrapped[0]["function"]["name"] == "t"


def test_openai_response_parse_populates_tool_calls():
    choice = {
        "message": {
            "content": "",
            "tool_calls": [
                {"id": "c1", "function": {"name": "clock", "arguments": "{}"}}
            ],
        }
    }
    msg = parse_openai_response(choice)
    assert msg.tool_calls[0].name == "clock"


def test_fake_stream_complete_yields_deltas_and_final():
    p = load("fake")

    async def collect():
        deltas, final = [], None
        async for ev in p.stream_complete(
            [Message(role=Role.user, content="hello world test")], tools=None
        ):
            if ev["kind"] == "delta":
                deltas.append(ev["text"])
            elif ev["kind"] == "final":
                final = ev["message"]
        return deltas, final

    deltas, final = asyncio.run(collect())
    assert deltas, "expected at least one delta event"
    assert final is not None and "hello" in final.content


def test_raise_api_error_extracts_message():
    import httpx

    from hermes.providers.base import ProviderError, raise_api_error
    # Simulate the exact Google Gemini 404 shape the user hit
    r = httpx.Response(
        400,
        request=httpx.Request("POST", "https://api.example.com/x"),
        json={"error": {"code": 400, "message": "models/gemini-3.1-flash-lite is not found",
                         "status": "INVALID_ARGUMENT"}},
    )
    try:
        raise_api_error(r, "gemini")
    except ProviderError as e:
        assert "gemini-3.1-flash-lite is not found" in str(e)
        assert "gemini API 400" in str(e)
        return
    raise AssertionError("expected ProviderError")


def test_raise_api_error_passes_on_success():
    import httpx

    from hermes.providers.base import raise_api_error
    r = httpx.Response(200, content=b"{}")
    # must not raise
    raise_api_error(r, "gemini")


def test_gemini_stream_complete_is_a_method_on_the_class():
    """Regression: stream_complete was accidentally nested inside _parse_gemini."""
    from hermes.providers.gemini import GeminiProvider
    assert callable(GeminiProvider.__dict__.get("stream_complete"))
