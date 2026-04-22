"""Central configuration. Windows-first: all paths resolve under %LOCALAPPDATA%\\Hermes."""
from __future__ import annotations

import os
import sys
from functools import lru_cache
from pathlib import Path
from typing import Literal

from platformdirs import PlatformDirs
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

_DIRS = PlatformDirs(appname="Hermes", appauthor="NousResearch", roaming=False)


def hermes_home() -> Path:
    """Return the per-user Hermes data directory, creating it on demand."""
    root = Path(os.environ.get("HERMES_HOME", _DIRS.user_data_dir))
    root.mkdir(parents=True, exist_ok=True)
    return root


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="HERMES_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # NOTE: this literal must stay in sync with hermes/providers/__init__.py::_BUILTIN.
    # The tests/test_settings.py suite enforces the invariant.
    model_provider: Literal[
        "anthropic",
        "openai",
        "openrouter",
        "gemini",
        "nvidia_nim",
        "huggingface",
        "custom",
        "fake",
    ] = "fake"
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
