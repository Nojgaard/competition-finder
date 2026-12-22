"""Competitions from https://www.vindgratis.dk/

Everything in the children's category is included, plus whatever matches a
keyword in the other categories. Only the site's own listing and detail pages
are read. Its sign-up links go through /go/, which robots.txt closes to
crawlers, so they are passed on to the reader but never opened here.
"""

import re
import time
from datetime import date, datetime, timedelta
from urllib.parse import urljoin
from urllib.robotparser import RobotFileParser
from zoneinfo import ZoneInfo

import httpx
from bs4 import BeautifulSoup, Tag

from ..models import Competition
from . import SourceError

NAME = "vindgratis.dk"
BASE = "https://www.vindgratis.dk/"
USER_AGENT = "competition-finder"
PAUSE = 2.0
"""Seconds between requests."""

CHILDREN = "vind/boern/"
# Every competition is in exactly one of these. The other /vind/ pages are tags
# that repeat the same competitions.
CATEGORIES = (
    "penge/", "hjem/", "rejser/", "toj/", "mad-og-drikke/",
    "kropspleje/", "boger/", "film/", "elektronik/", "musik/",
)
# The category pages overlap: the last cards of one page are repeated on the
# next, and a few competitions are never shown. These two lists, which have a
# single page each, catch most of those.
OVERVIEWS = ("nye-konkurrencer/", "konkurrencer-der-slutter-snart/")
# Looked for anywhere in the title or organiser, so "barnevogn" also finds
# "barnevogne" and "baby" also finds "BabySam". Short words are risky for the same
# reason: "pusle" would find "puslespil", and "amning" would find "indramning".
KEYWORDS = (
    "baby", "gravid", "barsel", "nyfødt", "newborn", "spædbarn", "spædbørn",
    "småbørn", "barnedåb",
    # Transport
    "barnevogn", "klapvogn", "kombivogn", "søskendevogn", "autostol", "barnesæde",
    "bæresele",
    # Sleep and furniture
    "tremmeseng", "slyngevugge", "babyalarm", "højstol", "barnestol", "skråstol",
    # Changing and feeding
    "bleer", "pusletaske", "puslebord", "puslepude", "ammepude", "brystpumpe",
    "sutteflaske",
    # Brands
    "pampers", "libero", "bugaboo", "cybex", "emmaljunga",
)

_MAX_PAGES = 30
# The site may add or close a competition while its pages are being read.
_COUNT_TOLERANCE = 2

_MONTHS = (
    "januar", "februar", "marts", "april", "maj", "juni", "juli",
    "august", "september", "oktober", "november", "december",
)
_DATE = re.compile(rf"(\d{{1,2}})\. ({'|'.join(_MONTHS)})(?: (\d{{4}}))?", re.IGNORECASE)
_ACTIVE_COUNT = re.compile(r"([\d.]+) aktive? konkurrence")
_VALUE = re.compile(r"værdi(?: af| på)? ([\d.]+) kr", re.IGNORECASE)
_DAYS_LEFT = re.compile(r"(\d+) dage? tilbage")


def fetch() -> list[Competition]:
    today = datetime.now(ZoneInfo("Europe/Copenhagen")).date()
    with httpx.Client(
        headers={"User-Agent": USER_AGENT}, timeout=30, follow_redirects=True
    ) as client:
        return collect(client, today, PAUSE)


def collect(client: httpx.Client, today: date, pause: float) -> list[Competition]:
    site = _Site(client, pause)
    links = list(_read_category(site, CHILDREN))
    readers = [(_read_category, c) for c in CATEGORIES] + [(_read_overview, o) for o in OVERVIEWS]
    for read, path in readers:
        cards = read(site, path)
        links += [link for link, text in cards.items() if matches_keyword(text)]

    competitions = []
    for link in dict.fromkeys(links):
        html = site.get(link, may_be_gone=True)
        if html is not None:
            competitions.append(parse_detail(html, link, today))
    return competitions


class _Site:
    """Fetches pages slowly, and only those robots.txt allows."""

    def __init__(self, client: httpx.Client, pause: float) -> None:
        self._client = client
        self._pause = pause
        self._robots = RobotFileParser()
        self._robots.parse((self._request(urljoin(BASE, "robots.txt")) or "").splitlines())

    def get(self, url: str, may_be_gone: bool = False) -> str | None:
        if not self._robots.can_fetch(USER_AGENT, url):
            raise SourceError(f"{NAME}: robots.txt no longer allows {url}")
        time.sleep(self._pause)
        html = self._request(url)
        if html is None and not may_be_gone:
            raise SourceError(f"{NAME}: {url} does not exist any more")
        return html

    def _request(self, url: str) -> str | None:
        try:
            response = self._client.get(url)
            if response.status_code in (404, 410):
                return None
            response.raise_for_status()
        except httpx.HTTPError as error:
            raise SourceError(f"{NAME}: could not read {url}: {error}") from error
        return response.text


