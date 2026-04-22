"""Daytona serverless dev-environment backend.

Daytona exposes a REST API; we hit it via httpx to avoid pulling a heavy SDK
into the core install. Configure `HERMES_DAYTONA_URL` (e.g. `https://app.daytona.io/api`)
and `HERMES_DAYTONA_API_KEY`.
"""
from __future__ import annotations

import os
from typing import Any

import httpx

from hermes.backends.base import BackendError, ExecResult


class DaytonaBackend:
    name = "daytona"

    def __init__(self, workspace: str | None = None) -> None:
        self.api_url = os.environ.get("HERMES_DAYTONA_URL", "").rstrip("/")
        self.api_key = os.environ.get("HERMES_DAYTONA_API_KEY", "")
        self.workspace = workspace or os.environ.get("HERMES_DAYTONA_WORKSPACE", "")
        if not self.api_url or not self.api_key:
            raise BackendError("Daytona requires HERMES_DAYTONA_URL and HERMES_DAYTONA_API_KEY")
        self._client = httpx.AsyncClient(
            base_url=self.api_url,
            headers={"Authorization": f"Bearer {self.api_key}"},
            timeout=60.0,
        )

    async def start(self) -> None:
        if not self.workspace:
            r = await self._client.post("/workspaces", json={"name": "hermes", "hibernate": True})
            r.raise_for_status()
            self.workspace = r.json().get("id", "")
        # Wake the workspace from hibernation if supported.
        await self._client.post(f"/workspaces/{self.workspace}/wake")

    async def stop(self) -> None:
        if self.workspace:
            await self._client.post(f"/workspaces/{self.workspace}/hibernate")
        await self._client.aclose()

    async def exec(self, command: str, timeout_sec: int = 60) -> ExecResult:
        r = await self._client.post(
            f"/workspaces/{self.workspace}/exec",
            json={"command": command, "timeout": timeout_sec},
        )
        r.raise_for_status()
        data = r.json()
        return ExecResult(
            exit_code=int(data.get("exit_code", 0)),
            stdout=data.get("stdout", ""),
            stderr=data.get("stderr", ""),
        )

    async def put(self, remote_path: str, content: str) -> None:
        await self._client.post(
            f"/workspaces/{self.workspace}/files",
            json={"path": remote_path, "content": content},
        )

    async def get(self, remote_path: str) -> str:
        r = await self._client.get(
            f"/workspaces/{self.workspace}/files", params={"path": remote_path}
        )
        r.raise_for_status()
        return r.json().get("content", "")

    async def status(self) -> dict[str, Any]:
        return {"name": self.name, "workspace": self.workspace, "url": self.api_url}
