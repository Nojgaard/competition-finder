"""Keep known competitions in a JSON file between runs."""

import json
from collections.abc import Iterable
from dataclasses import asdict
from datetime import date
from pathlib import Path

from .models import Competition

_DATE_FIELDS = ("deadline", "first_seen", "last_seen")


def load(path: Path) -> list[Competition]:
    if not path.exists():
        return []
    records = json.loads(path.read_text(encoding="utf-8"))
    for record in records:
        for field in _DATE_FIELDS:
            if record[field] is not None:
                record[field] = date.fromisoformat(record[field])
    return [Competition(**record) for record in records]


def save(path: Path, competitions: Iterable[Competition]) -> None:
    records = [asdict(c) for c in competitions]
    text = json.dumps(records, ensure_ascii=False, indent=2, default=date.isoformat)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text + "\n", encoding="utf-8")
