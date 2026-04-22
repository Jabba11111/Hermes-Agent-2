"""Thin shim over `hermes.providers` for backwards-compat imports inside the agent.

We resolve `Provider` and `load` lazily to avoid a circular import: `hermes.providers`
already needs `hermes.agent.messages`, and importing `hermes.agent` eagerly would close
the loop before `hermes.providers.__init__` has finished binding its public names.
"""
from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:  # pragma: no cover
    from hermes.providers.base import Provider  # noqa: F401


def load_provider(name: str, **kwargs):
    from hermes.providers import load

    return load(name, **kwargs)


def __getattr__(attr: str):
    if attr == "Provider":
        from hermes.providers.base import Provider as _Provider

        return _Provider
    if attr == "load":
        from hermes.providers import load as _load

        return _load
    raise AttributeError(attr)


__all__ = ["Provider", "load_provider"]
