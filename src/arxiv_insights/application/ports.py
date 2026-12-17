"""Ports de sortie de la couche application."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol

from arxiv_insights.domain.article import Article


class ArticleExporter(Protocol):
    """Sérialise des articles dans un format de fichier téléchargeable.

    Ajouter un format = ajouter une implémentation, sans modifier l'UI ni la CLI.
    """

    label: str
    file_extension: str
    media_type: str

    def export(self, articles: Sequence[Article]) -> bytes: ...
