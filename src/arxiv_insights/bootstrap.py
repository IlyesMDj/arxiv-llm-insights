"""Composition root : le seul endroit qui assemble les implémentations concrètes."""

from __future__ import annotations

from arxiv_insights.application.ports import ArticleExporter
from arxiv_insights.application.search_articles import SearchArticles
from arxiv_insights.config import Settings
from arxiv_insights.domain.ports import InsightExtractor
from arxiv_insights.infrastructure.arxiv import ArxivArticleSource
from arxiv_insights.infrastructure.export import CsvArticleExporter, ExcelArticleExporter
from arxiv_insights.infrastructure.http import HttpClient, RequestsHttpClient, RetryingHttpClient
from arxiv_insights.infrastructure.llm import ChatCompletionConfig, ChatCompletionInsightExtractor


def build_http_client(settings: Settings) -> HttpClient:
    return RetryingHttpClient(RequestsHttpClient(timeout_seconds=settings.http_timeout_seconds))


def build_insight_extractor(settings: Settings, http: HttpClient) -> InsightExtractor | None:
    """Renvoie ``None`` sans clé API : la recherche fonctionne alors sans analyse LLM."""
    if not settings.llm_api_key:
        return None
    config = ChatCompletionConfig(
        api_key=settings.llm_api_key,
        model=settings.llm_model,
        base_url=settings.llm_base_url,
        json_mode=settings.llm_json_mode,
    )
    return ChatCompletionInsightExtractor(http, config)


def build_search_use_case(settings: Settings) -> SearchArticles:
    http = build_http_client(settings)
    return SearchArticles(
        ArxivArticleSource(http, api_url=settings.arxiv_api_url),
        build_insight_extractor(settings, http),
        max_workers=settings.llm_max_workers,
    )


def build_exporters() -> tuple[ArticleExporter, ...]:
    return (ExcelArticleExporter(), CsvArticleExporter())
