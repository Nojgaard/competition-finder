"""Runs on invented pages with the HTML structure babysam.dk had on
22 December 2026. None of the competitions are real."""

from datetime import date
from pathlib import Path

import httpx
import pytest

from competition_finder.sources import SOURCES, SourceError, babysam

PAGES = Path(__file__).parent / "pages" / "babysam"
BASE = "https://www.babysam.dk"


def page(name):
    return (PAGES / f"{name}.html").read_text(encoding="utf-8")


def sitemap(*paths):
    return "".join(f"<url>\n<loc>{BASE}/{path}</loc>\n</url>" for path in paths)


def test_reads_every_field():
    competition = babysam.parse(page("vind-en-testvogn"), f"{BASE}/vind-en-testvogn")
    assert competition.title == "Vind en testvogn!"
    assert competition.url == f"{BASE}/vind-en-testvogn"
    assert competition.source == "babysam.dk"
    assert competition.organiser == "BabySam"
    assert competition.prize_value == 3500
    assert competition.deadline == date(2026, 12, 24)


def test_reads_the_other_page_layout_without_a_value():
    competition = babysam.parse(page("proeve-konkurrence-vind-stol"), f"{BASE}/x")
    assert competition.title == "Vind en prøvestol fra Eksempel"
    assert competition.prize_value is None
    assert competition.deadline == date(2026, 12, 18)


@pytest.mark.parametrize(
    ("old", "new", "missing"),
    [("Vind en prøvestol", "En prøvestol", "title"),
     ("18. december 2026", "snart", "deadline"),
     ("18. december", "31. februar", "31. februar 2026")],
)
def test_changed_page_is_an_error(old, new, missing):
    html = page("proeve-konkurrence-vind-stol").replace(old, new)
    with pytest.raises(SourceError, match=missing):
        babysam.parse(html, f"{BASE}/x")


@pytest.mark.parametrize(
    ("path", "expected"),
    [("vind-din-gave", True), ("maerke-konkurrence-vind-vogn", True), ("jul/giveaway", True),
     ("genvind-din-form", False), ("vinderstole", False), ("vind/guide-til-stole", False),
     ("konkurrence-betingelser", False), ("banko-konkurrencebetingelser", False)],
)
def test_recognises_competitions_by_their_address(path, expected):
    assert babysam.is_competition(f"{BASE}/{path}") is expected


class FakeSite:
    def __init__(self):
        self.requested = []
        self.pages = {
            "/robots.txt": "User-agent: *\nDisallow: /soeg\n",
            "/sitemap-index.xml": sitemap("map-articles.xml", "map-products.xml", "map-cmsarticles.xml"),
            "/map-articles.xml": sitemap("klub", "vind-en-testvogn", "vind-noget-lukket"),
            "/map-cmsarticles.xml": sitemap("proeve-konkurrence-vind-stol", "vind-en-testvogn"),
            "/vind-en-testvogn": page("vind-en-testvogn"),
            "/proeve-konkurrence-vind-stol": page("proeve-konkurrence-vind-stol"),
        }

    def __call__(self, request):
        path = request.url.path
        self.requested.append(path)
        text = self.pages.get(path)
        return httpx.Response(404) if text is None else httpx.Response(200, text=text)

    def collect(self):
        with httpx.Client(transport=httpx.MockTransport(self)) as client:
            return babysam.collect(client, pause=0)


@pytest.fixture
def site():
    return FakeSite()


def test_collects_the_competitions_in_the_sitemap(site):
    # vind-noget-lukket is in the sitemap, but gone (404).
    assert [c.title for c in site.collect()] == [
        "Vind en testvogn!", "Vind en prøvestol fra Eksempel"
    ]


def test_reads_only_competition_pages(site):
    site.collect()
    assert "/map-products.xml" not in site.requested
    assert "/klub" not in site.requested


def test_no_competitions_is_normal(site):
    site.pages["/map-articles.xml"] = sitemap("klub")
    site.pages["/map-cmsarticles.xml"] = sitemap("guide")
    assert site.collect() == []


def test_empty_sitemap_is_an_error(site):
    site.pages["/sitemap-index.xml"] = sitemap("map-products.xml")
    with pytest.raises(SourceError, match="sitemap"):
        site.collect()


def test_stops_when_robots_txt_closes_the_pages(site):
    site.pages["/robots.txt"] = "User-agent: *\nDisallow: /\n"
    with pytest.raises(SourceError, match="robots.txt"):
        site.collect()
    assert site.requested == ["/robots.txt"]


def test_is_part_of_the_daily_run_but_not_required():
    assert babysam in SOURCES
    assert not babysam.REQUIRED
