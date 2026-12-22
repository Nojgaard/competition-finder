# Daily update and publishing

`.github/workflows/daily.yml` runs every day at 05:17 Danish time. It runs the
tests, refreshes the competitions, saves the state and publishes `site/` to
GitHub Pages at <https://nojgaard.github.io/competition-finder/>. Pull requests
run the tests only.

The page and this repository are public. `noindex` only asks search engines not
to list the page. GitHub Pages is free for public repositories, but needs a paid
plan if the repository is made private again
([GitHub docs](https://docs.github.com/en/pages/getting-started-with-github-pages/creating-a-github-pages-site)).

## Setup

1. Under Settings > Pages > Build and deployment, set Source to **GitHub
   Actions**.
2. Under Actions > Daily update, choose Run workflow on `main`. The address is
   shown on the run when it finishes.
3. In your GitHub notification settings, turn on notifications for Actions.
   GitHub sends them for scheduled runs to the person who created the workflow or
   last changed its schedule.

To stop publishing, disable the workflow under Actions > Daily update. To take
the page down as well, unpublish it under Settings > Pages.

## Rules of the sources

On 22 December 2026, vindgratis.dk's `robots.txt` allowed its listing and detail
pages and closed only `/go/` and `/soeg/`. No terms of use were found. So nothing
found forbids showing its listings here, but nothing explicitly allows it either.

On the same day, babysam.dk's `robots.txt` allowed its sitemap and competition
pages, and nothing about automated reading was found in its terms of sale.

## When something fails

The `build` job stops at the first step that fails, and the `deploy` job only runs
after it succeeds. If vindgratis.dk fails or returns nothing, the run turns red and
both the published page and the saved state stay as they were. If only publishing
fails, the new state is already saved, and the next run publishes it.

If only BabySam fails, the page is still published, and then the `report` job
turns the run red. BabySam's competitions that were already known stay on the
page until their deadline.

GitHub turns off schedules in public repositories after 60 days without activity
and does not define activity
([GitHub docs](https://docs.github.com/actions/managing-workflow-runs/disabling-and-enabling-a-workflow)).
The daily commits to the `state` branch may count, but that is not documented. So
each scheduled run also enables the workflow again. If the daily runs ever stop,
choose Enable workflow under Actions > Daily update.

## State

`data/competitions.json` is kept on a separate `state` branch, which the first
run creates. That keeps daily commits out of `main` and gives a history to go
back to. `scripts/state.sh` restores and saves it. A missing branch counts as a
first run, while any other error stops the run, so a network fault can't reset
the state. Don't delete the branch: it holds the first-seen dates and the ids
behind the "deltaget" ticks.
