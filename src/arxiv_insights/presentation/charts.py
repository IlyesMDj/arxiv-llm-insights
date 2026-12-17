"""Rendus graphiques indépendants de Streamlit."""

from __future__ import annotations

import io

from wordcloud import WordCloud


def render_wordcloud_png(text: str, *, width: int = 1200, height: int = 500) -> bytes | None:
    """Image PNG du nuage de mots, ou ``None`` si le texte ne contient aucun mot exploitable."""
    if not text.strip():
        return None
    try:
        cloud = WordCloud(
            width=width, height=height, background_color="white", collocations=False
        ).generate(text)
    except ValueError:  # uniquement des mots vides (« the », « of »…)
        return None
    buffer = io.BytesIO()
    cloud.to_image().save(buffer, format="PNG")
    return buffer.getvalue()
