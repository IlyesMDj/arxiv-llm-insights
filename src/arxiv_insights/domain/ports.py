"""Ports du domaine : contrats que l'infrastructure doit implémenter (inversion des dépendances)."""

from __future__ import annotations

from typing import Protocol

from arxiv_insights.domain.article import Article, ArticleInsights
from arxiv_insights.domain.search import SearchCriteria


class ArticleSource(Protocol):
    """Fournit les articles correspondant à des critères de recherche."""

    def search(self, criteria: SearchCriteria) -> list[Article]:
        """Renvoie les articles trouvés.

        :raises ArticleSourceError: si la source est indisponible ou sa réponse illisible.
        """
        ...


class InsightExtractor(Protocol):
    """Produit l'analyse d'un article (mots-clés, synthèse, problème, solution, thème)."""

    def extract(self, article: Article) -> ArticleInsights:
        """Analyse un article.

        :raises InsightExtractionError: si aucune analyse exploitable n'a pu être produite.
        """
        ...
