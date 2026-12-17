"""Conversion d'un flux Atom renvoyé par l'API arXiv en entités ``Article``."""

from __future__ import annotations

import logging
from datetime import date, datetime
from xml.etree.ElementTree import Element, ParseError

from defusedxml import DefusedXmlException
from defusedxml import ElementTree as SafeElementTree

from arxiv_insights.domain.article import Article
from arxiv_insights.domain.errors import ArticleSourceError

_NS = {"atom": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}
_API_ERROR_MARKER = "/api/errors"
_ABS_PATH_MARKER = "/abs/"


class AtomFeedParser:
    """Analyse un flux Atom arXiv. Les entrées incomplètes sont ignorées (et journalisées)."""

    def __init__(self, logger: logging.Logger | None = None) -> None:
        self._logger = logger or logging.getLogger(__name__)

    def parse(self, feed: bytes | str) -> list[Article]:
        """:raises ArticleSourceError: si le XML est invalide ou si arXiv signale une erreur."""
        try:
            root = SafeElementTree.fromstring(feed)
        except (ParseError, DefusedXmlException) as error:
            raise ArticleSourceError("Réponse arXiv illisible (XML invalide).") from error

        articles: list[Article] = []
        for entry in root.findall("atom:entry", _NS):
            _raise_if_api_error(entry)
            article = self._parse_entry(entry)
            if article is not None:
                articles.append(article)
        return articles

    def _parse_entry(self, entry: Element) -> Article | None:
        entry_id = _text(entry, "atom:id")
        title = _text(entry, "atom:title")
        published = _parse_date(_text(entry, "atom:published"))
        if not entry_id or not title or published is None:
            self._logger.warning("Entrée arXiv incomplète ignorée : %r", entry_id or title)
            return None

        return Article(
            arxiv_id=_arxiv_id(entry_id),
            title=title,
            authors=tuple(
                name
                for author in entry.findall("atom:author", _NS)
                if (name := _text(author, "atom:name"))
            ),
            published=published,
            abstract=_text(entry, "atom:summary"),
            abstract_url=entry_id,
            pdf_url=_link(entry, "pdf"),
            doi_url=_link(entry, "doi") or _doi_url(_text(entry, "arxiv:doi")),
            primary_category=_attribute(entry, "arxiv:primary_category", "term"),
        )


def _raise_if_api_error(entry: Element) -> None:
    if _API_ERROR_MARKER in _text(entry, "atom:id"):
        message = _text(entry, "atom:summary") or "erreur inconnue"
        raise ArticleSourceError(f"arXiv a refusé la requête : {message}")


def _text(element: Element, path: str) -> str:
    """Texte d'un sous-élément, espaces et retours à la ligne normalisés."""
    child = element.find(path, _NS)
    if child is None or child.text is None:
        return ""
    return " ".join(child.text.split())


def _attribute(element: Element, path: str, name: str) -> str | None:
    child = element.find(path, _NS)
    return child.get(name) if child is not None else None


def _link(entry: Element, title: str) -> str | None:
    return next(
        (
            link.get("href")
            for link in entry.findall("atom:link", _NS)
            if link.get("title") == title
        ),
        None,
    )


def _doi_url(doi: str) -> str | None:
    return f"https://doi.org/{doi}" if doi else None


def _arxiv_id(entry_id: str) -> str:
    """``http://arxiv.org/abs/2410.10839v1`` -> ``2410.10839v1``."""
    _, marker, identifier = entry_id.partition(_ABS_PATH_MARKER)
    return identifier if marker else entry_id


def _parse_date(value: str) -> date | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).date()
    except ValueError:
        return None
