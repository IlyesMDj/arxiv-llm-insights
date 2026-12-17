"""Implémentation du port ``ArticleSource`` via l'API publique d'arXiv."""

from __future__ import annotations

from arxiv_insights.domain.article import Article
from arxiv_insights.domain.errors import ArticleSourceError
from arxiv_insights.domain.search import SearchCriteria
from arxiv_insights.infrastructure.arxiv.atom_parser import AtomFeedParser
from arxiv_insights.infrastructure.arxiv.query_builder import build_query_params
from arxiv_insights.infrastructure.http import HttpClient, HttpRequest, HttpTransportError

DEFAULT_ARXIV_API_URL = "https://export.arxiv.org/api/query"


class ArxivArticleSource:
    """Recherche des articles sur arXiv (une seule requête par recherche)."""

    def __init__(
        self,
        http: HttpClient,
        *,
        api_url: str = DEFAULT_ARXIV_API_URL,
        parser: AtomFeedParser | None = None,
    ) -> None:
        self._http = http
        self._api_url = api_url
        self._parser = parser or AtomFeedParser()

    def search(self, criteria: SearchCriteria) -> list[Article]:
        request = HttpRequest("GET", self._api_url, params=build_query_params(criteria))
        try:
            response = self._http.send(request)
        except HttpTransportError as error:
            raise ArticleSourceError(f"API arXiv injoignable : {error}") from error
        if not response.ok:
            raise ArticleSourceError(
                f"L'API arXiv a répondu avec le statut HTTP {response.status_code}."
            )
        return self._parser.parse(response.body)
