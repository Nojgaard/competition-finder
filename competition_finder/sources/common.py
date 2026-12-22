"""What the sources share: polite fetching and Danish dates."""

import time
from urllib.parse import urljoin
from urllib.robotparser import RobotFileParser

import httpx

from . import SourceError

USER_AGENT = "competition-finder"
PAUSE = 2.0
"""Seconds between requests."""

MONTHS = (
    "januar", "februar", "marts", "april", "maj", "juni", "juli",
    "august", "september", "oktober", "november", "december",
)


def open_client() -> httpx.Client:
    return httpx.Client(headers={"User-Agent": USER_AGENT}, timeout=30, follow_redirects=True)


class Site:
    """Fetches pages slowly, and only those robots.txt allows."""

    def __init__(self, name: str, base: str, client: httpx.Client, pause: float) -> None:
        self._name = name
        self._client = client
        self._pause = pause
        self._robots = RobotFileParser()
        self._robots.parse((self._request(urljoin(base, "robots.txt")) or "").splitlines())

    def get(self, url: str, may_be_gone: bool = False) -> str | None:
        if not self._robots.can_fetch(USER_AGENT, url):
            raise SourceError(f"{self._name}: robots.txt no longer allows {url}")
        time.sleep(self._pause)
        html = self._request(url)
        if html is None and not may_be_gone:
            raise SourceError(f"{self._name}: {url} does not exist any more")
        return html

    def _request(self, url: str) -> str | None:
        try:
            response = self._client.get(url)
            if response.status_code in (404, 410):
                return None
            response.raise_for_status()
        except httpx.HTTPError as error:
            raise SourceError(f"{self._name}: could not read {url}: {error}") from error
        return response.text
