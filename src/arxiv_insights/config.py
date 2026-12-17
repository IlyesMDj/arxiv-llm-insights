"""Configuration lue dans les variables d'environnement (ou un fichier ``.env``).

Aucune clé n'est écrite dans le code : voir ``.env.example``.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass, field

from arxiv_insights.infrastructure.arxiv import DEFAULT_ARXIV_API_URL
from arxiv_insights.infrastructure.llm import DEFAULT_LLM_BASE_URL, DEFAULT_LLM_MODEL

_TRUE_VALUES = frozenset({"1", "true", "yes", "on", "oui"})
_FALSE_VALUES = frozenset({"0", "false", "no", "off", "non"})


class ConfigurationError(ValueError):
    """Une variable d'environnement a une valeur invalide."""


@dataclass(frozen=True, slots=True)
class Settings:
    llm_api_key: str | None = field(default=None, repr=False)
    llm_model: str = DEFAULT_LLM_MODEL
    llm_base_url: str = DEFAULT_LLM_BASE_URL
    llm_json_mode: bool = True
    llm_max_workers: int = 4
    http_timeout_seconds: float = 30.0
    arxiv_api_url: str = DEFAULT_ARXIV_API_URL

    @property
    def llm_enabled(self) -> bool:
        return bool(self.llm_api_key)

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> Settings:
        """:raises ConfigurationError: si une valeur numérique ou booléenne est invalide."""
        env = os.environ if env is None else env
        defaults = cls()
        return cls(
            llm_api_key=_first_non_empty(env, "LLM_API_KEY", "GROQ_API_KEY"),
            llm_model=_first_non_empty(env, "LLM_MODEL") or defaults.llm_model,
            llm_base_url=_first_non_empty(env, "LLM_BASE_URL") or defaults.llm_base_url,
            llm_json_mode=_parse_bool(env, "LLM_JSON_MODE", defaults.llm_json_mode),
            llm_max_workers=_parse_positive_int(env, "LLM_MAX_WORKERS", defaults.llm_max_workers),
            http_timeout_seconds=_parse_positive_float(
                env, "HTTP_TIMEOUT_SECONDS", defaults.http_timeout_seconds
            ),
            arxiv_api_url=_first_non_empty(env, "ARXIV_API_URL") or defaults.arxiv_api_url,
        )


def _first_non_empty(env: Mapping[str, str], *names: str) -> str | None:
    return next((value.strip() for name in names if (value := env.get(name, "")).strip()), None)


def _parse_bool(env: Mapping[str, str], name: str, default: bool) -> bool:
    raw = _first_non_empty(env, name)
    if raw is None:
        return default
    if raw.lower() in _TRUE_VALUES:
        return True
    if raw.lower() in _FALSE_VALUES:
        return False
    raise ConfigurationError(f"{name} doit valoir true ou false (reçu : {raw!r}).")


def _parse_positive_int(env: Mapping[str, str], name: str, default: int) -> int:
    raw = _first_non_empty(env, name)
    if raw is None:
        return default
    try:
        value = int(raw)
    except ValueError:
        value = 0
    if value < 1:
        raise ConfigurationError(f"{name} doit être un entier positif (reçu : {raw!r}).")
    return value


def _parse_positive_float(env: Mapping[str, str], name: str, default: float) -> float:
    raw = _first_non_empty(env, name)
    if raw is None:
        return default
    try:
        value = float(raw)
    except ValueError:
        value = 0.0
    if value <= 0:
        raise ConfigurationError(f"{name} doit être un nombre positif (reçu : {raw!r}).")
    return value
