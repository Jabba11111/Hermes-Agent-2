# CLAUDE.md — hermes/providers

Real LLM adapters. Common contract: `async complete(messages, tools) -> Message`, `async stream(messages, tools) -> AsyncIterator[str]`.

## Built-ins (`__init__.py::_BUILTIN`)
- `fake` — offline echo, used by tests.
- `anthropic` — Claude (custom Messages payload + tool_use parsing).
- `openai`, `openrouter`, `nvidia_nim`, `huggingface` — OpenAI-compatible, share `_openai_compat.py`.
- `gemini` — Google Generative Language API, `functionDeclarations` for tools.
- `custom` — bring-your-own OpenAI-compatible endpoint. Used for Nous Portal, Xiaomi MiMo, z.ai/GLM, Kimi/Moonshot, MiniMax, vLLM, Ollama's OpenAI route, LM Studio, llama.cpp server, etc.

## Adding a provider
1. Write `my_provider.py` implementing the two async methods. For OpenAI-compatible endpoints, just subclass `OpenAICompatible` and set `base_url`/`api_key_env`/`default_model`.
2. Register it in `_BUILTIN = {"my_provider": "hermes.providers.my_provider:MyProvider"}`.
3. Add the default model to `hermes/gui/server.py::/api/providers` so the GUI shows it.

## Rules
- **Never** read keys from disk eagerly — only from env / keyring / constructor kwargs at instantiation time.
- Streaming adapters must honour the `[DONE]` sentinel and yield only content deltas (no JSON envelopes).
- Tool schemas arrive in JSON-Schema shape; convert to provider-specific format once per call.
