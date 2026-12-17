from datetime import date

import pytest

from arxiv_insights.application.filters import ArticleFilter
from tests.factories import make_article, make_insights

ARTICLE_2023 = make_article(
    arxiv_id="a",
    title="Reconfigurable surfaces",
    authors=("Alice Martin",),
    published=date(2023, 3, 1),
    insights=make_insights(keywords=("RIS", "Beamforming")),
)
ARTICLE_2024 = make_article(
    arxiv_id="b", title="Satellite 6G", authors=("Bob Durand",), published=date(2024, 3, 1)
)
ARTICLES = [ARTICLE_2023, ARTICLE_2024]


def test_default_filter_keeps_everything() -> None:
    assert ArticleFilter().apply(ARTICLES) == ARTICLES


def test_filter_by_years() -> None:
    assert ArticleFilter(years=frozenset({2024})).apply(ARTICLES) == [ARTICLE_2024]


def test_empty_year_selection_keeps_nothing() -> None:
    assert ArticleFilter(years=frozenset()).apply(ARTICLES) == []


@pytest.mark.parametrize("text", ["SATELLITE", "durand", "  6g "])
def test_text_is_searched_in_title_and_authors_ignoring_case(text: str) -> None:
    assert ArticleFilter(text=text).apply(ARTICLES) == [ARTICLE_2024]


def test_text_is_searched_in_llm_keywords() -> None:
    assert ArticleFilter(text="beamforming").apply(ARTICLES) == [ARTICLE_2023]


def test_criteria_are_combined() -> None:
    assert ArticleFilter(years=frozenset({2023}), text="satellite").apply(ARTICLES) == []
