"""HuggingFace Inference API. Many HF-hosted models expose an OpenAI-compatible
Chat Completions route at `/v1/chat/completions`; we use that path.
"""
from __future__ import annotations

from hermes.providers._openai_compat import OpenAICompatible


class HuggingFaceProvider(OpenAICompatible):
    base_url = "https://api-inference.huggingface.co/v1"
    api_key_env = "HUGGINGFACE_API_KEY"
    default_model = "meta-llama/Llama-3.3-70B-Instruct"
    provider_name = "huggingface"
