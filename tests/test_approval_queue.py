import asyncio

from hermes.agent.approval import ApprovalQueue
from hermes.agent.messages import ToolCall


def test_request_resolved_approve():
    q = ApprovalQueue()

    async def scenario():
        async def consumer():
            await asyncio.sleep(0.05)
            pending = q.list()
            assert pending and pending[0]["name"] == "fs_write"
            assert q.resolve(pending[0]["id"], True)

        result, _ = await asyncio.gather(
            q.request(ToolCall(id="t1", name="fs_write", arguments={"path": "x"}), timeout=2.0),
            consumer(),
        )
        return result

    assert asyncio.run(scenario()) is True
    assert q.list() == []


def test_request_resolved_deny():
    q = ApprovalQueue()

    async def scenario():
        async def consumer():
            await asyncio.sleep(0.05)
            for item in q.list():
                q.resolve(item["id"], False)

        result, _ = await asyncio.gather(
            q.request(ToolCall(id="t2", name="powershell", arguments={"command": "ls"}), timeout=2.0),
            consumer(),
        )
        return result

    assert asyncio.run(scenario()) is False


def test_request_times_out():
    q = ApprovalQueue()
    result = asyncio.run(
        q.request(ToolCall(id="t3", name="powershell", arguments={}), timeout=0.05)
    )
    assert result is False
    assert q.list() == []


def test_singleton_get_returns_same_instance():
    a = ApprovalQueue.get()
    b = ApprovalQueue.get()
    assert a is b
