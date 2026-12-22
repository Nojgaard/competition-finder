# Daily update and publishing

`.github/workflows/daily.yml` runs every day at 05:17 Danish time. It runs the
tests, refreshes the competitions, saves the state and publishes `site/` to
Cloudflare Pages. Pull requests run the tests only.

## Why Cloudflare Pages

GitHub Pages works from a private repository only on a paid GitHub plan, and
the published site is still public
([GitHub docs](https://docs.github.com/en/pages/getting-started-with-github-pages/creating-a-github-pages-site)).
Cloudflare Pages takes the built page from any repository.

The page is public: anyone with the address can open it. `noindex` only asks
search engines not to list it. See [Adding a login](#adding-a-login) to change
that.

## Setup

Nothing is published until step 4, because the `publish` job is skipped while
the `CLOUDFLARE_PAGES_PROJECT` variable is missing.

1. **Create the Pages project.** With a free Cloudflare account and Node.js on
   your computer, run the commands below. Pick a name that is hard to guess. The
   address becomes `https://<name>.pages.dev`.

   ```sh
   npx wrangler login
   npx wrangler pages project create <name> --production-branch=main
   ```

2. **Create an API token** in the Cloudflare dashboard with the single
   permission Account > Cloudflare Pages > Edit
   ([Cloudflare docs](https://developers.cloudflare.com/pages/how-to/use-direct-upload-with-continuous-integration/)).

3. **Add two repository secrets** in GitHub under Settings > Secrets and
   variables > Actions > Secrets: `CLOUDFLARE_API_TOKEN` and
   `CLOUDFLARE_ACCOUNT_ID`.

4. **Turn publishing on.** On the Variables tab of the same page, add
   `CLOUDFLARE_PAGES_PROJECT` with the project name.
   Wait until the first source is merged, because the daily run fails without
   one.

   On 22 December 2026, vindgratis.dk's `robots.txt` allowed its listing and
   detail pages and closed only `/go/` and `/soeg/`. No terms of use were found.
   So nothing found forbids showing its listings here, but nothing explicitly
   allows it either.

5. **Try it.** Under Actions > Daily update, choose Run workflow on `main`. Then
   check that the page opens.

6. **Check failure emails.** In your GitHub notification settings, turn on
   notifications for Actions. GitHub sends them for scheduled runs to the person
   who created the workflow or last changed its schedule.

To stop publishing, delete the `CLOUDFLARE_PAGES_PROJECT` variable. The last
published page stays up until you delete the Pages project.

## Adding a login

To limit the page to people you choose, follow
["Enable Access on your `*.pages.dev` domain"](https://developers.cloudflare.com/pages/platform/known-issues/).
Both the main address and the preview addresses need a policy, since every
deployment also gets its own preview address. Add the allowed email addresses to
both. Cloudflare asks for payment details when you first set this up, but says it
does not charge on the Free plan
([Cloudflare docs](https://developers.cloudflare.com/cloudflare-one/setup/)).

## When something fails

The `publish` job stops at the first step that fails, and publishing is the last
step. If a source fails or returns nothing, the run turns red and both the
published page and the saved state stay as they were. If only publishing fails,
the new state is already saved, and the next run publishes it.

## State

`data/competitions.json` is kept on a separate `state` branch, which the first
run creates. That keeps daily commits out of `main` and gives a history to go
back to. `scripts/state.sh` restores and saves it. A missing branch counts as a
first run, while any other error stops the run, so a network fault can't reset
the state. Don't delete the branch: it holds the first-seen dates and the ids
behind the "deltaget" ticks.
