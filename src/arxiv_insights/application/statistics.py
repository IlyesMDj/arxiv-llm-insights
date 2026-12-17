"""Indicateurs calculés sur un ensemble d'articles (fonctions pures)."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable

from arxiv_insights.domain.article import Article


def count_by_year(articles: Iterable[Article]) -> dict[int, int]:
    """Nombre d'articles par année de publication, trié par année."""
    counts = Counter(article.year for article in articles)
    return dict(sorted(counts.items()))


def top_keywords(articles: Iterable[Article], limit: int = 15) -> list[tuple[str, int]]:
    """Mots-clés LLM les plus fréquents (insensible à la casse, une fois par article)."""
    counts: Counter[str] = Counter()
    labels: dict[str, str] = {}
    for article in articles:
        if article.insights is None:
            continue
        for keyword in article.insights.keywords:
            labels.setdefault(keyword.casefold(), keyword)
        counts.update({keyword.casefold() for keyword in article.insights.keywords})
    ranked = sorted(counts.items(), key=lambda item: (-item[1], labels[item[0]].casefold()))
    return [(labels[key], count) for key, count in ranked[:limit]]


def corpus_text(articles: Iterable[Article]) -> str:
    """Titres et résumés concaténés, pour le nuage de mots."""
    return " ".join(f"{article.title} {article.abstract}" for article in articles)
