"""Guards that the Settings model stays consistent with the rest of the package."""
from __future__ import annotations

import typing

from hermes.config.settings import Settings
from hermes.providers import available as providers_available


def _allowed_providers() -> set[str]:
    field = Settings.model_fields["model_provider"]
    return set(typing.get_args(field.annotation))


def test_settings_provider_literal_matches_registry():
    """Every provider registered in hermes.providers._BUILTIN must be valid in Settings."""
    assert _allowed_providers() == set(providers_available()), (
        "Settings.model_provider Literal drifted from hermes.providers._BUILTIN. "
        "Add the new provider name to the Literal in hermes/config/settings.py."
    )


def test_settings_accepts_each_registered_provider(monkeypatch):
    """`HERMES_MODEL_PROVIDER=<name>` must always parse cleanly for any registered provider."""
    for name in providers_available():
        monkeypatch.setenv("HERMES_MODEL_PROVIDER", name)
        from hermes.config import settings as mod
        mod.get_settings.cache_clear()
        s = Settings()
        assert s.model_provider == name


def test_custom_provider_fields_are_optional():
    """Custom-provider settings should default to None so non-custom users aren't forced to set them."""
    s = Settings()
    assert s.custom_api_key is None
    assert s.custom_base_url is None
    assert s.custom_model is None
