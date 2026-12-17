import pytest

from arxiv_insights.domain.errors import InvalidSearchCriteriaError
from arxiv_insights.domain.search import SearchCriteria, SortCriterion
from arxiv_insights.infrastructure.arxiv.query_builder import build_query_params, build_search_query


def test_single_keyword() -> None:
    assert build_search_query(SearchCriteria("6g")) == "all:6g"


def test_all_keywords_are_required() -> None:
    assert build_search_query(SearchCriteria("6g satellite")) == "all:6g AND all:satellite"


def test_year_is_filtered_server_side() -> None:
    query = build_search_query(SearchCriteria("6g", year=2023))
    assert query == "all:6g AND submittedDate:[202301010000 TO 202312312359]"


def test_query_syntax_characters_are_removed() -> None:
    assert build_search_query(SearchCriteria('"6g" (ris)')) == "all:6g AND all:ris"


def test_keywords_made_only_of_syntax_characters_are_rejected() -> None:
    with pytest.raises(InvalidSearchCriteriaError):
        build_search_query(SearchCriteria("() []"))


def test_query_params() -> None:
    criteria = SearchCriteria("6g", max_results=25, sort_by=SortCriterion.SUBMITTED_DATE)

    assert build_query_params(criteria) == {
        "search_query": "all:6g",
        "start": 0,
        "max_results": 25,
        "sortBy": "submittedDate",
        "sortOrder": "descending",
    }
