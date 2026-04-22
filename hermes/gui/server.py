"""FastAPI backend that powers the Hermes Agent Control Centre.

Routes (grouped):

  Static / meta
    GET  /                          serve the SPA shell
    GET  /api/version

  Config
    GET  /api/config                redacted settings
    POST /api/config                patch (provider/model/shell/approval/custom)
    POST /api/keys/{name}           store an API key in Windows Credential Manager

  Catalogue
    GET  /api/providers
    GET  /api/backends
    GET  /api/gateways
    GET  /api/tools
    GET  /api/skills
    GET  /api/skills/extended       skills + on/off + description

  Chat & agent stream
    POST /api/chat                  one-shot
    POST /api/chat/stream           SSE token stream (single LLM call)
    POST /api/agent/run             SSE event stream from Agent.events()

  MCP / Gateways / Subagents / Sandbox
    GET  /api/mcp                   list registered MCP clients
    POST /api/mcp                   add a client
    POST /api/mcp/{name}/toggle
    POST /api/mcp/{name}/delete
    POST /api/gateways/{name}/start
    POST /api/gateways/{name}/stop
    GET  /api/subagents             list active spawn handles
    POST /api/subagents/spawn       spawn one
    POST /api/sandbox/start         start a backend (cubesandbox / docker / …)
    POST /api/sandbox/stop

  Approvals & memory
    GET  /api/approvals
    POST /api/approvals/{id}/approve
    POST /api/approvals/{id}/deny
    POST /api/memory/search         FTS5 over sessions + tool/skill/etc index
    POST /api/skills/{name}/toggle  on/off in-memory (per session)
    GET  /api/cli/lines             recent CLI mirror lines
    POST /api/cli/run               execute a hermes <subcommand> in a subprocess
"""
from __future__ import annotations

import asyncio
import json
import os
import shutil
from collections import deque
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from hermes import __version__
from hermes.agent import Agent
from hermes.agent.approval import ApprovalQueue
from hermes.agent.messages import Message, Role
from hermes.backends import available as backends_available
from hermes.backends import load as load_backend
from hermes.config import get_settings, hermes_home
from hermes.gateway import available as gw_available
from hermes.memory import open_store
from hermes.providers import available as providers_available
from hermes.providers import load as load_provider
from hermes.skills import load_all as load_skills
from hermes.tools import registry as tool_registry

_STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")

# In-memory state — per server process. Persists for the lifetime of `hermes gui`.
_state: dict[str, Any] = {
    "active_backend": None,           # current backend instance
    "active_backend_name": None,
    "mcp_clients": [],                # [{name, cmd, status}]
    "gateways": {},                   # name -> running instance
    "subagents": [],                  # [{id, name, task, started_at, done, running, depth}]
    "skill_state": {},                # name -> bool
    "cli_lines": deque(maxlen=200),
}


# ---------- request bodies ----------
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


class MCPClientIn(BaseModel):
    name: str
    cmd: str


class SubagentIn(BaseModel):
    prompt: str
    name: str | None = None
    parent_id: str | None = None


class SearchIn(BaseModel):
    query: str
    limit: int = 8


class SkillSaveIn(BaseModel):
    name: str
    body: str = ""


class CLIRunIn(BaseModel):
    cmd: str  # e.g. "providers", "backends", "tools" — runs `hermes <cmd>`


# ---------- helpers ----------
def _provider_kwargs(name: str | None, model: str | None) -> dict:
    out: dict[str, Any] = {}
    if model:
        out["model"] = model
    return out


def _push_cli(line: str, *, prompt: bool = False, dim: bool = False) -> None:
    _state["cli_lines"].append({"text": line, "prompt": prompt, "dim": dim})


