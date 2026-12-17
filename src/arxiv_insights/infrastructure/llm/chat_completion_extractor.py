"""Implémentation du port ``InsightExtractor`` via une API « Chat Completions ».

Groq, OpenAI, Mistral, Ollama ou LM Studio exposent cette même API : changer de fournisseur
revient à changer ``base_url``, ``model`` et la clé, sans toucher au code.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from arxiv_insights.domain.article import Article, ArticleInsights
from arxiv_insights.domain.errors import InsightExtractionError
from arxiv_insights.infrastructure.http import (
    HttpClient,
    HttpRequest,
    HttpResponse,
    HttpTransportError,
)
from arxiv_insights.infrastructure.llm.prompt import build_messages
from arxiv_insights.infrastructure.llm.response_parser import parse_insights

DEFAULT_LLM_BASE_URL = "https://api.groq.com/openai/v1"
DEFAULT_LLM_MODEL = "llama-3.3-70b-versatile"


@dataclass(frozen=True, slots=True)
class ChatCompletionConfig:
    api_key: str = field(repr=False)
    model: str = DEFAULT_LLM_MODEL
    base_url: str = DEFAULT_LLM_BASE_URL
    temperature: float = 0.2
    json_mode: bool = True

    @property
    def endpoint(self) -> str:
        return f"{self.base_url.rstrip('/')}/chat/completions"


class ChatCompletionInsightExtractor:
    """Analyse un article en interrogeant un LLM sur son titre et son résumé."""

    def __init__(self, http: HttpClient, config: ChatCompletionConfig) -> None:
        self._http = http
        self._config = config

    def extract(self, article: Article) -> ArticleInsights:
        response = self._send(self._build_payload(article))
        return parse_insights(_message_content(response))

    def _build_payload(self, article: Article) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "model": self._config.model,
            "messages": build_messages(article),
            "temperature": self._config.temperature,
        }
        if self._config.json_mode:
            payload["response_format"] = {"type": "json_object"}
        return payload

    def _send(self, payload: dict[str, Any]) -> HttpResponse:
        request = HttpRequest(
            "POST",
            self._config.endpoint,
            headers={"Authorization": f"Bearer {self._config.api_key}"},
            json_body=payload,
        )
        try:
            response = self._http.send(request)
        except HttpTransportError as error:
            raise InsightExtractionError(f"API LLM injoignable : {error}") from error
        if not response.ok:
            raise InsightExtractionError(
                f"L'API LLM a répondu avec le statut HTTP {response.status_code}."
            )
        return response


def _message_content(response: HttpResponse) -> str:
    try:
        return str(response.json()["choices"][0]["message"]["content"])
    except (ValueError, KeyError, IndexError, TypeError) as error:
        raise InsightExtractionError("Réponse de l'API LLM au format inattendu.") from error
