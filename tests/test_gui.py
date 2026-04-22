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
