import pytest

from arxiv_insights.config import ConfigurationError, Settings


def test_defaults_without_any_variable() -> None:
    settings = Settings.from_env({})

    assert settings == Settings()
    assert settings.llm_api_key is None
    assert not settings.llm_enabled
    assert settings.llm_model == "llama-3.3-70b-versatile"
    assert settings.llm_base_url == "https://api.groq.com/openai/v1"


def test_groq_api_key_enables_the_llm() -> None:
    settings = Settings.from_env({"GROQ_API_KEY": " gsk_test "})
    assert settings.llm_api_key == "gsk_test"
    assert settings.llm_enabled


def test_generic_llm_api_key_takes_precedence() -> None:
    settings = Settings.from_env({"GROQ_API_KEY": "groq", "LLM_API_KEY": "generic"})
    assert settings.llm_api_key == "generic"


def test_blank_values_fall_back_to_defaults() -> None:
    settings = Settings.from_env({"GROQ_API_KEY": "  ", "LLM_MODEL": ""})
    assert settings.llm_api_key is None
    assert settings.llm_model == Settings().llm_model


def test_all_variables_are_read() -> None:
    settings = Settings.from_env(
        {
            "LLM_MODEL": "llama3.2",
            "LLM_BASE_URL": "http://localhost:11434/v1",
            "LLM_JSON_MODE": "false",
            "LLM_MAX_WORKERS": "2",
            "HTTP_TIMEOUT_SECONDS": "12.5",
            "ARXIV_API_URL": "https://arxiv.test/api/query",
        }
    )

    assert settings.llm_model == "llama3.2"
    assert settings.llm_base_url == "http://localhost:11434/v1"
    assert settings.llm_json_mode is False
    assert settings.llm_max_workers == 2
    assert settings.http_timeout_seconds == 12.5
    assert settings.arxiv_api_url == "https://arxiv.test/api/query"


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("LLM_JSON_MODE", "peut-être"),
        ("LLM_MAX_WORKERS", "0"),
        ("LLM_MAX_WORKERS", "deux"),
        ("HTTP_TIMEOUT_SECONDS", "-1"),
        ("HTTP_TIMEOUT_SECONDS", "abc"),
    ],
)
def test_invalid_values_are_rejected(name: str, value: str) -> None:
    with pytest.raises(ConfigurationError, match=name):
        Settings.from_env({name: value})


def test_api_key_never_appears_in_the_repr() -> None:
    assert "gsk_secret" not in repr(Settings(llm_api_key="gsk_secret"))
