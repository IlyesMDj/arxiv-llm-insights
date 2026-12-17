"""Erreurs métier. Les couches externes traduisent leurs erreurs techniques vers celles-ci."""


class ArxivInsightsError(Exception):
    """Racine de toutes les erreurs de l'application."""


class InvalidSearchCriteriaError(ArxivInsightsError, ValueError):
    """Les critères de recherche ne respectent pas les règles métier."""


class ArticleSourceError(ArxivInsightsError):
    """La source d'articles est indisponible ou a renvoyé une réponse inexploitable."""


class InsightExtractionError(ArxivInsightsError):
    """Le LLM n'a pas pu produire d'analyse exploitable pour un article."""
