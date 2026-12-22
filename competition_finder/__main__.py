"""Build the page: python -m competition_finder [--sample]"""

import argparse
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from . import page, pipeline, store
from .sources import SOURCES, SourceError, fetch_all, sample

# The page was written, but a source that isn't required failed. The daily
# workflow publishes the page and then reports the failure.
INCOMPLETE = 3


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="competition_finder", description=__doc__)
    parser.add_argument(
        "--sample", action="store_true", help="use sample data and leave the state alone"
    )
    parser.add_argument("--state", type=Path, default=Path("data/competitions.json"))
    parser.add_argument("--output", type=Path, default=Path("site/index.html"))
    args = parser.parse_args(argv)

    today = datetime.now(ZoneInfo("Europe/Copenhagen")).date()
    problems = []
    if args.sample:
        competitions = pipeline.merge([], sample.make(today), today)
    else:
        try:
            found, problems = fetch_all(SOURCES)
        except SourceError as error:
            print(f"Error: {error}", file=sys.stderr)
            return 1
        competitions = pipeline.merge(store.load(args.state), found, today)

    competitions = pipeline.sort_by_deadline(competitions)
    html = page.render(competitions, today)
    if not args.sample:
        store.save(args.state, competitions)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(html, encoding="utf-8")
    print(f"Wrote {len(competitions)} competitions to {args.output}")
    for problem in problems:
        print(f"Warning: the page was written without a source: {problem}", file=sys.stderr)
    return INCOMPLETE if problems else 0


if __name__ == "__main__":
    sys.exit(main())
