"""Fabriques d'objets du domaine pour les tests."""

from __future__ import annotations

from datetime import date
from typing import Any

from arxiv_insights.domain.article import Article, ArticleInsights


def make_insights(**overrides: Any) -> ArticleInsights:
    values: dict[str, Any] = {
        "keywords": ("6G", "Machine Learning"),
        "summary": "A short summary.",
        "problem": "A problem.",
        "solution": "A solution.",
        "topic": "This topic covers 6G networks.",
    }
    values.update(overrides)
    return ArticleInsights(**values)


def make_article(**overrides: Any) -> Article:
    values: dict[str, Any] = {
        "arxiv_id": "2401.00001v1",
        "title": "Towards 6G networks",
        "authors": ("Alice Martin", "Bob Durand"),
        "published": date(2024, 1, 15),
        "abstract": "We study 6G networks.",
        "abstract_url": "http://arxiv.org/abs/2401.00001v1",
        "pdf_url": "http://arxiv.org/pdf/2401.00001v1",
        "doi_url": None,
        "primary_category": "cs.NI",
        "insights": None,
    }
    values.update(overrides)
    return Article(**values)
