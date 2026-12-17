"""Couche domaine : entités, règles métier et ports. Aucune dépendance technique."""

from arxiv_insights.domain.article import Article, ArticleInsights
from arxiv_insights.domain.errors import (
    ArticleSourceError,
    ArxivInsightsError,
    InsightExtractionError,
    InvalidSearchCriteriaError,
)
from arxiv_insights.domain.ports import ArticleSource, InsightExtractor
from arxiv_insights.domain.search import SearchCriteria, SortCriterion

__all__ = [
    "Article",
    "ArticleInsights",
    "ArticleSource",
    "ArticleSourceError",
    "ArxivInsightsError",
    "InsightExtractionError",
    "InsightExtractor",
    "InvalidSearchCriteriaError",
    "SearchCriteria",
    "SortCriterion",
]
