"""Exports des articles en Excel et en CSV, à partir de la vue tabulaire commune."""

from __future__ import annotations

import csv
import io
from collections.abc import Sequence

import pandas as pd

from arxiv_insights.application.table import ARTICLE_COLUMNS, to_rows
from arxiv_insights.domain.article import Article


class ExcelArticleExporter:
    label = "Excel (.xlsx)"
    file_extension = ".xlsx"
    media_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

    def __init__(self, sheet_name: str = "Articles") -> None:
        self._sheet_name = sheet_name

    def export(self, articles: Sequence[Article]) -> bytes:
        frame = pd.DataFrame(to_rows(articles), columns=list(ARTICLE_COLUMNS))
        buffer = io.BytesIO()
        with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
            frame.to_excel(writer, index=False, sheet_name=self._sheet_name)
        return buffer.getvalue()


class CsvArticleExporter:
    label = "CSV (.csv)"
    file_extension = ".csv"
    media_type = "text/csv"

    def export(self, articles: Sequence[Article]) -> bytes:
        buffer = io.StringIO()
        writer = csv.DictWriter(buffer, fieldnames=ARTICLE_COLUMNS)
        writer.writeheader()
        writer.writerows(to_rows(articles))
        # BOM UTF-8 : Excel affiche ainsi correctement les accents à l'ouverture du CSV.
        return buffer.getvalue().encode("utf-8-sig")
