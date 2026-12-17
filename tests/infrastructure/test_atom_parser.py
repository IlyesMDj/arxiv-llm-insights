from datetime import date

import pytest

from arxiv_insights.domain.errors import ArticleSourceError
from arxiv_insights.infrastructure.arxiv.atom_parser import AtomFeedParser

ATOM_NS = 'xmlns="http://www.w3.org/2005/Atom"'


@pytest.fixture
def parser() -> AtomFeedParser:
    return AtomFeedParser()


def test_incomplete_entries_are_skipped(parser: AtomFeedParser, arxiv_feed: bytes) -> None:
    articles = parser.parse(arxiv_feed)
    assert [a.arxiv_id for a in articles] == ["2410.10839v1", "hep-th/9901001v1"]


def test_all_fields_are_extracted(parser: AtomFeedParser, arxiv_feed: bytes) -> None:
    article = parser.parse(arxiv_feed)[0]

    assert article.title == (
        "BUPTCMCC-6G-DataAI+: A generative channel dataset for 6G AI air interface research"
    )
    assert article.authors == ("Jianhua Zhang", "Tao Jiang")
    assert article.published == date(2024, 9, 30)
    assert article.abstract == (
        "In September 2024, a channel dataset for the sixth generation (6G) "
        "mobile communications was released."
    )
    assert article.abstract_url == "http://arxiv.org/abs/2410.10839v1"
    assert article.pdf_url == "https://arxiv.org/pdf/2410.10839v1"
    assert article.doi_url == "http://dx.doi.org/10.1000/fixture.2024.1"
    assert article.primary_category == "cs.NI"
    assert article.insights is None


def test_doi_element_is_used_when_there_is_no_doi_link(
    parser: AtomFeedParser, arxiv_feed: bytes
) -> None:
    article = parser.parse(arxiv_feed)[1]

    assert article.doi_url == "https://doi.org/10.1000/legacy.1999"
    assert article.primary_category is None
    assert article.authors == ("Émilie Dupont",)
    assert article.abstract == "Résumé avec accents : élévation, ça marche."


def test_text_input_is_accepted(parser: AtomFeedParser, arxiv_feed: bytes) -> None:
    assert len(parser.parse(arxiv_feed.decode("utf-8"))) == 2


def test_empty_feed_gives_no_article(parser: AtomFeedParser) -> None:
    assert parser.parse(f"<feed {ATOM_NS}></feed>") == []


def test_invalid_xml_is_reported(parser: AtomFeedParser) -> None:
    with pytest.raises(ArticleSourceError, match="XML invalide"):
        parser.parse(b"<feed><entry>")


def test_api_error_entry_is_reported(parser: AtomFeedParser) -> None:
    feed = f"""<feed {ATOM_NS}><entry>
        <id>http://arxiv.org/api/errors#incorrect_id_format_for_1234</id>
        <title>Error</title>
        <summary>incorrect id format for 1234</summary>
    </entry></feed>"""

    with pytest.raises(ArticleSourceError, match="incorrect id format"):
        parser.parse(feed)


def test_entity_expansion_attacks_are_refused(parser: AtomFeedParser) -> None:
    malicious = b"""<?xml version="1.0"?>
    <!DOCTYPE feed [<!ENTITY a "aaaaaaaaaa"><!ENTITY b "&a;&a;&a;&a;&a;&a;&a;&a;">]>
    <feed xmlns="http://www.w3.org/2005/Atom"><title>&b;</title></feed>"""

    with pytest.raises(ArticleSourceError):
        parser.parse(malicious)
