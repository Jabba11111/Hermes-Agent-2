"""FastAPI backend that powers the GUI.

Routes:
  GET  /                — serve the SPA
  GET  /api/config      — current settings (redacted)
  POST /api/config      — persist new settings (provider, model, shell, approval)
  GET  /api/providers   — list available provider names + default models
  GET  /api/backends    — list available backends
  GET  /api/gateways    — list available gateways
  GET  /api/tools       — list registered tools
  GET  /api/skills      — list skills
  POST /api/chat        — non-streaming chat
  POST /api/chat/stream — SSE streaming chat
  POST /api/keys/{name} — set a secret via keyring (never returns stored values)
  POST /api/sandbox/start  — start a CubeSandbox (or other backend)
  POST /api/sandbox/stop   — stop it
"""
from __future__ import annotations

import asyncio
import os
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from hermes import __version__
from hermes.agent import Agent
from hermes.agent.messages import Message, Role
from hermes.backends import available as backends_available
from hermes.backends import load as load_backend
from hermes.config import get_settings, hermes_home
from hermes.gateway import available as gw_available
from hermes.providers import available as providers_available
from hermes.providers import load as load_provider
from hermes.skills import load_all as load_skills
from hermes.tools import registry as tool_registry

_STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")


class ConfigPatch(BaseModel):
    model_provider: str | None = None
    model_name: str | None = None
    shell: str | None = None
    approval_mode: str | None = None
    custom_base_url: str | None = None
    custom_model: str | None = None


class ChatIn(BaseModel):
    prompt: str
    system: str | None = None
    provider: str | None = None
    model: str | None = None


class KeyIn(BaseModel):
    value: str


class SandboxIn(BaseModel):
    backend: str = "cubesandbox"
    template: str | None = None


_active_sandbox = {"backend": None}


