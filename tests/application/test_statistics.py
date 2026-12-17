from datetime import date

from arxiv_insights.application.statistics import corpus_text, count_by_year, top_keywords
from tests.factories import make_article, make_insights


def test_count_by_year_is_sorted_by_year() -> None:
    articles = [
        make_article(arxiv_id="a", published=date(2024, 1, 1)),
        make_article(arxiv_id="b", published=date(2022, 1, 1)),
        make_article(arxiv_id="c", published=date(2024, 6, 1)),
    ]
    assert count_by_year(articles) == {2022: 1, 2024: 2}


def test_count_by_year_of_nothing_is_empty() -> None:
    assert count_by_year([]) == {}


def test_top_keywords_ignores_case_and_keeps_first_spelling() -> None:
    articles = [
        make_article(arxiv_id="a", insights=make_insights(keywords=("6G", "Edge AI"))),
        make_article(arxiv_id="b", insights=make_insights(keywords=("6g", "RIS"))),
        make_article(arxiv_id="c", insights=None),
    ]
    assert top_keywords(articles) == [("6G", 2), ("Edge AI", 1), ("RIS", 1)]


def test_top_keywords_counts_a_keyword_once_per_article() -> None:
    articles = [make_article(insights=make_insights(keywords=("6G", "6g")))]
    assert top_keywords(articles) == [("6G", 1)]


def test_top_keywords_respects_the_limit() -> None:
    articles = [make_article(insights=make_insights(keywords=("a", "b", "c")))]
    assert len(top_keywords(articles, limit=2)) == 2


def test_corpus_text_joins_titles_and_abstracts() -> None:
    articles = [
        make_article(arxiv_id="a", title="Title A", abstract="Abstract A"),
        make_article(arxiv_id="b", title="Title B", abstract="Abstract B"),
    ]
    assert corpus_text(articles) == "Title A Abstract A Title B Abstract B"
