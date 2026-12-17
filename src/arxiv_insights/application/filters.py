"""Filtrage des articles affichés (années, texte libre)."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from arxiv_insights.domain.article import Article


@dataclass(frozen=True, slots=True)
class ArticleFilter:
    """Filtre combinant années de publication et recherche textuelle.

    ``years`` à ``None`` signifie « toutes les années ». Le texte est cherché, sans tenir
    compte de la casse, dans le titre, les auteurs et les mots-clés du LLM.
    """

    years: frozenset[int] | None = None
    text: str = ""

    def matches(self, article: Article) -> bool:
        return self._matches_year(article) and self._matches_text(article)

    def apply(self, articles: Iterable[Article]) -> list[Article]:
        return [article for article in articles if self.matches(article)]

    def _matches_year(self, article: Article) -> bool:
        return self.years is None or article.year in self.years

    def _matches_text(self, article: Article) -> bool:
        needle = self.text.strip().casefold()
        if not needle:
            return True
        keywords = article.insights.keywords if article.insights else ()
        haystack = " ".join((article.title, *article.authors, *keywords)).casefold()
        return needle in haystack
