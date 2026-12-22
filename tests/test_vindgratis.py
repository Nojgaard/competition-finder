"""Runs on pages saved from vindgratis.dk on 22 December 2026."""

import re
from datetime import date
from pathlib import Path

import httpx
import pytest

from competition_finder.sources import SOURCES, SourceError, vindgratis

PAGES = Path(__file__).parent / "pages" / "vindgratis"
SAVED = date(2026, 12, 22)
ROBOTS = "User-agent: *\nDisallow: /soeg/\nDisallow: /go/\n"


def page(name):
    return (PAGES / f"{name}.html").read_text(encoding="utf-8")


def detail(number, today=SAVED, html=None):
    return vindgratis.parse_detail(html or page(number), f"https://x.example/{number}", today)


# Detail pages


def test_reads_every_field():
    competition = detail(72037)
    assert competition.title == "Vind LEGO Home Alone (21330)"
    assert competition.url == "https://www.vindgratis.dk/go/72037/"
    assert competition.source == "vindgratis.dk"
    assert competition.organiser == "Klodsbiksen"
    assert competition.prize_value == 2000
    assert competition.deadline == date(2026, 12, 31)


def test_value_comes_from_the_title_when_the_site_leaves_it_out():
    assert detail(72611).prize_value == 349


def test_missing_value_and_deadline_stay_unknown():
    assert detail(72672).prize_value is None
    assert detail(72664).deadline is None


def test_deadline_more_than_a_year_away_gets_the_right_year():
    assert detail(68245).deadline == date(2028, 8, 22)


def test_deadline_across_new_year():
    html = page(72037).replace("31. december", "2. januar").replace("9 dage", "11 dage")
    assert detail(72037, html=html).deadline == date(2027, 1, 2)
    html = html.replace("11 dage tilbage", "Populær")
    assert detail(72037, html=html).deadline == date(2027, 1, 2)


@pytest.mark.parametrize("lost", ['class="cta"', "<h1>", "Slutter</span>", "31. december"])
def test_changed_detail_page_is_an_error(lost):
    with pytest.raises(SourceError):
        detail(72037, html=page(72037).replace(lost, "<p>"))


# Listing pages


def test_reads_the_childrens_category():
    cards = vindgratis.parse_cards(page("boern"))
    assert vindgratis.parse_count(page("boern"), "u") == len(cards) == 3
    assert (
        "https://www.vindgratis.dk/hjem/72037-vind-lego-home-alone-21330/" in cards
    )


def test_finds_the_next_page():
    assert vindgratis.has_page(page("hjem"), 2)
    assert not vindgratis.has_page(page("boern"), 2)


@pytest.mark.parametrize(
    "text",
    ["Vind en BARNEVOGN", "To klapvogne", "Autostole", "Babyalarm", "Stofbleer",
     "Pusletaske", "Til gravide", "Gavekort · BabyGear"],
)
def test_keywords_match(text):
    assert vindgratis.matches_keyword(text)


def test_keywords_leave_the_rest_out():
    assert not vindgratis.matches_keyword("Vind en støvsuger · Bilka")


# The whole source, against a site made of the saved pages


class FakeSite:
    def __init__(self):
        self.robots = ROBOTS
        self.requested = []
        empty = re.sub(r'(?s)<a class="kort".*?</a>', "", page("boern"))
        self.empty = empty.replace("3 aktive", "0 aktive")
        # One page only, so the count has to match the cards on it.
        self.pages = {"/vind/boern/": page("boern")}
        for name, total in (("penge", "75"), ("hjem", "62")):
            html = re.sub(r"\?side=\d+", "", page(name))
            self.pages[f"/{name}/"] = html.replace(f"{total} aktive", "24 aktive")
        for path in vindgratis.OVERVIEWS:
            self.pages[f"/{path}"] = page("slutter-snart")

    def __call__(self, request):
        path = request.url.path
        self.requested.append(path)
        if path == "/robots.txt":
            return httpx.Response(200, text=self.robots)
        if number := re.search(r"/(\d+)-", path):
            saved = PAGES / f"{number[1]}.html"
            return httpx.Response(200, text=saved.read_text(encoding="utf-8")) \
                if saved.exists() else httpx.Response(404)
        return httpx.Response(200, text=self.pages.get(path, self.empty))

    def collect(self):
        with httpx.Client(transport=httpx.MockTransport(self)) as client:
            return vindgratis.collect(client, SAVED, pause=0)


@pytest.fixture
def site():
    return FakeSite()


def test_collects_the_childrens_category_and_keyword_matches(site):
    # 72031 was closed (404) between the listing and the detail page.
    assert [c.url.split("/")[-2] for c in site.collect()] == [
        "72611", "72037", "71884", "72672"
    ]


def test_never_opens_a_sign_up_link_or_the_search(site):
    site.collect()
    assert not [p for p in site.requested if p.startswith(("/go/", "/soeg/"))]


def test_stops_when_robots_txt_closes_the_pages(site):
    site.robots = "User-agent: *\nDisallow: /\n"
    with pytest.raises(SourceError, match="robots.txt"):
        site.collect()
    assert site.requested == ["/robots.txt"]


def test_cards_that_can_no_longer_be_read_are_an_error(site):
    site.pages["/vind/boern/"] = page("boern").replace('class="kort"', 'class="card"')
    with pytest.raises(SourceError, match="says it has 3 competitions, but 0"):
        site.collect()


def test_lost_pagination_is_an_error(site):
    site.pages["/hjem/"] = site.pages["/hjem/"].replace("24 aktive", "62 aktive")
    with pytest.raises(SourceError, match="says it has 62"):
        site.collect()


def test_empty_overview_is_an_error(site):
    site.pages["/nye-konkurrencer/"] = site.empty
    with pytest.raises(SourceError, match="nye-konkurrencer"):
        site.collect()


def test_server_error_is_a_source_error():
    transport = httpx.MockTransport(lambda request: httpx.Response(503))
    with httpx.Client(transport=transport) as client, pytest.raises(SourceError, match="503"):
        vindgratis.collect(client, SAVED, pause=0)


def test_is_part_of_the_daily_run():
    assert vindgratis in SOURCES