def _read_category(site: _Site, category: str) -> dict[str, str]:
    """All cards in a category, as detail page link -> searchable text."""
    first_url = url = urljoin(BASE, category)
    cards: dict[str, str] = {}
    expected = None
    listed = 0  # Including the cards that the site repeats.
    for number in range(2, _MAX_PAGES + 2):
        html = site.get(url)
        found, count = parse_cards(html), parse_count(html, url)
        expected = count if expected is None else expected
        cards.update(found)
        listed += len(found)
        if not has_page(html, number):
            break
        url = f"{first_url}?side={number}"
    if listed < expected - _COUNT_TOLERANCE or (expected and not cards):
        raise SourceError(
            f"{NAME}: {first_url} says it has {expected} competitions, but {listed} were found"
        )
    return cards


def _read_overview(site: _Site, path: str) -> dict[str, str]:
    url = urljoin(BASE, path)
    cards = parse_cards(site.get(url))
    if not cards:
        raise SourceError(f"{NAME}: no competitions were found on {url}")
    return cards


def matches_keyword(text: str) -> bool:
    text = text.casefold()
    return any(keyword in text for keyword in KEYWORDS)


def parse_cards(html: str) -> dict[str, str]:
    """The cards on one page, as detail page link -> searchable text."""
    soup = BeautifulSoup(html, "html.parser")
    return {
        urljoin(BASE, card["href"]): f"{_text(card.h3)} {_text(card.select_one('.kort-meta'))}"
        for card in soup.select("a.kort[href]")
    }


def parse_count(html: str, url: str) -> int:
    """How many competitions a category page says the whole category has."""
    heading = BeautifulSoup(html, "html.parser").select_one(".sidhoved")
    count = _ACTIVE_COUNT.search(_text(heading))
    if count is None:
        raise SourceError(f"{NAME}: {url} no longer looks like a category page")
    return _number(count[1])


def has_page(html: str, number: int) -> bool:
    soup = BeautifulSoup(html, "html.parser")
    return soup.select_one(f'a[href$="?side={number}"]') is not None


def parse_detail(html: str, url: str, today: date) -> Competition:
    soup = BeautifulSoup(html, "html.parser")
    title = _text(soup.h1)
    signup = soup.select_one("a.cta[href]")
    facts = {
        _text(row.select_one(".n")): _text(row.select_one(".v"))
        for row in soup.select(".fakta > div")
    }
    if not title or signup is None or "Slutter" not in facts:
        raise SourceError(f"{NAME}: {url} no longer looks like a competition page")

    chips = " · ".join(_text(chip) for chip in soup.select(".status-rk .chip"))
    # Guess: the site does not always fill in the value when the title states it.
    value = _VALUE.search(chips) or _VALUE.search(title)
    return Competition(
        title=title,
        url=urljoin(BASE, signup["href"]),
        source=NAME,
        organiser=facts.get("Arrangør") or None,
        prize_value=_number(value[1]) if value else None,
        deadline=_parse_deadline(facts["Slutter"], chips, url, today),
    )


def _parse_deadline(text: str, chips: str, url: str, today: date) -> date | None:
    if text.startswith("Ingen slutdato"):
        return None
    match = _DATE.search(text)
    if match is None:
        raise SourceError(f"{NAME}: cannot read the deadline {text!r} on {url}")
    day, month = int(match[1]), _MONTHS.index(match[2].lower()) + 1
    if match[3]:
        return date(int(match[3]), month, day)

    # The date is shown without a year, and may be more than a year away. The
    # "N dage tilbage" label tells which year it is; without it, assume the next.
    days_left = _DAYS_LEFT.search(chips)
    expected = today + timedelta(days=int(days_left[1])) if days_left else today
    candidates = []
    for year in range(expected.year - 1, expected.year + 5):
        try:
            candidates.append(date(year, month, day))
        except ValueError:  # 29 February
            continue
    if days_left:
        return min(candidates, key=lambda candidate: abs(candidate - expected))
    return next(candidate for candidate in candidates if candidate >= today)


def _text(element: Tag | None) -> str:
    return " ".join(element.get_text(" ").split()) if element else ""


def _number(text: str) -> int:
    return int(text.replace(".", ""))
