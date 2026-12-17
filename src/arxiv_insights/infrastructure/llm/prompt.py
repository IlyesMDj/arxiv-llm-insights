"""Prompt envoyé au LLM pour analyser un article."""

from __future__ import annotations

from typing import Final

from arxiv_insights.domain.article import Article

SYSTEM_PROMPT: Final = (
    "You are an assistant that analyses scientific research articles.\n"
    "Reply ONLY with a JSON object containing exactly these keys:\n"
    '- "keywords": an array of 3 to 8 distinct technical keywords\n'
    '- "summary": a concise summary in two or three sentences\n'
    '- "problem": one sentence describing the main problem addressed\n'
    '- "solution": one sentence describing the proposed solution\n'
    '- "topic": a short paragraph starting with "This topic covers"\n'
    "Do not add any text outside the JSON object."
)

Message = dict[str, str]


def build_messages(article: Article) -> list[Message]:
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"Title: {article.title}\n\nAbstract:\n{article.abstract}"},
    ]
