from hermes.providers._openai_compat import OpenAICompatible


class OpenRouterProvider(OpenAICompatible):
    base_url = "https://openrouter.ai/api/v1"
    api_key_env = "OPENROUTER_API_KEY"
    default_model = "openrouter/auto"
    provider_name = "openrouter"
    default_headers = {
        "HTTP-Referer": "https://github.com/jabba11111/hermes-agent",
        "X-Title": "Hermes Agent (Windows)",
    }
