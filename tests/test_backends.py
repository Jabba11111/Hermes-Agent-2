import asyncio
import sys

import pytest

from hermes.backends import available, load
from hermes.backends.base import BackendError
from hermes.backends.local import LocalBackend


def test_registry_lists_backends():
    assert set(available()) == {
        "local",
        "docker",
        "ssh",
        "daytona",
        "modal",
        "singularity",
        "cubesandbox",
    }


def test_local_exec_echo():
    be = LocalBackend()
    asyncio.run(be.start())
    if sys.platform == "win32":
        res = asyncio.run(be.exec("echo hi"))
    else:
        # Linux CI: bash is available as cmd fallback won't exist; allow graceful skip.
        import shutil

        if not shutil.which("pwsh") and not shutil.which("powershell") and not shutil.which("cmd"):
            pytest.skip("no supported shell on this host")
        res = asyncio.run(be.exec("echo hi"))
    assert res.ok
    assert "hi" in res.stdout


def test_cubesandbox_requires_running_daemon(monkeypatch):
    monkeypatch.setenv("HERMES_CUBE_URL", "http://127.0.0.1:59999")
    be = load("cubesandbox")
    with pytest.raises(Exception):  # noqa: B017
        asyncio.run(be.start())


def test_daytona_requires_env(monkeypatch):
    monkeypatch.delenv("HERMES_DAYTONA_URL", raising=False)
    monkeypatch.delenv("HERMES_DAYTONA_API_KEY", raising=False)
    with pytest.raises(BackendError):
        load("daytona")
