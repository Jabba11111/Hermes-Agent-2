"""Bring-your-own OpenAI-compatible endpoint.

Use this for Xiaomi MiMo, z.ai/GLM, Kimi/Moonshot, MiniMax, vLLM/TGI,
llama.cpp's server, LM Studio, Ollama's OpenAI endpoint, Nous Portal, or any
self-hosted model. Configure via GUI (Settings → Custom endpoint) or env:

    HERMES_CUSTOM_BASE_URL=http://localhost:8000/v1
    HERMES_CUSTOM_API_KEY=sk-...
    HERMES_CUSTOM_MODEL=my-model-id
"""
from __future__ import annotations

import os

from hermes.providers._openai_compat import OpenAICompatible
from hermes.providers.base import ProviderError


class CustomOpenAIProvider(OpenAICompatible):
    provider_name = "custom"
    api_key_env = "CUSTOM_API_KEY"
    default_model = "custom"

    def __init__(
        self,
        model: str | None = None,
        api_key: str | None = None,
        base_url: str | None = None,
    ) -> None:
        resolved_base = base_url or os.environ.get("HERMES_CUSTOM_BASE_URL")
        if not resolved_base:
            raise ProviderError(
                "custom provider requires base_url (or HERMES_CUSTOM_BASE_URL env var)"
            )
        self.base_url = resolved_base.rstrip("/")
        self.model = model or os.environ.get("HERMES_CUSTOM_MODEL") or self.default_model
        # API key is optional for local self-hosted servers.
        self.api_key = api_key or os.environ.get("HERMES_CUSTOM_API_KEY") or ""
        from hermes.providers.base import ProviderInfo

        self.info = ProviderInfo(name="custom", model=self.model)
