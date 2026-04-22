"""Gateway registry. Real adapters live in separate modules and are imported lazily."""
from __future__ import annotations

from importlib import import_module

from hermes.gateway.base import Gateway, GatewayError

_PATHS: dict[str, str] = {
    "telegram": "hermes.gateway.telegram:TelegramGateway",
    "discord": "hermes.gateway.discord:DiscordGateway",
    "slack": "hermes.gateway.slack:SlackGateway",
    "whatsapp": "hermes.gateway.whatsapp:WhatsAppGateway",
    "signal": "hermes.gateway.signal:SignalGateway",
}

_overrides: dict[str, Gateway] = {}


def available() -> list[str]:
    return sorted(set(_PATHS) | set(_overrides))


def get(name: str, **kwargs) -> Gateway:
    if name in _overrides:
        return _overrides[name]
    if name not in _PATHS:
        raise GatewayError(f"unknown gateway: {name}")
    mod_path, _, cls_name = _PATHS[name].partition(":")
    return getattr(import_module(mod_path), cls_name)(**kwargs)


def register(name: str, instance: Gateway) -> None:
    _overrides[name] = instance
