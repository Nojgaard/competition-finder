"""The places competitions are collected from, one module per source.

A source module has a NAME and a fetch() that returns every competition it
finds. Add the module to SOURCES to include it in the daily run.
"""

from collections.abc import Iterable
from typing import Protocol

from ..models import Competition


class Source(Protocol):
    NAME: str

    def fetch(self) -> list[Competition]: ...


class SourceError(Exception):
    """A source did not deliver, so the page must not be updated."""


from . import vindgratis  # noqa: E402 - needs SourceError above

SOURCES: list[Source] = [vindgratis]


def fetch_all(sources: Iterable[Source]) -> list[Competition]:
    found: list[Competition] = []
    for source in sources:
        competitions = source.fetch()
        if not competitions:
            raise SourceError(f"{source.NAME} returned no competitions")
        found.extend(competitions)
    if not found:
        raise SourceError("There are no sources yet. Use --sample for sample data.")
    return found
