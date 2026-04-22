from hermes.providers._openai_compat import OpenAICompatible


class NvidiaNIMProvider(OpenAICompatible):
    """NVIDIA NIM exposes an OpenAI-compatible Chat Completions endpoint."""

    base_url = "https://integrate.api.nvidia.com/v1"
    api_key_env = "NVIDIA_API_KEY"
    default_model = "nvidia/nemotron-4-340b-instruct"
    provider_name = "nvidia_nim"
