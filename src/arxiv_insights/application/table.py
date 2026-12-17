"""Vue tabulaire des articles, partagée par l'affichage et les exports."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Final

from arxiv_insights.domain.article import Article

ARTICLE_COLUMNS: Final[tuple[str, ...]] = (
    "Document",
    "Title",
    "Authors",
    "Pub_Date",
    "Year",
    "Category",
    "Abstract",
    "Keywords",
    "Summary",
    "Problem",
    "Solution",
    "Topic",
    "URL",
    "PDF",
    "DOI",
)

Row = dict[str, str | int]


def to_row(article: Article) -> Row:
    """Convertit un article en ligne de tableau (colonnes de ``ARTICLE_COLUMNS``)."""
    insights = article.insights
    return {
        "Document": article.arxiv_id,
        "Title": article.title,
        "Authors": ", ".join(article.authors),
        "Pub_Date": article.published.strftime("%d/%m/%Y"),
        "Year": article.year,
        "Category": article.primary_category or "",
        "Abstract": article.abstract,
        "Keywords": ", ".join(insights.keywords) if insights else "",
        "Summary": insights.summary if insights else "",
        "Problem": insights.problem if insights else "",
        "Solution": insights.solution if insights else "",
        "Topic": insights.topic if insights else "",
        "URL": article.abstract_url,
        "PDF": article.pdf_url or "",
        "DOI": article.doi_url or "",
    }


def to_rows(articles: Iterable[Article]) -> list[Row]:
    return [to_row(article) for article in articles]
