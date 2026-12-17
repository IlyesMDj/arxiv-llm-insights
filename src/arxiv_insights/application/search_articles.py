"""Cas d'utilisation principal : rechercher des articles puis les faire analyser par un LLM."""

from __future__ import annotations

import logging
from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass

from arxiv_insights.domain.article import Article
from arxiv_insights.domain.errors import InsightExtractionError
from arxiv_insights.domain.ports import ArticleSource, InsightExtractor
from arxiv_insights.domain.search import SearchCriteria

ProgressCallback = Callable[[int, int], None]
"""Appelée avec (articles analysés, total) après chaque analyse, depuis le thread appelant."""


@dataclass(frozen=True, slots=True)
class SearchReport:
    """Résultat d'une recherche : articles trouvés et bilan de l'analyse LLM."""

    criteria: SearchCriteria
    articles: tuple[Article, ...]
    enrichment_enabled: bool
    failed_ids: tuple[str, ...] = ()

    @property
    def analyzed_count(self) -> int:
        return sum(article.is_analyzed for article in self.articles)


class SearchArticles:
    """Recherche des articles puis, si un extracteur est fourni, les analyse en parallèle.

    L'échec de l'analyse d'un article n'interrompt pas les autres : l'article est conservé
    sans analyse et son identifiant est signalé dans le rapport.
    """

    def __init__(
        self,
        source: ArticleSource,
        extractor: InsightExtractor | None = None,
        *,
        max_workers: int = 4,
        logger: logging.Logger | None = None,
    ) -> None:
        if max_workers < 1:
            raise ValueError("max_workers doit être supérieur ou égal à 1.")
        self._source = source
        self._extractor = extractor
        self._max_workers = max_workers
        self._logger = logger or logging.getLogger(__name__)

    @property
    def enrichment_enabled(self) -> bool:
        return self._extractor is not None

    def execute(
        self, criteria: SearchCriteria, on_progress: ProgressCallback | None = None
    ) -> SearchReport:
        """:raises ArticleSourceError: si la source d'articles est indisponible."""
        articles = self._source.search(criteria)
        if self._extractor is None or not articles:
            return SearchReport(criteria, tuple(articles), self.enrichment_enabled)

        enriched, failed_ids = self._enrich(self._extractor, articles, on_progress)
        return SearchReport(criteria, enriched, True, failed_ids)

    def _enrich(
        self,
        extractor: InsightExtractor,
        articles: Sequence[Article],
        on_progress: ProgressCallback | None,
    ) -> tuple[tuple[Article, ...], tuple[str, ...]]:
        results = list(articles)
        failed_indexes: set[int] = set()
        workers = min(self._max_workers, len(articles))

        with ThreadPoolExecutor(max_workers=workers) as pool:
            futures = {
                pool.submit(extractor.extract, article): i for i, article in enumerate(articles)
            }
            for done, future in enumerate(as_completed(futures), start=1):
                index = futures[future]
                try:
                    results[index] = articles[index].with_insights(future.result())
                except InsightExtractionError as error:
                    failed_indexes.add(index)
                    self._logger.warning(
                        "Analyse LLM impossible pour %s : %s", articles[index].arxiv_id, error
                    )
                if on_progress is not None:
                    on_progress(done, len(articles))

        failed_ids = tuple(articles[i].arxiv_id for i in sorted(failed_indexes))
        return tuple(results), failed_ids
