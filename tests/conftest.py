from __future__ import annotations

from pathlib import Path

import pytest

FIXTURES_DIR = Path(__file__).parent / "fixtures"


@pytest.fixture
def arxiv_feed() -> bytes:
    """Flux Atom arXiv réaliste : 2 entrées valides et 1 entrée incomplète."""
    return (FIXTURES_DIR / "arxiv_feed.xml").read_bytes()


@pytest.fixture(autouse=True)
def _isolated_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    """Aucun test ne doit dépendre d'une clé ou d'une configuration de la machine."""
    for name in (
        "GROQ_API_KEY",
        "LLM_API_KEY",
        "LLM_BASE_URL",
        "LLM_MODEL",
        "LLM_JSON_MODE",
        "LLM_MAX_WORKERS",
        "HTTP_TIMEOUT_SECONDS",
        "ARXIV_API_URL",
    ):
        monkeypatch.delenv(name, raising=False)
