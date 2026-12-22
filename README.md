# Competition finder

Builds a personal, static page in Danish that lists competitions with baby prizes, sorted by deadline.

Competitions come from [vindgratis.dk](https://www.vindgratis.dk/): everything in its children's category, plus whatever matches a keyword in its other categories. BabySam's own competitions come from [babysam.dk](https://www.babysam.dk/). Collecting takes a minute or two, because it pauses between requests.

```sh
pip install -e ".[dev]"
python -m competition_finder --sample   # writes site/index.html
python -m competition_finder            # collects real competitions
pytest
```

Without `--sample`, the command collects from every source in `competition_finder/sources/`, updates `data/competitions.json` and writes the page. If vindgratis.dk fails or returns nothing, the command fails and writes nothing. If only BabySam fails, the page is still written, and the command prints a warning and exits with code 3.

## Adding a source

Add a module in `competition_finder/sources/` with a `NAME`, a `fetch()` that returns a list of `Competition`, and `REQUIRED` (whether the page may be updated without it), and add it to `SOURCES`. Leave unknown details as `None`. Deduplication, expiry and sorting happen afterwards.

## vindgratis.dk

- `robots.txt` allows the listing and detail pages and closes `/go/` and `/soeg/`. It is checked again on every run.
- The site's sign-up links go through `/go/`. They are saved for you to click, but never opened by the code. Some are affiliate links.
- Its category pages repeat some cards and leave a few competitions out, so the lists of new and soon-ending competitions are read too. One can still be missed.
- The keywords cover baby gear, pregnancy, newborns and a few baby brands. They are in `competition_finder/sources/vindgratis.py`, and match anywhere in the title or organiser name.

## babysam.dk

- `robots.txt` allows the sitemap and the competition pages. It is checked again on every run.
- BabySam has no list of its competitions, so they are found by the words "vind", "konkurrence" or "giveaway" in the addresses in its sitemap. Often there are none, and that is not an error.
- Competitions that run only on Facebook or Instagram are not found.
- Each competition page is written by hand. If the title or deadline can't be read, BabySam counts as failed.

## Rules that are guesses

- "baby" is a keyword too, so prizes from shops such as BabySam are found. It can also match things that are not for babies.
- If vindgratis.dk gives no prize value, a value stated in the title is used.

- You can still enter on the deadline day itself, in Danish time.
- Competitions without a deadline come last. They disappear 14 days after a source last listed them.
- Two records are the same competition if they have the same link, or the same title plus the same organiser or deadline with nothing contradicting it.
- A new round on the same link, after the old deadline has passed, is a new competition and starts unticked.
