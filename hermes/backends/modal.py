"""Modal (modal.com) serverless container backend.

Requires `pip install hermes-agent[modal]`. Uses `modal.Sandbox` — hibernates
between invocations, costs ~nothing while idle.
"""
from __future__ import annotations

from typing import Any

from hermes.backends.base import BackendError, ExecResult


class ModalBackend:
    name = "modal"

    def __init__(self, image: str = "python:3.12-slim", app_name: str = "hermes") -> None:
        try:
            import modal  # type: ignore
        except ModuleNotFoundError as e:
            raise BackendError("install modal: pip install hermes-agent[modal]") from e
        self._modal = modal
        self._image = image
        self._app_name = app_name
        self._sb = None

    async def start(self) -> None:
        app = self._modal.App.lookup(self._app_name, create_if_missing=True)
        self._sb = self._modal.Sandbox.create(
            image=self._modal.Image.from_registry(self._image),
            app=app,
        )

    async def stop(self) -> None:
        if self._sb is not None:
            self._sb.terminate()
            self._sb = None

    async def exec(self, command: str, timeout_sec: int = 60) -> ExecResult:
        if self._sb is None:
            raise BackendError("modal backend not started")
        proc = self._sb.exec("sh", "-lc", command, timeout=timeout_sec)
        stdout = proc.stdout.read()
        stderr = proc.stderr.read()
        rc = proc.wait()
        return ExecResult(int(rc or 0), stdout or "", stderr or "")

    async def put(self, remote_path: str, content: str) -> None:
        if self._sb is None:
            raise BackendError("modal backend not started")
        import base64

        b64 = base64.b64encode(content.encode("utf-8")).decode()
        await self.exec(
            f"mkdir -p $(dirname {remote_path!r}) && echo {b64} | base64 -d > {remote_path!r}"
        )

    async def get(self, remote_path: str) -> str:
        res = await self.exec(f"cat {remote_path!r}")
        if not res.ok:
            raise BackendError(res.stderr)
        return res.stdout

    async def status(self) -> dict[str, Any]:
        return {"name": self.name, "image": self._image, "running": self._sb is not None}
