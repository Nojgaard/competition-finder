"""The places competitions are collected from, one module per source.

A source module has a NAME, a fetch() that returns every competition it finds,
and REQUIRED. If a required source fails or finds nothing, the page is not
updated. Other sources may find nothing, and if one fails, the page is updated
without it and the problem is reported. Add the module to SOURCES to include it
in the daily run.
"""

from collections.abc import Iterable
from typing import Protocol

from ..models import Competition


class Source(Protocol):
    NAME: str
    REQUIRED: bool

    def fetch(self) -> list[Competition]: ...


class SourceError(Exception):
    """A source did not deliver."""


from . import babysam, vindgratis  # noqa: E402 - needs SourceError above

SOURCES: list[Source] = [vindgratis, babysam]


def fetch_all(sources: Iterable[Source]) -> tuple[list[Competition], list[SourceError]]:
    """What the sources found, and what went wrong in those that aren't required."""
    found: list[Competition] = []
    problems: list[SourceError] = []
    for source in sources:
        try:
            competitions = source.fetch()
        except SourceError as error:
            if source.REQUIRED:
                raise
            problems.append(error)
            continue
        if source.REQUIRED and not competitions:
            raise SourceError(f"{source.NAME} returned no competitions")
        found.extend(competitions)
    if not found:
        raise SourceError("No source returned any competitions. Use --sample for sample data.")
    return found, problems
