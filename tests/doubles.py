"""Doublures de test : implémentations en mémoire des ports (aucun accès réseau)."""

from __future__ import annotations

import json
from typing import Any

from arxiv_insights.domain.article import Article, ArticleInsights
from arxiv_insights.domain.errors import InsightExtractionError
from arxiv_insights.domain.search import SearchCriteria
from arxiv_insights.infrastructure.http import HttpRequest, HttpResponse
from tests.factories import make_insights


class FakeHttpClient:
    """Renvoie (ou lève) les réponses programmées, dans l'ordre, et mémorise les requêtes."""

    def __init__(self, *outcomes: HttpResponse | Exception) -> None:
        self._outcomes = list(outcomes)
        self.requests: list[HttpRequest] = []

    def send(self, request: HttpRequest) -> HttpResponse:
        self.requests.append(request)
        outcome = self._outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


def json_response(payload: Any, status_code: int = 200) -> HttpResponse:
    return HttpResponse(status_code, json.dumps(payload).encode("utf-8"))


def chat_response(content: str) -> HttpResponse:
    return json_response({"choices": [{"message": {"role": "assistant", "content": content}}]})


class FakeArticleSource:
    def __init__(self, articles: list[Article] | None = None, error: Exception | None = None):
        self._articles = articles or []
        self._error = error
        self.received: list[SearchCriteria] = []

    def search(self, criteria: SearchCriteria) -> list[Article]:
        self.received.append(criteria)
        if self._error is not None:
            raise self._error
        return list(self._articles)


class FakeInsightExtractor:
    """Analyse tous les articles, sauf ceux dont l'identifiant est dans ``failing_ids``."""

    def __init__(self, failing_ids: tuple[str, ...] = ()) -> None:
        self._failing_ids = failing_ids
        self.calls: list[str] = []

    def extract(self, article: Article) -> ArticleInsights:
        self.calls.append(article.arxiv_id)
        if article.arxiv_id in self._failing_ids:
            raise InsightExtractionError("échec simulé")
        return make_insights(summary=f"Summary of {article.arxiv_id}")
