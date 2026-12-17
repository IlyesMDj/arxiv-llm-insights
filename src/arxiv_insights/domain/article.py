"""Entités du domaine : un article arXiv et son analyse par un LLM."""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import date


@dataclass(frozen=True, slots=True)
class ArticleInsights:
    """Analyse d'un article produite par un LLM à partir de son résumé."""

    keywords: tuple[str, ...]
    summary: str
    problem: str
    solution: str
    topic: str


@dataclass(frozen=True, slots=True)
class Article:
    """Article scientifique publié sur arXiv (immuable)."""

    arxiv_id: str
    title: str
    authors: tuple[str, ...]
    published: date
    abstract: str
    abstract_url: str
    pdf_url: str | None = None
    doi_url: str | None = None
    primary_category: str | None = None
    insights: ArticleInsights | None = None

    def __post_init__(self) -> None:
        if not self.arxiv_id.strip():
            raise ValueError("Un article doit avoir un identifiant arXiv.")
        if not self.title.strip():
            raise ValueError("Un article doit avoir un titre.")

    @property
    def year(self) -> int:
        return self.published.year

    @property
    def is_analyzed(self) -> bool:
        return self.insights is not None

    def with_insights(self, insights: ArticleInsights) -> Article:
        """Renvoie une copie de l'article enrichie de l'analyse du LLM."""
        return replace(self, insights=insights)
