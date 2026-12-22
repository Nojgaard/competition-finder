"""Competitions that BabySam runs on https://www.babysam.dk/

There is no list of them, so they are found in the sitemap, by the words in
their address. Often there are none. Competitions that BabySam only runs on
Facebook or Instagram are not found.
"""

import re
from datetime import date
from urllib.parse import urljoin, urlsplit

import httpx
from bs4 import BeautifulSoup

from ..models import Competition
from . import SourceError
from .common import MONTHS, PAUSE, Site, open_client

NAME = "babysam.dk"
BASE = "https://www.babysam.dk/"
REQUIRED = False

_LOCATION = re.compile(r"<loc>\s*(.*?)\s*</loc>")
# Whole words in the last part of the address, so not "genvind-din-normalvaegt".
_COMPETITION = re.compile(r"\b(vind|konkurrencer?|giveaway)\b")
_TERMS = re.compile(r"betingelser")
_DEADLINE = re.compile(
    rf"(?:til og med|slutter)(?: den| d\.)? (\d{{1,2}})\. ({'|'.join(MONTHS)}) (\d{{4}})",
    re.IGNORECASE,
)
_VALUE = re.compile(r"værdi(?: af| på)? ([\d.]*\d) kr", re.IGNORECASE)


def fetch() -> list[Competition]:
    with open_client() as client:
        return collect(client, PAUSE)


def collect(client: httpx.Client, pause: float) -> list[Competition]:
    site = Site(NAME, BASE, client, pause)
    competitions = []
    for url in filter(is_competition, _read_articles(site)):
        html = site.get(url, may_be_gone=True)
        if html is not None:
            competitions.append(parse(html, url))
    return competitions


def _read_articles(site: Site) -> list[str]:
    """The address of every page that isn't a product or a product list."""
    sitemaps = _LOCATION.findall(site.get(urljoin(BASE, "sitemap-index.xml")))
    articles = []
    for sitemap in sitemaps:
        if "articles" in sitemap:
            articles += _LOCATION.findall(site.get(sitemap))
    # Finding no competitions is normal, but finding no pages at all is not.
    if not articles:
        raise SourceError(f"{NAME}: no pages were found in the sitemap")
    return list(dict.fromkeys(articles))


def is_competition(url: str) -> bool:
    slug = urlsplit(url).path.rstrip("/").rpartition("/")[2]
    return bool(_COMPETITION.search(slug)) and not _TERMS.search(slug)


def parse(html: str, url: str) -> Competition:
    soup = BeautifulSoup(html, "html.parser")
    for element in soup(["script", "style", "noscript"]):
        element.decompose()
    text = _clean(soup.get_text(" "))
    # The page's main heading is an h2, and an h1 may belong to a sign-up form.
    headings = [_clean(heading.get_text(" ")) for heading in soup(["h1", "h2"])]
    title = next((h for h in headings if h.casefold().startswith("vind ")), None)
    deadline = _DEADLINE.search(text)
    if title is None or deadline is None:
        missing = "title" if title is None else "deadline"
        raise SourceError(f"{NAME}: cannot find the {missing} on {url}")
    try:
        last_day = date(
            int(deadline[3]), MONTHS.index(deadline[2].lower()) + 1, int(deadline[1])
        )
    except ValueError as error:
        raise SourceError(f"{NAME}: cannot read {deadline[0]!r} on {url}") from error
    value = _VALUE.search(text)
    return Competition(
        title=re.sub(r"\s+!", "!", title),
        url=url,
        source=NAME,
        organiser="BabySam",
        prize_value=int(value[1].replace(".", "")) if value else None,
        deadline=last_day,
    )


def _clean(text: str) -> str:
    return " ".join(text.split())
