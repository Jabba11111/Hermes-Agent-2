"""CubeSandbox backend — Tencent's RustVMM/KVM sandbox, <60 ms cold start.

Exposes an E2B-compatible REST API at `http://127.0.0.1:3000` (override via
`HERMES_CUBE_URL`). On Windows the daemon runs inside WSL2; this backend
reaches it over loopback once the WSL port is forwarded (default).

Docs: https://github.com/TencentCloud/CubeSandbox
"""
from __future__ import annotations

import os
from typing import Any

import httpx

from hermes.backends.base import BackendError, ExecResult


class CubeSandboxBackend:
    name = "cubesandbox"

    def __init__(
        self,
        template: str | None = None,
        api_url: str | None = None,
        api_key: str | None = None,
    ) -> None:
        self.api_url = (api_url or os.environ.get("HERMES_CUBE_URL", "http://127.0.0.1:3000")).rstrip("/")
        self.api_key = api_key or os.environ.get("HERMES_CUBE_API_KEY", "")
        self.template = template or os.environ.get("HERMES_CUBE_TEMPLATE", "sandbox-code")
        self.sandbox_id: str | None = None
        self._client: httpx.AsyncClient | None = None

    def _headers(self) -> dict[str, str]:
        h = {"Content-Type": "application/json"}
        if self.api_key:
            h["X-API-KEY"] = self.api_key
        return h

    async def start(self) -> None:
        self._client = httpx.AsyncClient(base_url=self.api_url, timeout=30.0, headers=self._headers())
        r = await self._client.post("/sandboxes", json={"templateId": self.template})
        if r.status_code >= 400:
            raise BackendError(f"CubeSandbox create failed: {r.status_code} {r.text}")
        self.sandbox_id = r.json().get("sandboxID") or r.json().get("id")
        if not self.sandbox_id:
            raise BackendError(f"unexpected create response: {r.json()}")

    async def stop(self) -> None:
        if self._client and self.sandbox_id:
            await self._client.delete(f"/sandboxes/{self.sandbox_id}")
            self.sandbox_id = None
        if self._client:
            await self._client.aclose()
            self._client = None

    async def exec(self, command: str, timeout_sec: int = 60) -> ExecResult:
        if not (self._client and self.sandbox_id):
            raise BackendError("cubesandbox not started")
        r = await self._client.post(
            f"/sandboxes/{self.sandbox_id}/processes",
            json={"cmd": command, "timeout": timeout_sec},
            timeout=timeout_sec + 10,
        )
        r.raise_for_status()
        data = r.json()
        return ExecResult(
            exit_code=int(data.get("exitCode", 0)),
            stdout=data.get("stdout", ""),
            stderr=data.get("stderr", ""),
        )

    async def put(self, remote_path: str, content: str) -> None:
        if not (self._client and self.sandbox_id):
            raise BackendError("cubesandbox not started")
        files = {"file": (remote_path, content.encode("utf-8"))}
        data = {"path": remote_path}
        r = await self._client.post(
            f"/sandboxes/{self.sandbox_id}/files", data=data, files=files
        )
        r.raise_for_status()

    async def get(self, remote_path: str) -> str:
        if not (self._client and self.sandbox_id):
            raise BackendError("cubesandbox not started")
        r = await self._client.get(
            f"/sandboxes/{self.sandbox_id}/files", params={"path": remote_path}
        )
        r.raise_for_status()
        return r.text

    async def status(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "sandbox_id": self.sandbox_id,
            "api_url": self.api_url,
            "template": self.template,
        }
