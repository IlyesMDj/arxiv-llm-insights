import pytest

from arxiv_insights.domain.errors import InsightExtractionError
from arxiv_insights.infrastructure.llm.response_parser import parse_insights

JSON_ANSWER = """{
  "keywords": ["6G", "RIS", "Beamforming"],
  "summary": "A concise summary.",
  "problem": "The problem.",
  "solution": "The solution.",
  "topic": "This topic covers 6G."
}"""


def test_json_answer() -> None:
    insights = parse_insights(JSON_ANSWER)

    assert insights.keywords == ("6G", "RIS", "Beamforming")
    assert insights.summary == "A concise summary."
    assert insights.problem == "The problem."
    assert insights.solution == "The solution."
    assert insights.topic == "This topic covers 6G."


def test_json_wrapped_in_a_markdown_code_fence() -> None:
    assert parse_insights(f"```json\n{JSON_ANSWER}\n```").keywords[0] == "6G"


def test_json_keys_are_case_insensitive_and_keywords_may_be_a_string() -> None:
    answer = (
        '{"Keywords": "6G, RIS", "Summary": "S", "Problem": "P", "Solution": "So", "Topic": "T"}'
    )
    assert parse_insights(answer).keywords == ("6G", "RIS")


def test_labelled_lines_in_any_order_with_markdown_and_numbering() -> None:
    answer = """1) **Summary**: A summary
that continues on a second line.
2) Keywords: 6G, RIS
3) Problem: The problem.
Topic: This topic covers RIS.
Solution: The solution."""

    insights = parse_insights(answer)

    assert insights.summary == "A summary that continues on a second line."
    assert insights.keywords == ("6G", "RIS")
    assert insights.topic == "This topic covers RIS."


def test_keywords_are_cleaned_and_deduplicated() -> None:
    answer = JSON_ANSWER.replace(
        '["6G", "RIS", "Beamforming"]', '[" 6G ", "6g", "", "RIS.", "ris"]'
    )
    assert parse_insights(answer).keywords == ("6G", "RIS")


def test_missing_fields_are_reported() -> None:
    with pytest.raises(InsightExtractionError, match="problem, solution"):
        parse_insights('{"keywords": ["6G"], "summary": "S", "topic": "T"}')


@pytest.mark.parametrize("answer", ["", "   ", "I cannot help with that.", "[1, 2, 3]"])
def test_unusable_answers_are_rejected(answer: str) -> None:
    with pytest.raises(InsightExtractionError):
        parse_insights(answer)
