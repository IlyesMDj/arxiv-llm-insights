"""Lecture tolérante de la réponse du LLM.

Format attendu : un objet JSON. Si le modèle ne le respecte pas, on accepte aussi le format
« une ligne par champ » (``Keywords: ...``), dans n'importe quel ordre, sur plusieurs lignes.
"""

from __future__ import annotations

import json
import re
from typing import Final

from arxiv_insights.domain.article import ArticleInsights
from arxiv_insights.domain.errors import InsightExtractionError

FIELDS: Final = ("keywords", "summary", "problem", "solution", "topic")

_CODE_FENCE = re.compile(r"^```[a-zA-Z]*\s*|\s*```$")
_LABELLED_LINE = re.compile(
    r"^\s*(?:\d+[.)]\s*)?[*_]*\s*(" + "|".join(FIELDS) + r")\s*[*_]*\s*:\s*(.*)$",
    re.IGNORECASE,
)


def parse_insights(content: str) -> ArticleInsights:
    """:raises InsightExtractionError: si un champ est absent ou vide."""
    text = content.strip()
    if not text:
        raise InsightExtractionError("Réponse vide du LLM.")

    fields = _parse_json(text) or _parse_labelled_lines(text)
    insights = ArticleInsights(
        keywords=_normalize_keywords(fields.get("keywords")),
        summary=_clean(fields.get("summary")),
        problem=_clean(fields.get("problem")),
        solution=_clean(fields.get("solution")),
        topic=_clean(fields.get("topic")),
    )
    missing = [name for name in FIELDS if not getattr(insights, name)]
    if missing:
        raise InsightExtractionError(f"Champs absents de la réponse du LLM : {', '.join(missing)}.")
    return insights


def _parse_json(text: str) -> dict[str, object]:
    try:
        data = json.loads(_CODE_FENCE.sub("", text))
    except json.JSONDecodeError:
        return {}
    if not isinstance(data, dict):
        return {}
    return {str(key).lower(): value for key, value in data.items()}


def _parse_labelled_lines(text: str) -> dict[str, object]:
    fields: dict[str, str] = {}
    current: str | None = None
    for line in text.splitlines():
        match = _LABELLED_LINE.match(line)
        if match:
            current = match.group(1).lower()
            fields[current] = match.group(2)
        elif current is not None and line.strip():
            fields[current] += " " + line.strip()
    return dict(fields)


def _clean(value: object) -> str:
    return " ".join(str(value).split()) if value is not None else ""


def _normalize_keywords(raw: object) -> tuple[str, ...]:
    """Liste ou chaîne séparée par des virgules -> tuple sans doublons (casse ignorée)."""
    if raw is None:
        return ()
    items = raw if isinstance(raw, list) else str(raw).split(",")
    keywords: list[str] = []
    seen: set[str] = set()
    for item in items:
        keyword = _clean(item).strip(" .;")
        if keyword and keyword.casefold() not in seen:
            seen.add(keyword.casefold())
            keywords.append(keyword)
    return tuple(keywords)
