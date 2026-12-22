# Ak-Sar-Ben Amateur Radio Club — Lektor site

A [Lektor](https://www.getlektor.com/) static-site version of https://aarc.runasp.net/.

## Running it

```sh
venv/bin/lektor server        # live preview + admin UI at http://localhost:5000/ (admin: /admin)
venv/bin/lektor build -O build # static output in ./build
```

Lektor is installed in `./venv` (Lektor 3.3). The local plugin in `packages/aarc-helpers`
is installed automatically on first run. Photo thumbnails need ImageMagick.

**Rebuild regularly** (e.g. a daily cron/CI job): "this event has passed" notes on news posts are
worked out from the date of the build. Meetings and events are also re-checked in the browser (see below).

## Layout

| Path | What it is |
| --- | --- |
| `content/` | Pages (`contents.lr`), Ham Hum PDFs and photos |
| `models/`, `flowblocks/` | Content models / repeatable blocks used by the admin UI |
| `templates/` | Jinja2 templates (`layout.html` holds the header, menu and footer) |
| `assets/` | CSS, JS, logo, favicon, app manifest and icons (copied as-is) |
| `assets/data/*.json` | Meetings, events, repeaters, nets and contacts (see [Data files](#data-files)) |
| `packages/aarc-helpers/` | Local plugin: `today()` and the JSON data helpers in templates, `contacts` filter, `passed_event` test, heading anchors |

## Content models

| Section | Model | Notes |
| --- | --- | --- |
| `/` | `home` | Hero text and quick links; news and agenda come from `/news` and `/events` |
| `/about`, `/activities`, `/area-clubs`, `/get-licensed`, `/history`, `/new-ham-faq` | `page` | Markdown body. `## Heading {#anchor}` sets a heading's id |
| `/join`, `/eswap` | `html-page` | Raw HTML body |
| `/news/*` | `news-post` | `event_date` (optional) hides the post from the home page and shows a "this event has passed" note afterwards |
| `/ham-hums/<year>/` | `hh-year` | Issues 1951–2026 are stored in the GitHub release (see below) and listed in the year's `archived` blocks. A new issue can simply be attached to its year (its `.pdf.lr` holds title, short label and page count) |
| `/photos/<album>/` | `album` | Images are attachments with a caption (`.jpg.lr`); thumbnails are generated |
| `/videos` | `videos` | Flow of `video-section` and `video` (YouTube id) blocks |
| `/contacts` | `contacts` | Lede and text after the list; the list comes from `contacts.json` |
| `/past-presidents` | `past-presidents` | Flow of `president` blocks |
| `/events` | `events` | Lede, regular meeting venue and note; the calendar comes from `meetings.json` and `events.json` |
| `/repeaters` | `repeaters` | Club repeater box and nets intro; the tables come from `repeaters.json` and `nets.json` |

## Data files

Lists that change often are JSON files in `assets/data/`, served at `/data/<name>.json`. Edit them
directly (in a text editor or on GitHub) and push.

| File | Drives | Entries |
| --- | --- | --- |
| `meetings.json` | Home "Next meeting" card, "Coming up", `/events` | `defaults` (`title`, `time`, `location`) and `meetings`: `date` (YYYY-MM-DD), `topic`, `speaker`; optional `time`, `location`, `title`, `link` override the defaults |
| `events.json` | "Coming up", `/events` | `date`, `title`, `kind` (`testing` or `other`), `time` (e.g. `7:30 PM`), `location`, `link` |
| `repeaters.json` | `/repeaters` tables | One entry per band: `id`, `name`, `repeaters` (`output`, `offset`, `call`, `tone`, `sponsor`, `notes`, `club`) |
| `nets.json` | `/repeaters` weekly nets | One entry per day: `day`, `nets` (`time`, `freq`, `name`) |
| `contacts.json` | `/contacts` list, and every officer email on the site | `groups`: `heading`, optional `id` and `email`, `contacts` (`id`, `role`, `call`, `email`, optional `name`). A contact without `email` uses its group's |

The files are used twice: the build renders them into the pages (so they work without JavaScript),
and `assets/js/site.js` renders them again in the browser using the visitor's date. So the next
meeting and the calendar move on by themselves after a meeting has passed, without a rebuild, and
the nets list marks today's day. (`contacts.json` is only used by the build: a change shows after the next deploy.) Items are sorted by date and then by the first time in `time`.
The Jinja side is in `templates/macros/agenda.html` and `packages/aarc-helpers`; keep it in step
with `site.js` when changing what is shown.

### Officer emails

`contacts.json` is the only place officer addresses are written. Elsewhere, link to a contact by its
`id` (or a group's `id`, such as `board`) and the build fills in the address:

- Markdown: `[](contact:board)` shows the address; `[write to us](contact:membership)` keeps your text.
- HTML fields: `<a href="contact:membership"></a>` (or with your own link text).

An unknown id stops the build with a list of the valid ids. Addresses that aren't on the contacts page
(`M2M@`, `equipment-committee@`) are still written directly in their pages.

## App (PWA) and updates

The site can be installed as an app (`assets/manifest.webmanifest`, icons in `assets/icons/`), and a
service worker (`templates/sw.js`, built to `/sw.js`) keeps a copy of the main pages, data and styles so
they work offline. Pages and JSON are always fetched fresh when online; styles, scripts and pictures are
served from the saved copy (their URLs change when they do), and the saved copy is replaced on every
deploy because its cache is named after the git commit.

Each build writes `/version.json` (commit, commit time in Central time) and puts the commit in every
page (`<meta name="site-version">`). `assets/js/site.js` checks `version.json` on load, every 10 minutes
and when the tab comes back into view; if the commit differs, it offers to reload. The "About this
site" page shows the last update and commit, and has "Check for updates" and "Reload the whole site"
(which clears the service worker and saved copy). A build with uncommitted changes is marked `-dirty`.

## Ham Hum PDFs (GitHub release)

GitHub Pages sites are limited to 1 GB, and the newsletter scans alone are about 890 MB. So the PDFs
are stored as files of the GitHub release
[`ham-hums-archive`](https://github.com/payne/LektorAARC/releases/tag/ham-hums-archive), and the archive
page links to them (`archive_url` on `content/ham-hums/contents.lr`). **Don't delete that release.**
Release files download rather than open in the browser tab.

New issues can be attached to their year page in the admin UI and are served from Pages. When those
add up, move them into the release:

```sh
gh release upload ham-hums-archive content/ham-hums/2027/*.pdf
python3 tools/archive_hamhums.py      # replaces uploaded PDFs with archive entries
```

## Differences from the original site

The original is a dynamic ASP.NET application. A static site can't run its server-side features, so:

- **Contact form** (`/contacts`): replaced with a note pointing to the officer email addresses.
- **Ham Hum full-text search**: removed; issues are browsed by year.
- **eSwap listings** (`/eswap/new`, seller ads): the page is kept as captured (no current listings); posting ads needs an external service.
- **Recurring events**: the original generated meetings automatically. Here each meeting is an entry in
  `assets/data/meetings.json` (edit the file; the admin UI doesn't edit it).
- URLs end in a slash (`/about/`); the original used `/about`. Most web servers redirect one to the other.
