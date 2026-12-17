"""Abstraction HTTP, son implémentation ``requests`` et un décorateur de nouvelles tentatives.

Les adaptateurs (arXiv, LLM) dépendent du protocole ``HttpClient`` et non de ``requests`` :
on peut les tester avec un faux client et changer de bibliothèque HTTP sans les modifier.
"""

from __future__ import annotations

import json
import logging
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Any, Protocol

import requests

DEFAULT_USER_AGENT = "arxiv-llm-insights/1.0"


class HttpTransportError(Exception):
    """Échec réseau : connexion impossible, délai dépassé, etc."""


@dataclass(frozen=True, slots=True)
class HttpRequest:
    method: str
    url: str
    params: Mapping[str, str | int] = field(default_factory=dict)
    # repr=False : les en-têtes contiennent la clé API, qui ne doit jamais apparaître dans un log.
    headers: Mapping[str, str] = field(default_factory=dict, repr=False)
    json_body: Mapping[str, Any] | None = field(default=None, repr=False)


@dataclass(frozen=True, slots=True)
class HttpResponse:
    status_code: int
    body: bytes
    headers: Mapping[str, str] = field(default_factory=dict)
    encoding: str = "utf-8"

    @property
    def ok(self) -> bool:
        return 200 <= self.status_code < 300

    @property
    def text(self) -> str:
        return self.body.decode(self.encoding, errors="replace")

    def json(self) -> Any:
        return json.loads(self.body)

    def header(self, name: str) -> str | None:
        """Lit un en-tête sans tenir compte de la casse."""
        wanted = name.lower()
        return next((value for key, value in self.headers.items() if key.lower() == wanted), None)


class HttpClient(Protocol):
    def send(self, request: HttpRequest) -> HttpResponse:
        """:raises HttpTransportError: en cas d'échec réseau."""
        ...


class RequestsHttpClient:
    """Implémentation de ``HttpClient`` basée sur ``requests`` (sûre entre threads)."""

    def __init__(
        self, *, timeout_seconds: float = 30.0, user_agent: str = DEFAULT_USER_AGENT
    ) -> None:
        self._timeout = timeout_seconds
        self._user_agent = user_agent

    def send(self, request: HttpRequest) -> HttpResponse:
        headers = {"User-Agent": self._user_agent, **request.headers}
        try:
            response = requests.request(
                request.method,
                request.url,
                params=dict(request.params) or None,
                headers=headers,
                json=request.json_body,
                timeout=self._timeout,
            )
        except requests.RequestException as error:
            raise HttpTransportError(f"{request.method} {request.url} : {error}") from error
        return HttpResponse(
            status_code=response.status_code,
            body=response.content,
            headers=dict(response.headers),
            encoding=response.encoding or "utf-8",
        )


class RetryingHttpClient:
    """Décorateur qui rejoue une requête en cas d'échec temporaire.

    Sont rejoués : les erreurs réseau, le statut 429 (limite de débit) et les erreurs 5xx.
    Le délai suit l'en-tête ``Retry-After`` s'il est présent, sinon un backoff exponentiel.
    """

    RETRYABLE_STATUSES = frozenset({429, 500, 502, 503, 504})

    def __init__(
        self,
        inner: HttpClient,
        *,
        max_attempts: int = 4,
        base_delay_seconds: float = 1.0,
        max_delay_seconds: float = 30.0,
        sleep: Callable[[float], None] = time.sleep,
        logger: logging.Logger | None = None,
    ) -> None:
        if max_attempts < 1:
            raise ValueError("max_attempts doit être supérieur ou égal à 1.")
        self._inner = inner
        self._max_attempts = max_attempts
        self._base_delay = base_delay_seconds
        self._max_delay = max_delay_seconds
        self._sleep = sleep
        self._logger = logger or logging.getLogger(__name__)

    def send(self, request: HttpRequest) -> HttpResponse:
        attempt = 1
        while True:
            try:
                response = self._inner.send(request)
            except HttpTransportError as error:
                if attempt >= self._max_attempts:
                    raise
                delay, reason = self._backoff(attempt), str(error)
            else:
                if response.status_code not in self.RETRYABLE_STATUSES:
                    return response
                if attempt >= self._max_attempts:
                    return response
                delay = self._retry_after(response) or self._backoff(attempt)
                reason = f"HTTP {response.status_code}"

            self._logger.warning(
                "%s %s : %s, nouvelle tentative %d/%d dans %.1f s",
                request.method,
                request.url,
                reason,
                attempt + 1,
                self._max_attempts,
                delay,
            )
            self._sleep(delay)
            attempt += 1

    def _backoff(self, attempt: int) -> float:
        return min(self._base_delay * 2 ** (attempt - 1), self._max_delay)

    def _retry_after(self, response: HttpResponse) -> float | None:
        value = response.header("Retry-After")
        if value is None:
            return None
        try:
            return min(max(float(value), 0.0), self._max_delay)
        except ValueError:
            return None
