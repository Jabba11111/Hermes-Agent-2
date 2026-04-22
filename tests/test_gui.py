from fastapi.testclient import TestClient

from hermes.gui import create_app


def test_index_serves_html():
    client = TestClient(create_app())
    r = client.get("/")
    assert r.status_code == 200
    assert "Hermes" in r.text


def test_config_shape():
    client = TestClient(create_app())
    r = client.get("/api/config")
    assert r.status_code == 200
    body = r.json()
    assert "model_provider" in body
    assert "has_anthropic_key" in body


def test_providers_listed():
    client = TestClient(create_app())
    r = client.get("/api/providers")
    assert r.status_code == 200
    assert "gemini" in r.json()["providers"]
    assert "custom" in r.json()["providers"]


def test_backends_listed():
    client = TestClient(create_app())
    r = client.get("/api/backends")
    body = r.json()
    assert "cubesandbox" in body["backends"]


def test_chat_uses_fake_provider():
    client = TestClient(create_app())
    r = client.post("/api/chat", json={"prompt": "ping", "provider": "fake"})
    assert r.status_code == 200
    assert "ping" in r.json()["reply"]


def test_skills_extended_returns_list():
    client = TestClient(create_app())
    r = client.get("/api/skills/extended")
    assert r.status_code == 200
    assert "skills" in r.json()


def test_mcp_add_toggle_delete_roundtrip():
    client = TestClient(create_app())
    r = client.post("/api/mcp", json={"name": "fs", "cmd": "npx @mcp/fs"})
    assert r.status_code == 200
    assert (client.get("/api/mcp").json()["clients"][0]["status"]) == "off"
    assert client.post("/api/mcp/fs/toggle").json()["status"] == "ok"
    assert client.post("/api/mcp/fs/delete").status_code == 200
    assert client.get("/api/mcp").json()["clients"] == []


def test_approvals_list_empty():
    client = TestClient(create_app())
    r = client.get("/api/approvals")
    assert r.status_code == 200
    assert r.json() == {"pending": []}


def test_memory_search_includes_tools():
    client = TestClient(create_app())
    r = client.post("/api/memory/search", json={"query": "clock"})
    assert r.status_code == 200
    tags = {item["tag"] for item in r.json()["results"]}
    assert "tool" in tags  # the built-in `clock` tool


def test_cli_lines_starts_empty():
    client = TestClient(create_app())
    r = client.get("/api/cli/lines")
    assert r.status_code == 200
    assert r.json() == {"lines": []}


def test_agent_run_sse_stream_yields_done():
    client = TestClient(create_app())
    with client.stream("POST", "/api/agent/run",
                       json={"prompt": "ping", "provider": "fake"}) as r:
        assert r.status_code == 200
        body = b"".join(chunk for chunk in r.iter_bytes()).decode()
    assert "[DONE]" in body
    # at least one event should arrive before [DONE]
    assert body.count("data:") >= 2


def test_skill_create_read_delete_roundtrip():
    client = TestClient(create_app())
    # create
    r = client.post("/api/skills", json={"name": "Windows Troubleshooter", "body": "Check event viewer first."})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["name"] == "windows-troubleshooter"
    assert body["bytes"] > 0

    # read back
    r = client.get("/api/skills/windows-troubleshooter")
    assert r.status_code == 200
    assert "Check event viewer" in r.json()["body"]

    # list shows it
    names = [s["name"] for s in client.get("/api/skills/extended").json()["skills"]]
    assert "windows-troubleshooter" in names

    # delete
    r = client.delete("/api/skills/windows-troubleshooter")
    assert r.status_code == 200
    assert client.get("/api/skills/windows-troubleshooter").status_code == 404


def test_skill_create_rejects_empty_name():
    client = TestClient(create_app())
    r = client.post("/api/skills", json={"name": "!!!", "body": "x"})
    assert r.status_code == 400


def test_skill_create_preserves_user_frontmatter():
    client = TestClient(create_app())
    supplied = "---\nname: custom\ntriggers: [a]\n---\n# body"
    r = client.post("/api/skills", json={"name": "custom", "body": supplied})
    assert r.status_code == 200
    r = client.get("/api/skills/custom")
    assert r.status_code == 200
    # Body returned without the frontmatter section (strip_frontmatter happens in the loader)
    assert "# body" in r.json()["body"]
