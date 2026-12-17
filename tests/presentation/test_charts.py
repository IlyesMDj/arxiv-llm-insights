import pytest

from arxiv_insights.presentation.charts import render_wordcloud_png

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def test_wordcloud_is_rendered_as_png() -> None:
    image = render_wordcloud_png("6G networks satellite RIS beamforming 6G", width=200, height=100)
    assert image is not None
    assert image.startswith(PNG_SIGNATURE)


@pytest.mark.parametrize("text", ["", "   ", "the of and"])
def test_no_image_without_meaningful_words(text: str) -> None:
    assert render_wordcloud_png(text) is None