def create_app() -> FastAPI:
    app = FastAPI(title="Hermes Agent GUI", version=__version__)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.mount("/static", StaticFiles(directory=_STATIC_DIR), name="static")

    @app.get("/")
    async def index() -> FileResponse:
        return FileResponse(os.path.join(_STATIC_DIR, "index.html"))

    @app.get("/api/version")
    async def version() -> dict[str, str]:
        return {"version": __version__}

    @app.get("/api/config")
    async def get_config() -> dict[str, Any]:
        s = get_settings()
        return {
            "model_provider": s.model_provider,
            "model_name": s.model_name,
            "shell": s.shell,
            "approval_mode": s.approval_mode,
            "log_level": s.log_level,
            "data_dir": str(hermes_home()),
            # Booleans only — never leak the actual keys.
            "has_anthropic_key": bool(s.anthropic_api_key or os.environ.get("ANTHROPIC_API_KEY")),
            "has_openai_key": bool(s.openai_api_key or os.environ.get("OPENAI_API_KEY")),
            "has_openrouter_key": bool(s.openrouter_api_key or os.environ.get("OPENROUTER_API_KEY")),
            "has_gemini_key": bool(os.environ.get("HERMES_GEMINI_API_KEY") or os.environ.get("GEMINI_API_KEY")),
            "has_nvidia_key": bool(os.environ.get("HERMES_NVIDIA_API_KEY") or os.environ.get("NVIDIA_API_KEY")),
            "has_huggingface_key": bool(
                os.environ.get("HERMES_HUGGINGFACE_API_KEY") or os.environ.get("HUGGINGFACE_API_KEY")
            ),
            "custom_base_url": os.environ.get("HERMES_CUSTOM_BASE_URL", ""),
            "custom_model": os.environ.get("HERMES_CUSTOM_MODEL", ""),
        }

    @app.post("/api/config")
    async def set_config(patch: ConfigPatch) -> dict[str, str]:
        env_map = {
            "model_provider": "HERMES_MODEL_PROVIDER",
            "model_name": "HERMES_MODEL_NAME",
            "shell": "HERMES_SHELL",
            "approval_mode": "HERMES_APPROVAL_MODE",
            "custom_base_url": "HERMES_CUSTOM_BASE_URL",
            "custom_model": "HERMES_CUSTOM_MODEL",
        }
        for field, var in env_map.items():
            val = getattr(patch, field)
            if val is not None:
                os.environ[var] = val
        # Force settings reload.
        from hermes.config import settings as mod

        mod.get_settings.cache_clear()
        return {"status": "ok"}

    @app.get("/api/providers")
    async def list_providers() -> dict[str, Any]:
        return {
            "providers": providers_available(),
            "defaults": {
                "anthropic": "claude-opus-4-7",
                "openai": "gpt-4o",
                "openrouter": "openrouter/auto",
                "gemini": "gemini-2.0-flash",
                "nvidia_nim": "nvidia/nemotron-4-340b-instruct",
                "huggingface": "meta-llama/Llama-3.3-70B-Instruct",
                "custom": "custom",
                "fake": "fake-1",
            },
        }

    @app.get("/api/backends")
    async def list_backends() -> dict[str, list[str]]:
        return {"backends": backends_available()}

    @app.get("/api/gateways")
    async def list_gateways() -> dict[str, list[str]]:
        return {"gateways": gw_available()}

    @app.get("/api/tools")
    async def list_tools() -> dict[str, list[dict]]:
        return {
            "tools": [
                {"name": n, "description": tool_registry.get(n).description}
                for n in tool_registry.names()
            ]
        }

    @app.get("/api/skills")
    async def list_skills() -> dict[str, list[str]]:
        return {"skills": load_skills().names()}

    @app.post("/api/keys/{name}")
    async def set_key(name: str, body: KeyIn) -> dict[str, str]:
        try:
            import keyring

            keyring.set_password("hermes-agent", name, body.value)
            # Also set for the current process so the user doesn't have to restart.
            os.environ[f"HERMES_{name.upper()}"] = body.value
            return {"status": "stored"}
        except Exception as e:
            raise HTTPException(500, str(e)) from e

    @app.post("/api/chat")
    async def chat(body: ChatIn) -> dict[str, str]:
        agent = _build_agent(body.provider, body.model)
        result = await agent.run(body.prompt, system=body.system)
        return {"reply": result.final.content}

    @app.post("/api/chat/stream")
    async def chat_stream(body: ChatIn) -> StreamingResponse:
        provider = load_provider(
            body.provider or get_settings().model_provider,
            **({"model": body.model} if body.model else {}),
        )

        async def gen():
            msgs: list[Message] = []
            if body.system:
                msgs.append(Message(role=Role.system, content=body.system))
            msgs.append(Message(role=Role.user, content=body.prompt))
            async for delta in provider.stream(msgs, tools=tool_registry.schemas()):
                yield f"data: {delta}\n\n"
            yield "data: [DONE]\n\n"

        return StreamingResponse(gen(), media_type="text/event-stream")

    @app.post("/api/sandbox/start")
    async def sandbox_start(body: SandboxIn) -> dict[str, Any]:
        if body.backend not in backends_available():
            raise HTTPException(404, f"unknown backend: {body.backend}")
        kwargs = {"template": body.template} if body.backend == "cubesandbox" and body.template else {}
        be = load_backend(body.backend, **kwargs)
        await be.start()
        _active_sandbox["backend"] = be
        return await be.status()

    @app.post("/api/sandbox/stop")
    async def sandbox_stop() -> dict[str, str]:
        be = _active_sandbox.get("backend")
        if be is not None:
            await be.stop()
            _active_sandbox["backend"] = None
        return {"status": "stopped"}

    return app


def _build_agent(provider: str | None, model: str | None) -> Agent:
    name = provider or get_settings().model_provider
    kwargs = {"model": model} if model else {}
    p = load_provider(name, **kwargs)
    return Agent(provider=p)


def serve(host: str = "127.0.0.1", port: int = 8765) -> None:
    import uvicorn

    uvicorn.run(create_app(), host=host, port=port, log_level="info")


async def serve_async(host: str = "127.0.0.1", port: int = 8765) -> None:
    import uvicorn

    config = uvicorn.Config(create_app(), host=host, port=port, log_level="info")
    server = uvicorn.Server(config)
    await server.serve()


if __name__ == "__main__":  # pragma: no cover
    asyncio.run(serve_async())
