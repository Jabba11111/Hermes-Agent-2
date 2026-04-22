"""SSH backend. Requires `paramiko` (install via `pip install hermes-agent[ssh]`)."""
from __future__ import annotations

from typing import Any

from hermes.backends.base import BackendError, ExecResult


class SSHBackend:
    name = "ssh"

    def __init__(
        self,
        host: str,
        user: str,
        port: int = 22,
        key_filename: str | None = None,
        password: str | None = None,
    ) -> None:
        self.host = host
        self.user = user
        self.port = port
        self.key_filename = key_filename
        self.password = password
        self._client = None
        try:
            import paramiko  # type: ignore
        except ModuleNotFoundError as e:
            raise BackendError("install `paramiko`: pip install hermes-agent[ssh]") from e
        self._paramiko = paramiko

    async def start(self) -> None:
        client = self._paramiko.SSHClient()
        client.set_missing_host_key_policy(self._paramiko.AutoAddPolicy())
        client.connect(
            self.host,
            port=self.port,
            username=self.user,
            key_filename=self.key_filename,
            password=self.password,
            timeout=15,
        )
        self._client = client

    async def stop(self) -> None:
        if self._client:
            self._client.close()
            self._client = None

    async def exec(self, command: str, timeout_sec: int = 60) -> ExecResult:
        if not self._client:
            raise BackendError("ssh backend not started")
        stdin, stdout, stderr = self._client.exec_command(command, timeout=timeout_sec)
        stdin.close()
        out = stdout.read().decode("utf-8", errors="replace")
        err = stderr.read().decode("utf-8", errors="replace")
        return ExecResult(stdout.channel.recv_exit_status(), out, err)

    async def put(self, remote_path: str, content: str) -> None:
        if not self._client:
            raise BackendError("ssh backend not started")
        sftp = self._client.open_sftp()
        try:
            with sftp.file(remote_path, "w") as f:
                f.write(content)
        finally:
            sftp.close()

    async def get(self, remote_path: str) -> str:
        if not self._client:
            raise BackendError("ssh backend not started")
        sftp = self._client.open_sftp()
        try:
            with sftp.file(remote_path, "r") as f:
                return f.read().decode("utf-8", errors="replace")
        finally:
            sftp.close()

    async def status(self) -> dict[str, Any]:
        return {"name": self.name, "host": self.host, "connected": self._client is not None}
