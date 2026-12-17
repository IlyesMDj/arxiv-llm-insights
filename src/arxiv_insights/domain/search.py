"""Critères de recherche et règles de validation associées."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from enum import Enum

from arxiv_insights.domain.errors import InvalidSearchCriteriaError

FIRST_ARXIV_YEAR = 1991
MAX_RESULTS_LIMIT = 200


class SortCriterion(str, Enum):
    """Ordre de tri des résultats proposé par arXiv."""

    RELEVANCE = "relevance"
    SUBMITTED_DATE = "submittedDate"
    LAST_UPDATED_DATE = "lastUpdatedDate"


@dataclass(frozen=True, slots=True)
class SearchCriteria:
    """Recherche d'articles : tous les mots-clés doivent apparaître dans l'article."""

    keywords: str
    max_results: int = 10
    year: int | None = None
    sort_by: SortCriterion = SortCriterion.RELEVANCE

    def __post_init__(self) -> None:
        if not self.terms:
            raise InvalidSearchCriteriaError("Le mot-clé de recherche est obligatoire.")
        if not 1 <= self.max_results <= MAX_RESULTS_LIMIT:
            raise InvalidSearchCriteriaError(
                f"Le nombre d'articles doit être compris entre 1 et {MAX_RESULTS_LIMIT}."
            )
        if self.year is not None and not FIRST_ARXIV_YEAR <= self.year <= date.today().year:
            raise InvalidSearchCriteriaError(
                f"L'année doit être comprise entre {FIRST_ARXIV_YEAR} et {date.today().year}."
            )

    @property
    def terms(self) -> tuple[str, ...]:
        """Mots-clés individuels (séparés par des espaces)."""
        return tuple(self.keywords.split())
