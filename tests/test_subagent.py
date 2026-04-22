import time

from hermes.subagent.spawn import _REGISTRY, clear_finished, serialised, spawn


def _wait_done(handle, timeout: float = 15.0) -> None:
    deadline = time.time() + timeout
    while handle.process.is_alive() and time.time() < deadline:
        time.sleep(0.05)


def setup_function() -> None:
    _REGISTRY.clear()


def test_root_depth_is_zero():
    h = spawn("call: clock", name="root-task")
    _wait_done(h)
    assert h.depth == 0
    assert h.parent_id is None
    assert h.id in _REGISTRY


def test_child_inherits_parent_depth():
    parent = spawn("call: clock", name="parent")
    child = spawn("call: clock", name="child", parent_id=parent.id)
    _wait_done(parent)
    _wait_done(child)
    assert child.parent_id == parent.id
    assert child.depth == 1
    assert parent.children == [child.id]


def test_serialised_contains_root_and_child_in_order():
    parent = spawn("call: clock")
    child = spawn("call: clock", parent_id=parent.id)
    _wait_done(parent)
    _wait_done(child)
    flat = serialised()
    ids = [n["id"] for n in flat]
    # parent must come before child in the depth-first walk
    assert ids.index(parent.id) < ids.index(child.id)
    depths = {n["id"]: n["depth"] for n in flat}
    assert depths[parent.id] == 0
    assert depths[child.id] == 1


def test_clear_finished_removes_entries():
    h = spawn("call: clock")
    _wait_done(h)
    removed = clear_finished()
    assert removed >= 1
    assert h.id not in _REGISTRY
