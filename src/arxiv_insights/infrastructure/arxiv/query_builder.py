"""Traduction des critères de recherche du domaine en paramètres de l'API arXiv."""

from __future__ import annotations

import re

from arxiv_insights.domain.errors import InvalidSearchCriteriaError
from arxiv_insights.domain.search import SearchCriteria

# Caractères ayant un sens dans la syntaxe de requête arXiv.
_QUERY_SYNTAX_CHARS = re.compile(r'[()\[\]":]')


def build_search_query(criteria: SearchCriteria) -> str:
    """Construit la requête ``search_query`` : tous les mots-clés (ET) + l'année éventuelle.

    Le filtre par année est appliqué côté serveur (``submittedDate``), ce qui renvoie
    réellement ``max_results`` articles de l'année au lieu de filtrer après coup.
    """
    terms = [_QUERY_SYNTAX_CHARS.sub("", term) for term in criteria.terms]
    clauses = [f"all:{term}" for term in terms if term]
    if not clauses:
        raise InvalidSearchCriteriaError("Le mot-clé ne contient aucun terme exploitable.")
    if criteria.year is not None:
        clauses.append(f"submittedDate:[{criteria.year}01010000 TO {criteria.year}12312359]")
    return " AND ".join(clauses)


def build_query_params(criteria: SearchCriteria) -> dict[str, str | int]:
    return {
        "search_query": build_search_query(criteria),
        "start": 0,
        "max_results": criteria.max_results,
        "sortBy": criteria.sort_by.value,
        "sortOrder": "descending",
    }
