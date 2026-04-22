"""Execution backends. Local by default; Docker/SSH/Daytona/Modal/Singularity/CubeSandbox on demand."""
from __future__ import annotations

from hermes.backends.base import Backend, BackendError, ExecResult

_REGISTRY: dict[str, str] = {
    "local": "hermes.backends.local:LocalBackend",
    "docker": "hermes.backends.docker:DockerBackend",
    "ssh": "hermes.backends.ssh:SSHBackend",
    "daytona": "hermes.backends.daytona:DaytonaBackend",
    "modal": "hermes.backends.modal:ModalBackend",
    "singularity": "hermes.backends.singularity:SingularityBackend",
    "cubesandbox": "hermes.backends.cubesandbox:CubeSandboxBackend",
}


def available() -> list[str]:
    return sorted(_REGISTRY)


def load(name: str, **kwargs) -> Backend:
    if name not in _REGISTRY:
        raise BackendError(f"unknown backend: {name}")
    from importlib import import_module

    mod_path, _, cls_name = _REGISTRY[name].partition(":")
    return getattr(import_module(mod_path), cls_name)(**kwargs)


__all__ = ["Backend", "BackendError", "ExecResult", "available", "load"]
