from arxiv_insights.bootstrap import build_exporters, build_search_use_case
from arxiv_insights.config import Settings


def test_without_api_key_the_search_works_without_llm() -> None:
    assert not build_search_use_case(Settings()).enrichment_enabled


def test_with_api_key_articles_are_analyzed() -> None:
    assert build_search_use_case(Settings(llm_api_key="k")).enrichment_enabled


def test_excel_and_csv_exports_are_available() -> None:
    assert [exporter.file_extension for exporter in build_exporters()] == [".xlsx", ".csv"]
