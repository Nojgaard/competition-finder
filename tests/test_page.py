from datetime import date

import pytest

from competition_finder.models import Competition
from competition_finder.page import format_kroner, render
from competition_finder.pipeline import merge, sort_by_deadline
from competition_finder.sources import sample

TODAY = date(2027, 1, 10)


def test_page_is_danish_noindex_and_in_the_order_given():
    html = render(sort_by_deadline(merge([], sample.make(TODAY), TODAY)), TODAY)
    assert '<html lang="da">' in html
    assert '<meta name="robots" content="noindex, nofollow">' in html
    assert html.index("Vind bleer") < html.index("Vind en autostol") < html.index("Vind en klapvogn")
    assert "Frist søndag 10. januar" in html
    assert html.count("Vind en autostol") == 1
    assert "Vind en højstol" not in html


def test_missing_details_are_spelled_out():
    html = render([Competition(title="T", url="https://a.example", source="s")], TODAY)
    for text in ("Ingen frist oplyst", "Værdi ikke oplyst", "Arrangør ikke oplyst"):
        assert text in html
    assert "None" not in html


def test_only_sample_data_is_marked_as_such():
    real = Competition(title="T", url="https://a.example", source="s")
    assert "Eksempeldata" not in render([real], TODAY)
    assert "Eksempeldata" in render(sample.make(TODAY), TODAY)


def test_text_from_sources_is_escaped():
    hostile = Competition(title="<script>x</script>", url='https://a.example/"><b>', source="s")
    html = render([hostile], TODAY)
    assert "<script>x" not in html
    assert '"><b>' not in html


@pytest.mark.parametrize("url", ["javascript:alert(1)", "/relative", ""])
def test_only_web_links_are_accepted(url):
    with pytest.raises(ValueError):
        Competition(title="T", url=url, source="s")


def test_kroner_use_danish_thousands_separator():
    assert format_kroner(12500) == "12.500 kr."
