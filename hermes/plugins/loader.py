"""Entry-point based plugin loader. Any installed package exposing the
`hermes.plugins` entry point group is imported at startup and may register
tools, skills, or gateways via the usual Hermes APIs.
"""
from __future__ import annotations

from importlib import metadata


def discover() -> list[str]:
    eps = metadata.entry_points(group="hermes.plugins")
    return [ep.name for ep in eps]


def load_entry_points() -> None:
    for ep in metadata.entry_points(group="hermes.plugins"):
        try:
            plugin = ep.load()
        except Exception as e:  # pragma: no cover — defensive
            print(f"hermes: failed to load plugin {ep.name}: {e}")
            continue
        if callable(plugin):
            plugin()
