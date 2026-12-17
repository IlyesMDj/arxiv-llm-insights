"""Interface en ligne de commande : ``arxiv-insights "6g satellite" -n 10 -o articles.xlsx``."""

from __future__ import annotations

import argparse
import logging
import sys
from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path
from typing import TextIO

from dotenv import find_dotenv, load_dotenv

from arxiv_insights.application.ports import ArticleExporter
from arxiv_insights.application.search_articles import (
    ProgressCallback,
    SearchArticles,
    SearchReport,
)
from arxiv_insights.bootstrap import build_exporters, build_search_use_case
from arxiv_insights.config import ConfigurationError, Settings
from arxiv_insights.domain.errors import ArticleSourceError, InvalidSearchCriteriaError
from arxiv_insights.domain.search import SearchCriteria, SortCriterion

EXIT_OK = 0
EXIT_FAILURE = 1
EXIT_USAGE = 2


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="arxiv-insights",
        description="Recherche des articles sur arXiv et les fait analyser par un LLM.",
    )
    parser.add_argument("keywords", help='mots-clés, tous obligatoires (ex. "6g satellite")')
    parser.add_argument("-n", "--max-results", type=int, default=10, help="défaut : 10")
    parser.add_argument("-y", "--year", type=int, help="année de publication")
    parser.add_argument(
        "-s",
        "--sort",
        choices=[criterion.value for criterion in SortCriterion],
        default=SortCriterion.RELEVANCE.value,
        help="ordre des résultats (défaut : relevance)",
    )
    parser.add_argument("-o", "--output", type=Path, help="fichier d'export (.xlsx ou .csv)")
    parser.add_argument("--no-llm", action="store_true", help="ne pas analyser les articles")
    parser.add_argument("-v", "--verbose", action="store_true", help="journalisation détaillée")
    return parser


def run(
    args: argparse.Namespace,
    use_case: SearchArticles,
    exporters: Sequence[ArticleExporter],
    out: TextIO,
    err: TextIO,
) -> int:
    """Exécute la commande. Séparé de ``main`` pour être testable sans réseau."""
    exporter = None
    if args.output is not None:
        exporter = _exporter_for(args.output, exporters)
        if exporter is None:
            supported = ", ".join(e.file_extension for e in exporters)
            print(f"Erreur : format de sortie non pris en charge ({supported}).", file=err)
            return EXIT_USAGE

    try:
        criteria = SearchCriteria(
            args.keywords, args.max_results, args.year, SortCriterion(args.sort)
        )
    except InvalidSearchCriteriaError as error:
        print(f"Erreur : {error}", file=err)
        return EXIT_USAGE

    try:
        report = use_case.execute(criteria, on_progress=_progress_printer(err))
    except ArticleSourceError as error:
        print(f"Erreur : {error}", file=err)
        return EXIT_FAILURE

    _print_report(report, out)
    if exporter is not None:
        args.output.write_bytes(exporter.export(report.articles))
        print(f"\n{len(report.articles)} article(s) exporté(s) dans {args.output}", file=out)
    return EXIT_OK


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    logging.basicConfig(
        level=logging.INFO if args.verbose else logging.WARNING,
        format="%(levelname)s %(name)s : %(message)s",
    )
    load_dotenv(find_dotenv(usecwd=True))
    try:
        settings = Settings.from_env()
    except ConfigurationError as error:
        print(f"Erreur de configuration : {error}", file=sys.stderr)
        return EXIT_USAGE

    if args.no_llm:
        settings = replace(settings, llm_api_key=None)
    elif not settings.llm_enabled:
        print(
            "Aucune clé LLM (GROQ_API_KEY ou LLM_API_KEY) : les articles ne seront pas analysés.",
            file=sys.stderr,
        )
    return run(args, build_search_use_case(settings), build_exporters(), sys.stdout, sys.stderr)


def _exporter_for(path: Path, exporters: Sequence[ArticleExporter]) -> ArticleExporter | None:
    suffix = path.suffix.lower()
    return next((e for e in exporters if e.file_extension == suffix), None)


def _progress_printer(err: TextIO) -> ProgressCallback:
    def on_progress(done: int, total: int) -> None:
        print(f"\rAnalyse LLM : {done}/{total}", end="\n" if done == total else "", file=err)

    return on_progress


def _print_report(report: SearchReport, out: TextIO) -> None:
    for position, article in enumerate(report.articles, start=1):
        print(f"\n[{position}] {article.title} ({article.year})", file=out)
        print(f"    {article.abstract_url}", file=out)
        if article.insights is not None:
            print(f"    Mots-clés : {', '.join(article.insights.keywords)}", file=out)
            print(f"    Synthèse  : {article.insights.summary}", file=out)

    summary = f"\n{len(report.articles)} article(s) trouvé(s)"
    if report.enrichment_enabled:
        summary += f", {report.analyzed_count} analysé(s) par le LLM"
        if report.failed_ids:
            summary += f", échec pour : {', '.join(report.failed_ids)}"
    print(summary + ".", file=out)
