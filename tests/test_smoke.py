import asyncio

from hermes import __version__
from hermes.agent import Agent
from hermes.memory import open_store
from hermes.skills import load_all
from hermes.tools import registry


def test_version():
    assert __version__.startswith("0.1")


def test_tool_registry_has_builtins():
    names = set(registry.names())
    assert {"clock", "fs_read", "fs_write", "http_get", "powershell"} <= names


def test_memory_roundtrip():
    with open_store() as s:
        sid = s.start_session("t")
        s.append(sid, "user", "hello world")
        s.append(sid, "assistant", "hi there")
        hits = s.search("hello")
        assert any("hello" in row[2].lower() for row in hits)


def test_skills_empty_initially():
    reg = load_all()
    assert reg.names() == []


def test_agent_fake_provider():
    agent = Agent()
    result = asyncio.run(agent.run("ping"))
    assert "ping" in result.final.content


def test_agent_tool_call_path():
    agent = Agent()
    result = asyncio.run(agent.run("call: clock"))
    # Provider triggers a tool; loop should have produced a tool result.
    roles = [m.role.value for m in result.transcript]
    assert "tool" in roles
