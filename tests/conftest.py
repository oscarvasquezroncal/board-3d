from __future__ import annotations

import pytest


@pytest.fixture(autouse=True)
def _env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("NEONBOARD_HOST", "127.0.0.1")
    monkeypatch.setenv("NEONBOARD_PORT", "8000")
