import csv
import io

import pandas as pd

from arxiv_insights.application.table import ARTICLE_COLUMNS
from arxiv_insights.infrastructure.export import CsvArticleExporter, ExcelArticleExporter
from tests.factories import make_article, make_insights

ARTICLES = [
    make_article(arxiv_id="a", title="Élévation 6G", insights=make_insights(keywords=("6G",))),
    make_article(arxiv_id="b"),
]


def test_excel_export_round_trip() -> None:
    content = ExcelArticleExporter(sheet_name="Feuille1").export(ARTICLES)

    frame = pd.read_excel(io.BytesIO(content), sheet_name="Feuille1")

    assert tuple(frame.columns) == ARTICLE_COLUMNS
    assert frame["Document"].tolist() == ["a", "b"]
    assert frame.loc[0, "Title"] == "Élévation 6G"
    assert frame.loc[0, "Keywords"] == "6G"


def test_excel_export_of_no_article_keeps_the_header() -> None:
    frame = pd.read_excel(io.BytesIO(ExcelArticleExporter().export([])))
    assert tuple(frame.columns) == ARTICLE_COLUMNS
    assert frame.empty


def test_csv_export_is_utf8_with_bom_for_excel() -> None:
    content = CsvArticleExporter().export(ARTICLES)

    assert content.startswith(b"\xef\xbb\xbf")
    rows = list(csv.DictReader(io.StringIO(content.decode("utf-8-sig"))))
    assert [row["Document"] for row in rows] == ["a", "b"]
    assert rows[0]["Title"] == "Élévation 6G"


def test_exporters_describe_their_format() -> None:
    assert ExcelArticleExporter.file_extension == ".xlsx"
    assert CsvArticleExporter.file_extension == ".csv"
    assert CsvArticleExporter.media_type == "text/csv"
