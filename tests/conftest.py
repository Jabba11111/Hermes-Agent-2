import tempfile
from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def _isolated_hermes_home(monkeypatch):
    """Give every test a clean %LOCALAPPDATA%\\Hermes-equivalent."""
    tmp = Path(tempfile.mkdtemp(prefix="hermes-test-"))
    monkeypatch.setenv("HERMES_HOME", str(tmp))
    monkeypatch.setenv("HERMES_ALLOW_NON_WINDOWS", "1")
    monkeypatch.setenv("HERMES_MODEL_PROVIDER", "fake")
    # Clear the lru_cache on settings.
    from hermes.config import settings as s

    s.get_settings.cache_clear()
    yield tmp
