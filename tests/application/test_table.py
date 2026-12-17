from datetime import date

from arxiv_insights.application.table import ARTICLE_COLUMNS, to_row, to_rows
from tests.factories import make_article, make_insights


def test_row_contains_exactly_the_table_columns() -> None:
    assert tuple(to_row(make_article())) == ARTICLE_COLUMNS


def test_row_of_an_analyzed_article() -> None:
    article = make_article(
        published=date(2021, 9, 29),
        doi_url="https://doi.org/10.1/x",
        insights=make_insights(keywords=("6G", "AI"), problem="Latency"),
    )

    row = to_row(article)

    assert row["Document"] == "2401.00001v1"
    assert row["Authors"] == "Alice Martin, Bob Durand"
    assert row["Pub_Date"] == "29/09/2021"
    assert row["Year"] == 2021
    assert row["Keywords"] == "6G, AI"
    assert row["Problem"] == "Latency"
    assert row["DOI"] == "https://doi.org/10.1/x"


def test_row_of_an_unanalyzed_article_has_empty_llm_columns() -> None:
    row = to_row(make_article(pdf_url=None, primary_category=None))

    for column in ("Keywords", "Summary", "Problem", "Solution", "Topic", "PDF", "DOI", "Category"):
        assert row[column] == ""


def test_to_rows_keeps_order() -> None:
    articles = [make_article(arxiv_id="b"), make_article(arxiv_id="a")]
    assert [row["Document"] for row in to_rows(articles)] == ["b", "a"]
