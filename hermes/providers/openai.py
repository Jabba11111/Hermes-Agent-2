from hermes.providers._openai_compat import OpenAICompatible


class OpenAIProvider(OpenAICompatible):
    base_url = "https://api.openai.com/v1"
    api_key_env = "OPENAI_API_KEY"
    default_model = "gpt-4o"
    provider_name = "openai"
