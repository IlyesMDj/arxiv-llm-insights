from datetime import date

import pytest

from arxiv_insights.domain.errors import InvalidSearchCriteriaError
from arxiv_insights.domain.search import (
    FIRST_ARXIV_YEAR,
    MAX_RESULTS_LIMIT,
    SearchCriteria,
    SortCriterion,
)


def test_keywords_are_split_on_whitespace() -> None:
    assert SearchCriteria("  6g   satellite\tnetwork ").terms == ("6g", "satellite", "network")


def test_defaults() -> None:
    criteria = SearchCriteria("6g")
    assert criteria.max_results == 10
    assert criteria.year is None
    assert criteria.sort_by is SortCriterion.RELEVANCE


@pytest.mark.parametrize("keywords", ["", "   ", "\n\t"])
def test_keywords_are_required(keywords: str) -> None:
    with pytest.raises(InvalidSearchCriteriaError, match="obligatoire"):
        SearchCriteria(keywords)


@pytest.mark.parametrize("max_results", [0, -1, MAX_RESULTS_LIMIT + 1])
def test_max_results_out_of_bounds_is_rejected(max_results: int) -> None:
    with pytest.raises(InvalidSearchCriteriaError):
        SearchCriteria("6g", max_results=max_results)


@pytest.mark.parametrize("max_results", [1, MAX_RESULTS_LIMIT])
def test_max_results_bounds_are_accepted(max_results: int) -> None:
    assert SearchCriteria("6g", max_results=max_results).max_results == max_results


@pytest.mark.parametrize("year", [FIRST_ARXIV_YEAR - 1, date.today().year + 1])
def test_year_out_of_bounds_is_rejected(year: int) -> None:
    with pytest.raises(InvalidSearchCriteriaError):
        SearchCriteria("6g", year=year)


def test_invalid_criteria_error_is_also_a_value_error() -> None:
    with pytest.raises(ValueError):
        SearchCriteria("")
