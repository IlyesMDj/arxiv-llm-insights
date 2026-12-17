"""Adaptateur vers une API LLM compatible « OpenAI Chat Completions » (Groq par défaut)."""

from arxiv_insights.infrastructure.llm.chat_completion_extractor import (
    DEFAULT_LLM_BASE_URL,
    DEFAULT_LLM_MODEL,
    ChatCompletionConfig,
    ChatCompletionInsightExtractor,
)
from arxiv_insights.infrastructure.llm.response_parser import parse_insights

__all__ = [
    "DEFAULT_LLM_BASE_URL",
    "DEFAULT_LLM_MODEL",
    "ChatCompletionConfig",
    "ChatCompletionInsightExtractor",
    "parse_insights",
]
