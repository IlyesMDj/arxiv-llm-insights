"""Tableau de bord Streamlit : recherche, tableau, analyses LLM et statistiques.

Streamlit réexécute le script à chaque interaction : la recherche (arXiv + LLM) n'est lancée
que sur validation du formulaire, et son résultat est conservé dans ``st.session_state``.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date

import pandas as pd
import streamlit as st
from dotenv import find_dotenv, load_dotenv

from arxiv_insights.application.filters import ArticleFilter
from arxiv_insights.application.ports import ArticleExporter
from arxiv_insights.application.search_articles import SearchArticles, SearchReport
from arxiv_insights.application.statistics import corpus_text, count_by_year, top_keywords
from arxiv_insights.application.table import ARTICLE_COLUMNS, to_rows
from arxiv_insights.bootstrap import build_exporters, build_search_use_case
from arxiv_insights.config import ConfigurationError, Settings
from arxiv_insights.domain.article import Article
from arxiv_insights.domain.errors import ArticleSourceError, InvalidSearchCriteriaError
from arxiv_insights.domain.search import FIRST_ARXIV_YEAR, SearchCriteria, SortCriterion
from arxiv_insights.presentation.charts import render_wordcloud_png

REPORT_KEY = "search_report"
MAX_RESULTS_IN_UI = 100
MAX_AUTHORS_SHOWN = 5
SORT_LABELS = {
    SortCriterion.RELEVANCE: "Pertinence",
    SortCriterion.SUBMITTED_DATE: "Plus récents",
    SortCriterion.LAST_UPDATED_DATE: "Dernière mise à jour",
}


@st.cache_resource
def get_use_case() -> SearchArticles:
    load_dotenv(find_dotenv(usecwd=True))
    return build_search_use_case(Settings.from_env())


@st.cache_resource
def get_exporters() -> tuple[ArticleExporter, ...]:
    return build_exporters()


@st.cache_data(show_spinner="Génération du nuage de mots…")
def get_wordcloud(text: str) -> bytes | None:
    return render_wordcloud_png(text)


def main() -> None:
    st.set_page_config(page_title="arXiv LLM Insights", page_icon="📚", layout="wide")
    st.title("📚 arXiv LLM Insights")
    st.caption(
        "Recherchez des articles scientifiques sur arXiv : un LLM en extrait les mots-clés, "
        "une synthèse, le problème traité, la solution proposée et le thème."
    )

    try:
        use_case = get_use_case()
    except ConfigurationError as error:
        st.error(f"Configuration invalide : {error}", icon="🚨")
        st.stop()

    criteria = _render_search_form(use_case.enrichment_enabled)
    if criteria is not None:
        _run_search(use_case, criteria)

    report: SearchReport | None = st.session_state.get(REPORT_KEY)
    if report is None:
        st.info("Lancez une recherche depuis la barre latérale (par exemple « 6g »).", icon="🔎")
    else:
        _render_report(report)
    _render_footer()


# --- Recherche ---------------------------------------------------------------------------


def _render_search_form(llm_enabled: bool) -> SearchCriteria | None:
    with st.sidebar:
        st.header("🔎 Recherche arXiv")
        if not llm_enabled:
            st.warning(
                "Aucune clé LLM configurée : les articles ne seront pas analysés. "
                "Renseignez `GROQ_API_KEY` dans le fichier `.env`.",
                icon="⚠️",
            )
        with st.form("search-form"):
            keywords = st.text_input(
                "Mots-clés",
                value="6g",
                help="Plusieurs mots séparés par des espaces : un article doit tous les contenir.",
            )
            max_results = st.number_input(
                "Nombre d'articles", min_value=1, max_value=MAX_RESULTS_IN_UI, value=10
            )
            year = st.selectbox(
                "Année de publication",
                [None, *range(date.today().year, FIRST_ARXIV_YEAR - 1, -1)],
                format_func=lambda value: "Toutes" if value is None else str(value),
            )
            sort_by = st.selectbox(
                "Trier par", list(SORT_LABELS), format_func=SORT_LABELS.__getitem__
            )
            submitted = st.form_submit_button("Rechercher", type="primary")

    if not submitted:
        return None
    try:
        return SearchCriteria(keywords, int(max_results), year, sort_by or SortCriterion.RELEVANCE)
    except InvalidSearchCriteriaError as error:
        st.sidebar.error(str(error))
        return None


def _run_search(use_case: SearchArticles, criteria: SearchCriteria) -> None:
    progress = st.progress(0.0, text="Interrogation de l'API arXiv…")

    def on_progress(done: int, total: int) -> None:
        progress.progress(done / total, text=f"Analyse LLM : {done}/{total} articles")

    try:
        report = use_case.execute(criteria, on_progress)
    except ArticleSourceError as error:
        st.session_state.pop(REPORT_KEY, None)
        st.error(f"Recherche impossible : {error}", icon="🚨")
        return
    finally:
        progress.empty()
    st.session_state[REPORT_KEY] = report


# --- Résultats ---------------------------------------------------------------------------


def _render_report(report: SearchReport) -> None:
    _render_metrics(report)
    if not report.articles:
        st.warning("Aucun article ne correspond à cette recherche.")
        return

    articles = _render_filters(report.articles).apply(report.articles)
    if not articles:
        st.warning("Aucun article ne correspond aux filtres de la barre latérale.", icon="🚨")
        return

    tab_table, tab_insights, tab_stats = st.tabs(
        ["📄 Articles", "🧠 Analyses LLM", "📊 Statistiques"]
    )
    with tab_table:
        _render_table(articles)
    with tab_insights:
        _render_insights(articles)
    with tab_stats:
        _render_statistics(articles)


def _render_metrics(report: SearchReport) -> None:
    found, analyzed, failed = st.columns(3)
    found.metric("Articles trouvés", len(report.articles))
    analyzed.metric(
        "Analysés par le LLM", report.analyzed_count if report.enrichment_enabled else "—"
    )
    failed.metric("Échecs d'analyse", len(report.failed_ids))
    if report.failed_ids:
        st.warning("Analyse LLM impossible pour : " + ", ".join(report.failed_ids), icon="⚠️")


def _render_filters(articles: Sequence[Article]) -> ArticleFilter:
    with st.sidebar:
        st.header("🎛️ Filtres")
        years = sorted({article.year for article in articles}, reverse=True)
        selected_years = st.multiselect("Années", years, default=years)
        text = st.text_input("Titre, auteur ou mot-clé contenant…")
    return ArticleFilter(years=frozenset(selected_years), text=text)


def _render_table(articles: Sequence[Article]) -> None:
    frame = pd.DataFrame(to_rows(articles), columns=list(ARTICLE_COLUMNS))
    st.dataframe(
        frame,
        hide_index=True,
        column_config={
            "Year": st.column_config.NumberColumn("Year", format="%d"),
            "URL": st.column_config.LinkColumn("URL", display_text="arXiv"),
            "PDF": st.column_config.LinkColumn("PDF", display_text="PDF"),
            "DOI": st.column_config.LinkColumn("DOI", display_text="DOI"),
        },
    )
    st.caption("Double-cliquez sur une cellule pour lire tout son contenu.")

    exporters = get_exporters()
    for column, exporter in zip(st.columns(len(exporters)), exporters, strict=True):
        column.download_button(
            f"⬇️ Télécharger en {exporter.label}",
            data=exporter.export(articles),
            file_name=f"articles_arxiv{exporter.file_extension}",
            mime=exporter.media_type,
        )


def _render_insights(articles: Sequence[Article]) -> None:
    for article in articles:
        with st.expander(f"**{article.title}** · {article.year}"):
            st.caption(_byline(article))
            insights = article.insights
            if insights is None:
                st.info("Pas d'analyse LLM pour cet article.")
            else:
                st.markdown(" ".join(f"`{keyword}`" for keyword in insights.keywords))
                st.markdown(f"**Synthèse** : {insights.summary}")
                st.markdown(f"**Problème** : {insights.problem}")
                st.markdown(f"**Solution** : {insights.solution}")
                st.markdown(f"**Thème** : {insights.topic}")
            st.markdown("**Résumé original**")
            st.write(article.abstract)
            st.markdown(_links(article))


def _render_statistics(articles: Sequence[Article]) -> None:
    by_year, keywords = st.columns(2)
    with by_year:
        st.subheader("Articles par année")
        counts = count_by_year(articles)
        st.bar_chart(
            pd.DataFrame(
                {"Année": [str(year) for year in counts], "Articles": list(counts.values())}
            ),
            x="Année",
            y="Articles",
        )
    with keywords:
        st.subheader("Mots-clés LLM les plus fréquents")
        ranking = top_keywords(articles)
        if ranking:
            st.bar_chart(
                pd.DataFrame(ranking, columns=["Mot-clé", "Articles"]),
                x="Mot-clé",
                y="Articles",
                horizontal=True,
            )
        else:
            st.info("Disponible quand les articles ont été analysés par le LLM.")

    st.subheader("Nuage de mots des titres et résumés")
    st.caption("La taille d'un mot dépend de sa fréquence.")
    image = get_wordcloud(corpus_text(articles))
    if image is None:
        st.info("Pas assez de texte pour générer un nuage de mots.")
    else:
        st.image(image)


def _byline(article: Article) -> str:
    authors = ", ".join(article.authors[:MAX_AUTHORS_SHOWN])
    if len(article.authors) > MAX_AUTHORS_SHOWN:
        authors += " et al."
    parts = [authors, article.published.strftime("%d/%m/%Y"), article.primary_category or ""]
    return " · ".join(part for part in parts if part)


def _links(article: Article) -> str:
    links = (("arXiv", article.abstract_url), ("PDF", article.pdf_url), ("DOI", article.doi_url))
    return " · ".join(f"[{label}]({url})" for label, url in links if url)


def _render_footer() -> None:
    st.divider()
    st.caption(
        "Projet MSI · BUT 2 Informatique, parcours TI · Équipe 3 : Joel, Ilyes, Razi, Vincent. "
        "Thank you to arXiv for use of its open access interoperability."
    )
