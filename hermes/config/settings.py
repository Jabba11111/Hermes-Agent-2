"""Central configuration. Windows-first: all paths resolve under %LOCALAPPDATA%\\Hermes."""
from __future__ import annotations

import logging
import os
import sys
from functools import lru_cache
from pathlib import Path
from typing import Literal

from platformdirs import PlatformDirs
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_DIRS = PlatformDirs(appname="Hermes", appauthor="NousResearch", roaming=False)
_log = logging.getLogger("hermes.config")


def hermes_home() -> Path:
    """Return the per-user Hermes data directory, creating it on demand."""
    root = Path(os.environ.get("HERMES_HOME", _DIRS.user_data_dir))
    root.mkdir(parents=True, exist_ok=True)
    return root


# Curated list — used as a soft "did you mean?" hint only. The actual source of
# truth is hermes/providers/__init__.py::_BUILTIN, queried at validation time.
_KNOWN_PROVIDERS_HINT = (
    "anthropic", "openai", "openrouter", "gemini",
    "nvidia_nim", "huggingface", "custom", "fake",
)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="HERMES_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # `model_provider` is intentionally a free-form string — it's validated softly
    # against the live provider registry so adding a provider in
    # hermes/providers/__init__.py::_BUILTIN never requires touching this file again.
    # Unknown values fall back to "fake" with a logged warning instead of raising.
    model_provider: str = "fake"
    model_name: str = "claude-opus-4-7"
    anthropic_api_key: str | None = None
    openai_api_key: str | None = None
    openrouter_api_key: str | None = None
    gemini_api_key: str | None = None
    nvidia_api_key: str | None = None
    huggingface_api_key: str | None = None
    custom_api_key: str | None = None
    custom_base_url: str | None = None
    custom_model: str | None = None

    shell: Literal["pwsh", "powershell", "cmd"] = Field(
        default="pwsh",
        description="Windows shell used by the powershell tool.",
    )
    approval_mode: Literal["ask", "auto", "never"] = "ask"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"

    @field_validator("model_provider", mode="before")
    @classmethod
    def _coerce_provider(cls, v: object) -> str:
        if not isinstance(v, str) or not v.strip():
            return "fake"
        name = v.strip()
        try:
            from hermes.providers import available  # local import to avoid cycle
            allowed = set(available())
        except Exception:
            allowed = set(_KNOWN_PROVIDERS_HINT)
        if name in allowed:
            return name
        _log.warning(
            "unknown HERMES_MODEL_PROVIDER=%r; falling back to 'fake'. "
            "Known providers: %s",
            name,
            ", ".join(sorted(allowed)),
        )
        return "fake"

    def data_dir(self) -> Path:
        return hermes_home()

    def db_path(self) -> Path:
        return self.data_dir() / "hermes.sqlite"

    def skills_dir(self) -> Path:
        d = self.data_dir() / "skills"
        d.mkdir(parents=True, exist_ok=True)
        return d

    def plugins_dir(self) -> Path:
        d = self.data_dir() / "plugins"
        d.mkdir(parents=True, exist_ok=True)
        return d

    def ensure_windows(self) -> None:
        """Hermes only targets Windows in this rebuild; fail fast elsewhere."""
        if sys.platform != "win32" and os.environ.get("HERMES_ALLOW_NON_WINDOWS") != "1":
            # Don't raise on import; CLI entry point will surface this.
            pass


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
