"""Tests de bout en bout de l'interface Streamlit, sans réseau (cas d'utilisation simulé)."""

from __future__ import annotations

from collections.abc import Iterator
from datetime import date
from pathlib import Path

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from arxiv_insights.application.search_articles import SearchArticles
from arxiv_insights.domain.errors import ArticleSourceError
from arxiv_insights.presentation import streamlit_app
from tests.doubles import FakeArticleSource, FakeInsightExtractor
from tests.factories import make_article

APP_PATH = str(Path(__file__).resolve().parents[2] / "app.py")
ARTICLES = [
    make_article(arxiv_id="2401.00001v1", title="Towards 6G", published=date(2024, 1, 1)),
    make_article(arxiv_id="2301.00002v1", title="RIS for 6G", published=date(2023, 1, 1)),
]


@pytest.fixture(autouse=True)
def _clear_streamlit_caches() -> Iterator[None]:
    st.cache_resource.clear()
    st.cache_data.clear()
    yield
    st.cache_resource.clear()


def _app_with(monkeypatch: pytest.MonkeyPatch, use_case: SearchArticles) -> AppTest:
    monkeypatch.setattr(streamlit_app, "get_use_case", lambda: use_case)
    app = AppTest.from_file(APP_PATH, default_timeout=60)
    app.run()
    return app


def test_home_page_invites_to_search(monkeypatch: pytest.MonkeyPatch) -> None:
    app = _app_with(monkeypatch, SearchArticles(FakeArticleSource(ARTICLES)))

    assert not app.exception
    assert "Lancez une recherche" in app.info[0].value
    assert "Aucune clé LLM" in app.sidebar.warning[0].value


def test_search_displays_results_and_statistics(monkeypatch: pytest.MonkeyPatch) -> None:
    source = FakeArticleSource(ARTICLES)
    app = _app_with(monkeypatch, SearchArticles(source, FakeInsightExtractor()))

    app.sidebar.text_input[0].set_value("6g satellite")
    app.button[0].click().run()

    assert not app.exception
    assert source.received[0].terms == ("6g", "satellite")
    assert [metric.value for metric in app.metric] == ["2", "2", "0"]
    assert len(app.tabs) == 3
    assert len(app.expander) == 2
    assert len(app.dataframe) == 1


def test_source_error_is_displayed(monkeypatch: pytest.MonkeyPatch) -> None:
    source = FakeArticleSource(error=ArticleSourceError("arXiv en panne"))
    app = _app_with(monkeypatch, SearchArticles(source))

    app.button[0].click().run()

    assert not app.exception
    assert "arXiv en panne" in app.error[0].value