def _redacted_keys() -> dict[str, bool]:
    s = get_settings()

    def has(*envs: str) -> bool:
        return any(os.environ.get(e) for e in envs)

    return {
        "has_anthropic_key":   bool(s.anthropic_api_key) or has("HERMES_ANTHROPIC_API_KEY", "ANTHROPIC_API_KEY"),
        "has_openai_key":      bool(s.openai_api_key)    or has("HERMES_OPENAI_API_KEY", "OPENAI_API_KEY"),
        "has_openrouter_key":  bool(s.openrouter_api_key) or has("HERMES_OPENROUTER_API_KEY", "OPENROUTER_API_KEY"),
        "has_gemini_key":      has("HERMES_GEMINI_API_KEY", "GEMINI_API_KEY"),
        "has_nvidia_key":      has("HERMES_NVIDIA_API_KEY", "NVIDIA_API_KEY"),
        "has_huggingface_key": has("HERMES_HUGGINGFACE_API_KEY", "HUGGINGFACE_API_KEY"),
        "has_custom_key":      has("HERMES_CUSTOM_API_KEY"),
    }


# ---------- app factory ----------
def create_app() -> FastAPI:
    app = FastAPI(title="Hermes Agent Control Centre", version=__version__)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"], allow_methods=["*"], allow_headers=["*"],
    )
    app.mount("/static", StaticFiles(directory=_STATIC_DIR), name="static")

    # ---- static / meta ----
    @app.get("/")
    async def index() -> FileResponse:
        return FileResponse(os.path.join(_STATIC_DIR, "index.html"))

    @app.get("/api/version")
    async def version() -> dict[str, str]:
        return {"version": __version__}

    # ---- config ----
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
            "custom_base_url": os.environ.get("HERMES_CUSTOM_BASE_URL", ""),
            "custom_model": os.environ.get("HERMES_CUSTOM_MODEL", ""),
            **_redacted_keys(),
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
        for field_name, var in env_map.items():
            val = getattr(patch, field_name)
            if val is not None:
                os.environ[var] = val
        from hermes.config import settings as mod
        mod.get_settings.cache_clear()
        return {"status": "ok"}

    @app.post("/api/keys/{name}")
    async def set_key(name: str, body: KeyIn) -> dict[str, str]:
        try:
            import keyring
            keyring.set_password("hermes-agent", name, body.value)
        except Exception:
            # keyring may be unavailable in headless dev; still set env so the session works.
            pass
        os.environ[f"HERMES_{name.upper()}"] = body.value
        return {"status": "stored"}

    # ---- catalogue ----
    @app.get("/api/providers")
    async def list_providers() -> dict[str, Any]:
        return {
            "providers": providers_available(),
            "defaults": {
                "anthropic":   "claude-opus-4-7",
                "openai":      "gpt-4o",
                "openrouter":  "openrouter/auto",
                "gemini":      "gemini-2.0-flash",
                "nvidia_nim":  "nvidia/nemotron-4-340b-instruct",
                "huggingface": "meta-llama/Llama-3.3-70B-Instruct",
                "custom":      "custom",
                "fake":        "fake-1",
            },
        }

    @app.get("/api/backends")
    async def list_backends() -> dict[str, list[str]]:
        return {"backends": backends_available()}

    @app.get("/api/gateways")
    async def list_gateways() -> dict[str, Any]:
        return {
            "gateways": gw_available(),
            "active": sorted(_state["gateways"].keys()),
        }

    @app.get("/api/tools")
    async def list_tools() -> dict[str, list[dict]]:
        return {
            "tools": [
                {"name": n, "description": tool_registry.get(n).description}
                for n in tool_registry.names()
            ]
        }

    @app.get("/api/skills")
    async def list_skills_basic() -> dict[str, list[str]]:
        return {"skills": load_skills().names()}

    @app.get("/api/skills/extended")
    async def list_skills_ext() -> dict[str, list[dict]]:
        reg = load_skills()
        out = []
        for name in reg.names():
            sk = reg.get(name)
            if name not in _state["skill_state"]:
                _state["skill_state"][name] = True
            out.append({
                "name": name,
                "desc": (sk.metadata or {}).get("description") or
                        (sk.body[:80].splitlines()[0] if sk.body else ""),
                "on": _state["skill_state"][name],
            })
        return {"skills": out}

    @app.post("/api/skills/{name}/toggle")
    async def toggle_skill(name: str) -> dict[str, Any]:
        cur = _state["skill_state"].get(name, True)
        _state["skill_state"][name] = not cur
        return {"name": name, "on": _state["skill_state"][name]}

    @app.get("/api/skills/{name}")
    async def get_skill(name: str) -> dict[str, Any]:
        reg = load_skills()
        sk = reg.get(name)
        if sk is None:
            raise HTTPException(404, f"unknown skill: {name}")
        return {
            "name": sk.name,
            "body": sk.body,
            "metadata": sk.metadata,
            "path": str(sk.path),
        }

    @app.post("/api/skills")
    async def save_skill(body: SkillSaveIn) -> dict[str, Any]:
        import re as _re
        slug = _re.sub(r"[^a-z0-9]+", "-", body.name.lower()).strip("-")[:64]
        if not slug:
            raise HTTPException(400, "skill name must contain at least one alphanumeric character")
        path = get_settings().skills_dir() / f"{slug}.md"
        # Preserve an existing front-matter block if the user didn't supply one,
        # otherwise write the body verbatim so they control the YAML themselves.
        text = body.body or ""
        if not text.lstrip().startswith("---"):
            text = f"---\nname: {slug}\nsource: user-saved\n---\n{text}"
        path.write_text(text, encoding="utf-8")
        _push_cli(f"skill save {slug}", prompt=True)
        return {"name": slug, "path": str(path), "bytes": len(text)}

    @app.delete("/api/skills/{name}")
    async def delete_skill(name: str) -> dict[str, str]:
        path = get_settings().skills_dir() / f"{name}.md"
        if not path.exists():
            raise HTTPException(404, f"skill not found: {name}")
        path.unlink()
        _state["skill_state"].pop(name, None)
        _push_cli(f"skill delete {name}", prompt=True)
        return {"status": "deleted", "name": name}

    # ---- chat (legacy one-shot + token stream) ----
    def _resolve_provider(body: ChatIn):
        name = body.provider or get_settings().model_provider
        return load_provider(name, **_provider_kwargs(body.provider, body.model))

    @app.post("/api/chat")
    async def chat(body: ChatIn) -> dict[str, str]:
        provider = _resolve_provider(body)
        agent = Agent(provider=provider)
        result = await agent.run(body.prompt, system=body.system)
        return {"reply": result.final.content}

    @app.post("/api/chat/stream")
    async def chat_stream(body: ChatIn) -> StreamingResponse:
        provider = _resolve_provider(body)

        async def gen():
            msgs: list[Message] = []
            if body.system:
                msgs.append(Message(role=Role.system, content=body.system))
            msgs.append(Message(role=Role.user, content=body.prompt))
            async for delta in provider.stream(msgs, tools=tool_registry.schemas()):
                yield f"data: {delta}\n\n"
            yield "data: [DONE]\n\n"

        return StreamingResponse(gen(), media_type="text/event-stream")

    # ---- agent event stream (powers the ReAct trace UI) ----
    @app.post("/api/agent/run")
    async def agent_run(body: ChatIn) -> StreamingResponse:
        provider = _resolve_provider(body)
        agent = Agent(provider=provider, gui_mode=True)
        _push_cli(f"agent run --provider {provider.info.name} --model {provider.info.model}", prompt=True)

        async def gen():
            try:
                async for ev in agent.events(body.prompt, system=body.system):
                    yield f"data: {json.dumps(ev)}\n\n"
            except Exception as e:
                yield f"data: {json.dumps({'kind': 'error', 'text': str(e)})}\n\n"
            yield "data: [DONE]\n\n"

        return StreamingResponse(gen(), media_type="text/event-stream")

    # ---- MCP ----
    @app.get("/api/mcp")
    async def mcp_list() -> dict[str, list[dict]]:
        return {"clients": list(_state["mcp_clients"])}

    @app.post("/api/mcp")
    async def mcp_add(body: MCPClientIn) -> dict[str, Any]:
        for c in _state["mcp_clients"]:
            if c["name"] == body.name:
                raise HTTPException(409, "client already exists")
        client = {"name": body.name, "cmd": body.cmd, "status": "off"}
        _state["mcp_clients"].append(client)
        return client

    @app.post("/api/mcp/{name}/toggle")
    async def mcp_toggle(name: str) -> dict[str, Any]:
        for c in _state["mcp_clients"]:
            if c["name"] == name:
                c["status"] = "off" if c["status"] in {"ok", "warn"} else "ok"
                return c
        raise HTTPException(404, "unknown MCP client")

    @app.post("/api/mcp/{name}/delete")
    async def mcp_delete(name: str) -> dict[str, str]:
        before = len(_state["mcp_clients"])
        _state["mcp_clients"][:] = [c for c in _state["mcp_clients"] if c["name"] != name]
        if len(_state["mcp_clients"]) == before:
            raise HTTPException(404, "unknown MCP client")
        return {"status": "deleted"}

    # ---- Gateways ----
    @app.post("/api/gateways/{name}/start")
    async def gateway_start(name: str) -> dict[str, Any]:
        if name in _state["gateways"]:
            return {"status": "already running"}
        try:
            from hermes.gateway import get as get_gw
            from hermes.gateway.handler import make_handler
            gw = get_gw(name)
        except Exception as e:
            raise HTTPException(400, str(e)) from e

        handler = make_handler()
        try:
            await gw.start(handler)
        except TypeError:
            # legacy stub gateways take no handler arg
            await gw.start()
        _state["gateways"][name] = gw
        _push_cli(f"gateway start {name}", prompt=True)
        return {"status": "running", "name": name}

    @app.post("/api/gateways/{name}/stop")
    async def gateway_stop(name: str) -> dict[str, str]:
        gw = _state["gateways"].pop(name, None)
        if gw is None:
            raise HTTPException(404, "gateway not running")
        import contextlib

        with contextlib.suppress(Exception):
            await gw.stop()
        return {"status": "stopped"}

    # ---- Subagents ----
    @app.get("/api/subagents")
    async def subagents_list() -> dict[str, list[dict]]:
        from hermes.subagent.spawn import serialised
        return {"agents": serialised()}

    @app.post("/api/subagents/spawn")
    async def subagents_spawn(body: SubagentIn) -> dict[str, Any]:
        from hermes.subagent import spawn
        from hermes.subagent.spawn import _REGISTRY
        if body.parent_id and body.parent_id not in _REGISTRY:
            raise HTTPException(404, "unknown parent_id")
        handle = spawn(body.prompt, name=body.name, parent_id=body.parent_id)
        return {
            "id": handle.id,
            "parent_id": handle.parent_id,
            "name": handle.name,
            "task": handle.task,
            "depth": handle.depth,
            "started_at": handle.started_at,
            "running": handle.running,
        }

    @app.post("/api/subagents/clear")
    async def subagents_clear() -> dict[str, int]:
        from hermes.subagent.spawn import clear_finished
        return {"removed": clear_finished()}

    # ---- Sandbox / backends ----
    @app.post("/api/sandbox/start")
    async def sandbox_start(body: SandboxIn) -> dict[str, Any]:
        if body.backend not in backends_available():
            raise HTTPException(404, f"unknown backend: {body.backend}")
        kwargs: dict[str, Any] = {}
        if body.backend == "cubesandbox" and body.template:
            kwargs["template"] = body.template
        be = load_backend(body.backend, **kwargs)
        try:
            await be.start()
        except Exception as e:
            raise HTTPException(502, f"backend start failed: {e}") from e
        _state["active_backend"] = be
        _state["active_backend_name"] = body.backend
        _push_cli(f"sandbox start --backend {body.backend}", prompt=True)
        status = await be.status()
        _push_cli(json.dumps(status), dim=True)
        return status

    @app.post("/api/sandbox/stop")
    async def sandbox_stop() -> dict[str, Any]:
        be = _state.get("active_backend")
        if be is not None:
            import contextlib

            with contextlib.suppress(Exception):
                await be.stop()
        _state["active_backend"] = None
        _state["active_backend_name"] = None
        _push_cli("sandbox stop", prompt=True)
        return {"status": "stopped"}

    @app.get("/api/sandbox/status")
    async def sandbox_status() -> dict[str, Any]:
        be = _state.get("active_backend")
        if be is None:
            return {"running": False}
        status = await be.status()
        return {"running": True, "backend": _state["active_backend_name"], **status}

    # ---- Approvals ----
    @app.get("/api/approvals")
    async def approvals_list() -> dict[str, list[dict]]:
        return {"pending": ApprovalQueue.get().list()}

    @app.post("/api/approvals/{aid}/approve")
    async def approvals_approve(aid: str) -> dict[str, bool]:
        ok = ApprovalQueue.get().resolve(aid, True)
        if not ok:
            raise HTTPException(404, "unknown approval id")
        return {"approved": True}

    @app.post("/api/approvals/{aid}/deny")
    async def approvals_deny(aid: str) -> dict[str, bool]:
        ok = ApprovalQueue.get().resolve(aid, False)
        if not ok:
            raise HTTPException(404, "unknown approval id")
        return {"approved": False}

    # ---- Memory FTS5 + topbar search ----
    @app.post("/api/memory/search")
    async def memory_search(body: SearchIn) -> dict[str, list[dict]]:
        q = body.query.strip()
        results: list[dict] = []
        # Static index for tools/skills/providers/backends/mcp/etc.
        for n in tool_registry.names():
            if q.lower() in n.lower():
                results.append({"tag": "tool", "text": f"{n} — {tool_registry.get(n).description}"})
        for sk in load_skills().names():
            if q.lower() in sk.lower():
                results.append({"tag": "skill", "text": sk})
        for p in providers_available():
            if q.lower() in p.lower():
                results.append({"tag": "provider", "text": p})
        for b in backends_available():
            if q.lower() in b.lower():
                results.append({"tag": "backend", "text": b})
        for c in _state["mcp_clients"]:
            if q.lower() in c["name"].lower() or q.lower() in c["cmd"].lower():
                results.append({"tag": "mcp", "text": f"{c['name']} · {c['cmd']}"})
        # FTS5 hits over session memory
        try:
            with open_store() as s:
                for _id, role, snippet in s.search(q, limit=body.limit):
                    results.append({"tag": "memory", "text": f"{role}: {snippet}"})
        except Exception:
            pass
        return {"results": results[: body.limit]}

    # ---- CLI mirror ----
    @app.get("/api/cli/lines")
    async def cli_lines() -> dict[str, list[dict]]:
        return {"lines": list(_state["cli_lines"])}

    @app.post("/api/cli/run")
    async def cli_run(body: CLIRunIn) -> dict[str, list[dict]]:
        cmd = body.cmd.strip()
        if not cmd:
            raise HTTPException(400, "empty command")
        _push_cli(cmd, prompt=True)
        # Only allow `hermes …` invocations to keep things bounded.
        argv_str = cmd[len("hermes "):] if cmd.startswith("hermes ") else cmd
        exe = shutil.which("hermes") or shutil.which("hermes.exe")
        if exe is None:
            _push_cli("error: hermes not on PATH", dim=True)
            return {"lines": list(_state["cli_lines"])}
        proc = await asyncio.create_subprocess_exec(
            exe, *argv_str.split(),
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
        )
        try:
            out, _ = await asyncio.wait_for(proc.communicate(), timeout=15)
        except TimeoutError:
            proc.kill()
            _push_cli("timeout", dim=True)
            return {"lines": list(_state["cli_lines"])}
        for line in out.decode("utf-8", errors="replace").splitlines():
            _push_cli(line, dim=True)
        return {"lines": list(_state["cli_lines"])}

    return app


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
