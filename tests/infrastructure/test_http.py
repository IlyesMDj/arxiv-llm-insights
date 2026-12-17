from types import SimpleNamespace
from typing import Any

import pytest
import requests

from arxiv_insights.infrastructure import http as http_module
from arxiv_insights.infrastructure.http import (
    HttpRequest,
    HttpResponse,
    HttpTransportError,
    RequestsHttpClient,
    RetryingHttpClient,
)
from tests.doubles import FakeHttpClient

REQUEST = HttpRequest("GET", "https://example.test/resource")


class SleepRecorder:
    def __init__(self) -> None:
        self.delays: list[float] = []

    def __call__(self, seconds: float) -> None:
        self.delays.append(seconds)


def _retrying(inner: FakeHttpClient, sleep: SleepRecorder, **kwargs: Any) -> RetryingHttpClient:
    return RetryingHttpClient(inner, sleep=sleep, **kwargs)


# --- HttpRequest / HttpResponse -----------------------------------------------------------


def test_request_repr_never_shows_headers() -> None:
    request = HttpRequest("POST", "https://x.test", headers={"Authorization": "Bearer secret"})
    assert "secret" not in repr(request)


def test_response_helpers() -> None:
    response = HttpResponse(200, b'{"a": 1}', headers={"Content-Type": "application/json"})

    assert response.ok
    assert response.json() == {"a": 1}
    assert response.text == '{"a": 1}'
    assert response.header("content-type") == "application/json"
    assert response.header("missing") is None
    assert not HttpResponse(404, b"").ok


# --- RetryingHttpClient -------------------------------------------------------------------


def test_success_is_returned_without_waiting() -> None:
    sleep = SleepRecorder()
    response = _retrying(FakeHttpClient(HttpResponse(200, b"ok")), sleep).send(REQUEST)

    assert response.status_code == 200
    assert sleep.delays == []


def test_rate_limit_is_retried_with_exponential_backoff() -> None:
    inner = FakeHttpClient(HttpResponse(429, b""), HttpResponse(503, b""), HttpResponse(200, b""))
    sleep = SleepRecorder()

    response = _retrying(inner, sleep, base_delay_seconds=1.0).send(REQUEST)

    assert response.status_code == 200
    assert sleep.delays == [1.0, 2.0]
    assert len(inner.requests) == 3


def test_retry_after_header_is_honoured() -> None:
    inner = FakeHttpClient(
        HttpResponse(429, b"", headers={"retry-after": "7"}), HttpResponse(200, b"")
    )
    sleep = SleepRecorder()

    _retrying(inner, sleep).send(REQUEST)

    assert sleep.delays == [7.0]


def test_delay_is_capped() -> None:
    inner = FakeHttpClient(
        HttpResponse(429, b"", headers={"Retry-After": "3600"}), HttpResponse(200, b"")
    )
    sleep = SleepRecorder()

    _retrying(inner, sleep, max_delay_seconds=10.0).send(REQUEST)

    assert sleep.delays == [10.0]


def test_last_response_is_returned_when_attempts_are_exhausted() -> None:
    inner = FakeHttpClient(*(HttpResponse(429, b"") for _ in range(3)))

    response = _retrying(inner, SleepRecorder(), max_attempts=3).send(REQUEST)

    assert response.status_code == 429
    assert len(inner.requests) == 3


def test_client_errors_are_not_retried() -> None:
    inner = FakeHttpClient(HttpResponse(401, b""))

    response = _retrying(inner, SleepRecorder()).send(REQUEST)

    assert response.status_code == 401
    assert len(inner.requests) == 1


def test_network_errors_are_retried_then_raised() -> None:
    inner = FakeHttpClient(HttpTransportError("a"), HttpTransportError("b"))

    with pytest.raises(HttpTransportError, match="b"):
        _retrying(inner, SleepRecorder(), max_attempts=2).send(REQUEST)


def test_max_attempts_must_be_positive() -> None:
    with pytest.raises(ValueError):
        RetryingHttpClient(FakeHttpClient(), max_attempts=0)


# --- RequestsHttpClient -------------------------------------------------------------------


def test_requests_client_maps_the_response(monkeypatch: pytest.MonkeyPatch) -> None:
    captured: dict[str, Any] = {}

    def fake_request(method: str, url: str, **kwargs: Any) -> SimpleNamespace:
        captured.update(method=method, url=url, **kwargs)
        return SimpleNamespace(
            status_code=201, content=b"body", headers={"X-Test": "1"}, encoding=None
        )

    monkeypatch.setattr(http_module.requests, "request", fake_request)
    client = RequestsHttpClient(timeout_seconds=5, user_agent="tests/1.0")

    response = client.send(
        HttpRequest("POST", "https://x.test", params={"q": "6g"}, json_body={"k": "v"})
    )

    assert response == HttpResponse(201, b"body", {"X-Test": "1"}, "utf-8")
    assert captured["timeout"] == 5
    assert captured["params"] == {"q": "6g"}
    assert captured["json"] == {"k": "v"}
    assert captured["headers"]["User-Agent"] == "tests/1.0"


def test_requests_client_wraps_network_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    def failing_request(*_args: Any, **_kwargs: Any) -> None:
        raise requests.ConnectionError("refused")

    monkeypatch.setattr(http_module.requests, "request", failing_request)

    with pytest.raises(HttpTransportError, match="refused"):
        RequestsHttpClient().send(REQUEST)
