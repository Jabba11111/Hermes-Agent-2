"""Guards that the Settings model stays consistent with the rest of the package."""
from __future__ import annotations

import logging

from hermes.config.settings import Settings
from hermes.providers import available as providers_available


def test_settings_accepts_each_registered_provider(monkeypatch):
    """Every provider registered in hermes.providers._BUILTIN must parse cleanly."""
    for name in providers_available():
        monkeypatch.setenv("HERMES_MODEL_PROVIDER", name)
        from hermes.config import settings as mod
        mod.get_settings.cache_clear()
        s = Settings()
        assert s.model_provider == name, f"provider {name!r} round-trip failed"


def test_settings_falls_back_on_unknown_provider(monkeypatch, caplog):
    """An unknown provider name must not crash; it should fall back to fake with a warning."""
    monkeypatch.setenv("HERMES_MODEL_PROVIDER", "definitely-not-a-real-provider")
    from hermes.config import settings as mod
    mod.get_settings.cache_clear()
    with caplog.at_level(logging.WARNING, logger="hermes.config"):
        s = Settings()
    assert s.model_provider == "fake"
    assert any("unknown HERMES_MODEL_PROVIDER" in r.message for r in caplog.records)


def test_settings_falls_back_on_empty_provider(monkeypatch):
    """An empty/whitespace-only provider env var must fall back, not error."""
    monkeypatch.setenv("HERMES_MODEL_PROVIDER", "   ")
    from hermes.config import settings as mod
    mod.get_settings.cache_clear()
    assert Settings().model_provider == "fake"


def test_custom_provider_fields_are_optional():
    """Custom-provider settings should default to None so non-custom users aren't forced to set them."""
    s = Settings()
    assert s.custom_api_key is None
    assert s.custom_base_url is None
    assert s.custom_model is None
