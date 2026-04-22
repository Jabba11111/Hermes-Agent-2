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
        asyncio.run(raise_api_error(r, "gemini"))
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
    asyncio.run(raise_api_error(r, "gemini"))


def test_raise_api_error_handles_streaming_response():
    """Regression: a streaming httpx response whose body hasn't been read yet
    must not crash with ResponseNotRead when we try to surface its error body.
    """
    import httpx
    from httpx import MockTransport

    from hermes.providers.base import ProviderError, raise_api_error

    def handler(request):
        return httpx.Response(
            400,
            json={"error": {"message": "model gemini-3.1-flash-lite-preview not found"}},
        )

    async def go():
        async with (
            httpx.AsyncClient(transport=MockTransport(handler)) as client,
            client.stream("POST", "https://api.example.com/x", json={}) as r,
        ):
            await raise_api_error(r, "gemini")

    try:
        asyncio.run(go())
    except ProviderError as e:
        assert "gemini-3.1-flash-lite-preview not found" in str(e)
        return
    raise AssertionError("expected ProviderError")


def test_gemini_stream_complete_is_a_method_on_the_class():
    """Regression: stream_complete was accidentally nested inside _parse_gemini."""
    from hermes.providers.gemini import GeminiProvider
    assert callable(GeminiProvider.__dict__.get("stream_complete"))


def test_gemini_tool_result_uses_tool_name_not_call_id(monkeypatch):
    """functionResponse.name must be the tool name, not our internal call_id."""
    monkeypatch.setenv("HERMES_GEMINI_API_KEY", "x")
    from hermes.providers.gemini import GeminiProvider
    p = GeminiProvider(model="gemini-2.0-flash")
    history = [
        Message(role=Role.user, content="what's the weather?"),
        Message(
            role=Role.assistant,
            content="",
            tool_calls=[ToolCall(id="gem-0", name="web_search", arguments={"q": "paris"})],
        ),
        Message(
            role=Role.tool,
            tool_results=[{"call_id": "gem-0", "content": "sunny", "is_error": False}],
        ),
    ]
    # Pydantic ToolResult; build via model
    from hermes.agent.messages import ToolResult
    history[-1].tool_results = [ToolResult(call_id="gem-0", content="sunny")]
    _, contents = p._contents(history)
    # Find the functionResponse part
    fr_parts = []
    for c in contents:
        for part in c["parts"]:
            if "functionResponse" in part:
                fr_parts.append(part["functionResponse"])
    assert fr_parts, "no functionResponse emitted"
    assert fr_parts[0]["name"] == "web_search"
    # And the earlier functionCall still uses the tool name
    fc_names = [part["functionCall"]["name"] for c in contents for part in c["parts"] if "functionCall" in part]
    assert fc_names == ["web_search"]


def test_gemini_captures_thought_signature_on_parse():
    """Parser must capture thoughtSignature so we can echo it back next turn."""
    from hermes.providers.gemini import _parse_gemini
    data = {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {
                            "thoughtSignature": "abc123signature",
                            "functionCall": {"name": "web_search", "args": {"q": "paris"}},
                        }
                    ]
                }
            }
        ]
    }
    msg = _parse_gemini(data)
    assert msg.tool_calls[0].metadata["thought_signature"] == "abc123signature"


def test_gemini_echoes_thought_signature_on_serialise(monkeypatch):
    """Serialiser must include thoughtSignature on functionCall parts so the
    model's next turn doesn't 400 with 'missing thought_signature'.
    """
    monkeypatch.setenv("HERMES_GEMINI_API_KEY", "x")
    from hermes.providers.gemini import GeminiProvider
    p = GeminiProvider(model="gemini-3.1-flash-lite-preview")
    history = [
        Message(role=Role.user, content="search it"),
        Message(
            role=Role.assistant,
            content="",
            tool_calls=[
                ToolCall(
                    id="gem-0",
                    name="web_search",
                    arguments={"q": "paris"},
                    metadata={"thought_signature": "abc123signature"},
                )
            ],
        ),
    ]
    _, contents = p._contents(history)
    # Find the part with the functionCall
    fc_part = None
    for c in contents:
        for part in c["parts"]:
            if "functionCall" in part:
                fc_part = part
                break
    assert fc_part is not None
    assert fc_part["thoughtSignature"] == "abc123signature"
    assert fc_part["functionCall"]["name"] == "web_search"


def test_gemini_omits_signature_when_absent(monkeypatch):
    """When there's no signature (e.g. non-thinking model) don't emit a null one."""
    monkeypatch.setenv("HERMES_GEMINI_API_KEY", "x")
    from hermes.providers.gemini import GeminiProvider
    p = GeminiProvider(model="gemini-2.0-flash")
    history = [
        Message(
            role=Role.assistant,
            content="",
            tool_calls=[ToolCall(id="gem-0", name="web_search", arguments={})],
        )
    ]
    _, contents = p._contents(history)
    for c in contents:
        for part in c["parts"]:
            if "functionCall" in part:
                assert "thoughtSignature" not in part
