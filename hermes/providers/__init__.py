"""LLM provider registry. Optional SDKs are lazy-loaded per adapter."""
from __future__ import annotations

from typing import TYPE_CHECKING

from hermes.providers.base import Provider, ProviderError, ProviderInfo

if TYPE_CHECKING:  # pragma: no cover
    pass


_BUILTIN: dict[str, str] = {
    "fake": "hermes.providers.fake:FakeProvider",
    "anthropic": "hermes.providers.anthropic:AnthropicProvider",
    "openai": "hermes.providers.openai:OpenAIProvider",
    "openrouter": "hermes.providers.openrouter:OpenRouterProvider",
    "gemini": "hermes.providers.gemini:GeminiProvider",
    "nvidia_nim": "hermes.providers.nvidia_nim:NvidiaNIMProvider",
    "huggingface": "hermes.providers.huggingface:HuggingFaceProvider",
    "custom": "hermes.providers.custom:CustomOpenAIProvider",
}


def available() -> list[str]:
    return sorted(_BUILTIN)


def load(name: str, **kwargs) -> Provider:
    if name not in _BUILTIN:
        raise ProviderError(f"unknown provider: {name}. Available: {available()}")
    module_path, _, cls_name = _BUILTIN[name].partition(":")
    from importlib import import_module

    mod = import_module(module_path)
    cls = getattr(mod, cls_name)
    return cls(**kwargs)


__all__ = ["Provider", "ProviderError", "ProviderInfo", "available", "load"]
