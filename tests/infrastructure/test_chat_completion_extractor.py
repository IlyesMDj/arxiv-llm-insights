import json

import pytest

from arxiv_insights.domain.errors import InsightExtractionError
from arxiv_insights.infrastructure.http import HttpResponse, HttpTransportError
from arxiv_insights.infrastructure.llm.chat_completion_extractor import (
    ChatCompletionConfig,
    ChatCompletionInsightExtractor,
)
from tests.doubles import FakeHttpClient, chat_response, json_response
from tests.factories import make_article

VALID_CONTENT = json.dumps(
    {
        "keywords": ["6G"],
        "summary": "S",
        "problem": "P",
        "solution": "So",
        "topic": "This topic covers 6G.",
    }
)
CONFIG = ChatCompletionConfig(
    api_key="test-key", model="test-model", base_url="https://llm.test/v1/"
)


def test_article_is_sent_to_the_chat_completions_endpoint() -> None:
    http = FakeHttpClient(chat_response(VALID_CONTENT))
    article = make_article(title="Satellite 6G", abstract="An abstract.")

    insights = ChatCompletionInsightExtractor(http, CONFIG).extract(article)

    assert insights.keywords == ("6G",)
    [request] = http.requests
    assert request.method == "POST"
    assert request.url == "https://llm.test/v1/chat/completions"
    assert request.headers["Authorization"] == "Bearer test-key"
    assert request.json_body is not None
    assert request.json_body["model"] == "test-model"
    assert request.json_body["response_format"] == {"type": "json_object"}
    user_message = request.json_body["messages"][-1]["content"]
    assert "Satellite 6G" in user_message
    assert "An abstract." in user_message


def test_json_mode_can_be_disabled_for_providers_without_support() -> None:
    http = FakeHttpClient(chat_response(VALID_CONTENT))
    config = ChatCompletionConfig(api_key="k", json_mode=False)

    ChatCompletionInsightExtractor(http, config).extract(make_article())

    assert http.requests[0].json_body is not None
    assert "response_format" not in http.requests[0].json_body


def test_http_error_status_is_reported() -> None:
    extractor = ChatCompletionInsightExtractor(FakeHttpClient(HttpResponse(401, b"")), CONFIG)

    with pytest.raises(InsightExtractionError, match="401"):
        extractor.extract(make_article())


def test_network_failure_is_reported() -> None:
    http = FakeHttpClient(HttpTransportError("timeout"))

    with pytest.raises(InsightExtractionError, match="injoignable"):
        ChatCompletionInsightExtractor(http, CONFIG).extract(make_article())


@pytest.mark.parametrize(
    "response",
    [json_response({"choices": []}), json_response({"error": "x"}), HttpResponse(200, b"<html>")],
)
def test_unexpected_payload_is_reported(response: HttpResponse) -> None:
    extractor = ChatCompletionInsightExtractor(FakeHttpClient(response), CONFIG)

    with pytest.raises(InsightExtractionError, match="format inattendu"):
        extractor.extract(make_article())


def test_api_key_never_appears_in_the_config_repr() -> None:
    assert "test-key" not in repr(CONFIG)
