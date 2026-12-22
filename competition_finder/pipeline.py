"""Deduplicate, expire and sort competitions."""

import hashlib
import re
from collections.abc import Iterable
from dataclasses import replace
from datetime import date, timedelta
from urllib.parse import parse_qsl, urlencode, urlsplit

from .models import Competition

# Guess: a competition without a deadline is dropped once no source has listed
# it for this long.
UNDATED_GRACE = timedelta(days=14)

_TRACKING_PARAM = re.compile(r"utm_.*|fbclid|gclid|mc_cid|mc_eid", re.IGNORECASE)


def normalise_url(url: str) -> str:
    """Reduce a link to what identifies the page, for comparison only."""
    parts = urlsplit(url)
    host = (parts.hostname or "").removeprefix("www.")
    if parts.port and parts.port not in (80, 443):
        host = f"{host}:{parts.port}"
    params = [
        (key, value)
        for key, value in parse_qsl(parts.query, keep_blank_values=True)
        if not _TRACKING_PARAM.fullmatch(key)
    ]
    query = f"?{urlencode(sorted(params))}" if params else ""
    return f"{host}{parts.path.rstrip('/')}{query}"


def _normalise_text(text: str | None) -> str:
    return " ".join(re.findall(r"\w+", (text or "").casefold()))


def is_same(a: Competition, b: Competition) -> bool:
    """Whether two records describe the same competition.

    The same link is enough. Otherwise the titles must match, the organiser and
    deadline must not contradict each other, and at least one of those two must
    be known on both sides: "Vind en barnevogn" alone is too common a title.
    """
    if normalise_url(a.url) == normalise_url(b.url):
        return True
    if _normalise_text(a.title) != _normalise_text(b.title):
        return False
    organisers = _normalise_text(a.organiser), _normalise_text(b.organiser)
    deadlines = a.deadline, b.deadline
    known_pairs = [pair for pair in (organisers, deadlines) if all(pair)]
    return bool(known_pairs) and all(x == y for x, y in known_pairs)


def _make_id(competition: Competition) -> str:
    # The deadline is included so that a new round on the same page is unticked.
    key = f"{normalise_url(competition.url)}|{competition.deadline or ''}"
    return hashlib.sha256(key.encode()).hexdigest()[:12]


def _combine(old: Competition, new: Competition) -> Competition:
    """Take the new record, but keep its history and any detail it lacks."""
    return replace(
        new,
        organiser=new.organiser or old.organiser,
        prize_value=new.prize_value if new.prize_value is not None else old.prize_value,
        deadline=new.deadline or old.deadline,
        id=old.id,
        first_seen=old.first_seen,
    )


def merge(
    known: Iterable[Competition], found: Iterable[Competition], today: date
) -> list[Competition]:
    """Add what the sources found today to what is already known."""
    merged = [c for c in known if not is_expired(c, today)]
    for new in found:
        new = replace(new, id=_make_id(new), first_seen=today, last_seen=today)
        # An expired record must not overwrite, or be revived by, a live one.
        if is_expired(new, today):
            continue
        for index, old in enumerate(merged):
            if is_same(old, new):
                merged[index] = _combine(old, new)
                break
        else:
            merged.append(new)
    return merged


def is_expired(competition: Competition, today: date) -> bool:
    """You can still enter on the deadline day itself."""
    if competition.deadline is not None:
        return competition.deadline < today
    last_seen = competition.last_seen
    return last_seen is not None and today - last_seen > UNDATED_GRACE


def sort_by_deadline(competitions: Iterable[Competition]) -> list[Competition]:
    """Soonest deadline first, and those without a deadline last."""
    return sorted(
        competitions,
        key=lambda c: (c.deadline is None, c.deadline or date.max, c.title.casefold()),
    )
