"""Thin shim over `hermes.providers` for backwards-compat imports inside the agent."""
from __future__ import annotations

from hermes.providers import Provider, load

FakeProvider = None  # re-exported lazily for tests that still import it


def load_provider(name: str, **kwargs) -> Provider:
    return load(name, **kwargs)


__all__ = ["Provider", "load_provider"]
