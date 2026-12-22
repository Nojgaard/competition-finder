# Competition finder

Builds a personal, static page in Danish that lists competitions with baby prizes, sorted by deadline.

There is no real source yet, so only the sample data works.

```sh
pip install -e ".[dev]"
python -m competition_finder --sample   # writes site/index.html
pytest
```

Without `--sample`, the command collects from every source in `competition_finder/sources/`, updates `data/competitions.json` and writes the page. If a source fails or returns nothing, the command fails and writes nothing.

## Adding a source

Add a module in `competition_finder/sources/` with a `NAME` and a `fetch()` that returns a list of `Competition`, and add it to `SOURCES`. Leave unknown details as `None`. Deduplication, expiry and sorting happen afterwards.

## Rules that are guesses

- You can still enter on the deadline day itself, in Danish time.
- Competitions without a deadline come last. They disappear 14 days after a source last listed them.
- Two records are the same competition if they have the same link, or the same title plus the same organiser or deadline with nothing contradicting it.
- A new round on the same link, after the old deadline has passed, is a new competition and starts unticked.
