"""The competition record that every source produces."""

from dataclasses import dataclass
from datetime import date
from urllib.parse import urlsplit


@dataclass(frozen=True, kw_only=True)
class Competition:
    title: str
    url: str
    """Sign-up link."""
    source: str
    organiser: str | None = None
    prize_value: int | None = None
    """Whole Danish kroner."""
    deadline: date | None = None
    """The last day on which you can enter."""
    sample: bool = False
    """Invented data, marked as such on the page."""

    # Filled in by the pipeline, not by sources.
    id: str = ""
    """Stays the same between runs, because the browser's ticks refer to it."""
    first_seen: date | None = None
    last_seen: date | None = None

    def __post_init__(self) -> None:
        if not self.title.strip():
            raise ValueError("A competition needs a title")
        parts = urlsplit(self.url)
        if parts.scheme not in ("http", "https") or not parts.netloc:
            raise ValueError(f"Not a web link: {self.url!r}")
