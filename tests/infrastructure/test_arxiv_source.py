import pytest

from arxiv_insights.domain.errors import ArticleSourceError
from arxiv_insights.domain.search import SearchCriteria
from arxiv_insights.infrastructure.arxiv.arxiv_source import ArxivArticleSource
from arxiv_insights.infrastructure.http import HttpResponse, HttpTransportError
from tests.doubles import FakeHttpClient


def test_search_queries_the_api_and_parses_the_feed(arxiv_feed: bytes) -> None:
    http = FakeHttpClient(HttpResponse(200, arxiv_feed))
    source = ArxivArticleSource(http, api_url="https://arxiv.test/api/query")

    articles = source.search(SearchCriteria("6g satellite", max_results=3))

    assert len(articles) == 2
    [request] = http.requests
    assert request.method == "GET"
    assert request.url == "https://arxiv.test/api/query"
    assert request.params["search_query"] == "all:6g AND all:satellite"
    assert request.params["max_results"] == 3


def test_http_error_status_is_reported() -> None:
    source = ArxivArticleSource(FakeHttpClient(HttpResponse(503, b"")))

    with pytest.raises(ArticleSourceError, match="503"):
        source.search(SearchCriteria("6g"))


def test_network_failure_is_reported() -> None:
    source = ArxivArticleSource(FakeHttpClient(HttpTransportError("timeout")))

    with pytest.raises(ArticleSourceError, match="injoignable"):
        source.search(SearchCriteria("6g"))
