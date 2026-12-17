import csv
import io
from pathlib import Path

import pytest

from arxiv_insights.application.search_articles import SearchArticles
from arxiv_insights.bootstrap import build_exporters
from arxiv_insights.domain.errors import ArticleSourceError
from arxiv_insights.presentation.cli import (
    EXIT_FAILURE,
    EXIT_OK,
    EXIT_USAGE,
    build_parser,
    run,
)
from tests.doubles import FakeArticleSource, FakeInsightExtractor
from tests.factories import make_article

ARTICLES = [
    make_article(arxiv_id="2401.00001v1", title="Towards 6G"),
    make_article(arxiv_id="2401.00002v1", title="RIS for 6G"),
]


def _run(argv: list[str], source: FakeArticleSource, with_llm: bool = True) -> tuple[int, str, str]:
    use_case = SearchArticles(source, FakeInsightExtractor() if with_llm else None)
    out, err = io.StringIO(), io.StringIO()
    code = run(build_parser().parse_args(argv), use_case, build_exporters(), out, err)
    return code, out.getvalue(), err.getvalue()


def test_options_are_parsed() -> None:
    args = build_parser().parse_args(["6g ris", "-n", "5", "-y", "2023", "-s", "submittedDate"])

    assert (args.keywords, args.max_results, args.year, args.sort) == (
        "6g ris",
        5,
        2023,
        "submittedDate",
    )
    assert args.output is None
    assert not args.no_llm


def test_results_are_printed() -> None:
    code, out, err = _run(["6g"], FakeArticleSource(ARTICLES))

    assert code == EXIT_OK
    assert "[1] Towards 6G (2024)" in out
    assert "[2] RIS for 6G (2024)" in out
    assert "Mots-clés : 6G, Machine Learning" in out
    assert "2 article(s) trouvé(s), 2 analysé(s) par le LLM." in out
    assert "Analyse LLM : 2/2" in err


def test_results_are_exported(tmp_path: Path) -> None:
    output = tmp_path / "articles.csv"

    code, out, _ = _run(["6g", "-o", str(output)], FakeArticleSource(ARTICLES), with_llm=False)

    assert code == EXIT_OK
    rows = list(csv.DictReader(io.StringIO(output.read_text(encoding="utf-8-sig"))))
    assert [row["Title"] for row in rows] == ["Towards 6G", "RIS for 6G"]
    assert "exporté(s)" in out


def test_unsupported_output_format_is_refused_before_searching(tmp_path: Path) -> None:
    source = FakeArticleSource(ARTICLES)

    code, _, err = _run(["6g", "-o", str(tmp_path / "articles.pdf")], source)

    assert code == EXIT_USAGE
    assert ".xlsx, .csv" in err
    assert source.received == []


def test_invalid_criteria_are_refused() -> None:
    code, _, err = _run(["6g", "-n", "0"], FakeArticleSource(ARTICLES))

    assert code == EXIT_USAGE
    assert "nombre d'articles" in err


def test_source_failure_is_reported() -> None:
    code, _, err = _run(["6g"], FakeArticleSource(error=ArticleSourceError("arXiv en panne")))

    assert code == EXIT_FAILURE
    assert "arXiv en panne" in err


@pytest.mark.parametrize("argv", [[], ["6g", "-s", "random"]])
def test_invalid_arguments_exit_with_usage_error(argv: list[str]) -> None:
    with pytest.raises(SystemExit) as exit_info:
        build_parser().parse_args(argv)
    assert exit_info.value.code == EXIT_USAGE
