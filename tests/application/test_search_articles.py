import time

import pytest

from arxiv_insights.application.search_articles import SearchArticles
from arxiv_insights.domain.article import Article, ArticleInsights
from arxiv_insights.domain.errors import ArticleSourceError
from arxiv_insights.domain.search import SearchCriteria
from tests.doubles import FakeArticleSource, FakeInsightExtractor
from tests.factories import make_article, make_insights

CRITERIA = SearchCriteria("6g", max_results=5)


def _articles(count: int) -> list[Article]:
    return [make_article(arxiv_id=f"2401.0000{i}v1") for i in range(count)]


def test_without_extractor_articles_are_returned_unanalyzed() -> None:
    source = FakeArticleSource(_articles(2))

    report = SearchArticles(source).execute(CRITERIA)

    assert source.received == [CRITERIA]
    assert report.criteria == CRITERIA
    assert not report.enrichment_enabled
    assert [a.arxiv_id for a in report.articles] == ["2401.00000v1", "2401.00001v1"]
    assert report.analyzed_count == 0


def test_every_article_is_analyzed_by_the_extractor() -> None:
    report = SearchArticles(FakeArticleSource(_articles(3)), FakeInsightExtractor()).execute(
        CRITERIA
    )

    assert report.enrichment_enabled
    assert report.analyzed_count == 3
    assert report.failed_ids == ()
    assert report.articles[1].insights is not None
    assert report.articles[1].insights.summary == "Summary of 2401.00001v1"


def test_source_order_is_preserved_even_when_analyses_finish_out_of_order() -> None:
    class SlowFirstExtractor:
        def extract(self, article: Article) -> ArticleInsights:
            # Le premier article est le plus lent : il termine en dernier.
            time.sleep(0.05 if article.arxiv_id.endswith("0v1") else 0)
            return make_insights(summary=article.arxiv_id)

    articles = _articles(4)
    report = SearchArticles(
        FakeArticleSource(articles), SlowFirstExtractor(), max_workers=4
    ).execute(CRITERIA)

    assert [a.arxiv_id for a in report.articles] == [a.arxiv_id for a in articles]
    assert all(a.insights and a.insights.summary == a.arxiv_id for a in report.articles)


def test_a_failed_analysis_does_not_stop_the_others() -> None:
    extractor = FakeInsightExtractor(failing_ids=("2401.00001v1",))

    report = SearchArticles(FakeArticleSource(_articles(3)), extractor).execute(CRITERIA)

    assert report.failed_ids == ("2401.00001v1",)
    assert report.analyzed_count == 2
    assert report.articles[1].insights is None
    assert len(report.articles) == 3


def test_progress_is_reported_after_each_analysis() -> None:
    calls: list[tuple[int, int]] = []

    SearchArticles(FakeArticleSource(_articles(3)), FakeInsightExtractor()).execute(
        CRITERIA, on_progress=lambda done, total: calls.append((done, total))
    )

    assert calls == [(1, 3), (2, 3), (3, 3)]


def test_extractor_is_not_called_when_nothing_is_found() -> None:
    extractor = FakeInsightExtractor()

    report = SearchArticles(FakeArticleSource([]), extractor).execute(CRITERIA)

    assert report.articles == ()
    assert report.enrichment_enabled
    assert extractor.calls == []


def test_source_errors_are_propagated() -> None:
    source = FakeArticleSource(error=ArticleSourceError("arXiv indisponible"))

    with pytest.raises(ArticleSourceError, match="indisponible"):
        SearchArticles(source, FakeInsightExtractor()).execute(CRITERIA)


def test_max_workers_must_be_positive() -> None:
    with pytest.raises(ValueError):
        SearchArticles(FakeArticleSource(), max_workers=0)
