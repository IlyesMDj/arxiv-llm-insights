from dataclasses import FrozenInstanceError
from datetime import date

import pytest

from tests.factories import make_article, make_insights


def test_year_is_taken_from_publication_date() -> None:
    assert make_article(published=date(2021, 9, 29)).year == 2021


def test_with_insights_returns_an_enriched_copy_and_keeps_the_original() -> None:
    article = make_article()
    insights = make_insights()

    enriched = article.with_insights(insights)

    assert enriched.insights == insights
    assert enriched.is_analyzed
    assert article.insights is None
    assert not article.is_analyzed
    assert enriched.arxiv_id == article.arxiv_id


def test_article_is_immutable() -> None:
    article = make_article()
    with pytest.raises(FrozenInstanceError):
        article.title = "Autre titre"  # type: ignore[misc]


@pytest.mark.parametrize("field", ["arxiv_id", "title"])
def test_blank_identifier_or_title_is_rejected(field: str) -> None:
    with pytest.raises(ValueError):
        make_article(**{field: "   "})
