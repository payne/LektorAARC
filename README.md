# Ak-Sar-Ben Amateur Radio Club — Lektor site

A [Lektor](https://www.getlektor.com/) static-site version of https://aarc.runasp.net/.

## Running it

```sh
venv/bin/lektor server        # live preview + admin UI at http://localhost:5000/ (admin: /admin)
venv/bin/lektor build -O build # static output in ./build
```

Lektor is installed in `./venv` (Lektor 3.3). The local plugin in `packages/aarc-helpers`
is installed automatically on first run. Photo thumbnails need ImageMagick.

**Rebuild regularly** (e.g. a daily cron/CI job): upcoming events, the home-page "Next meeting"
card, and "this event has passed" notes are worked out from the date of the build.

## Layout

| Path | What it is |
| --- | --- |
| `content/` | Pages (`contents.lr`), Ham Hum PDFs and photos |
| `models/`, `flowblocks/` | Content models / repeatable blocks used by the admin UI |
| `templates/` | Jinja2 templates (`layout.html` holds the header, menu and footer) |
| `assets/` | CSS, JS, logo, favicon (copied as-is) |
| `databags/repeaters.json` | Repeater directory and weekly nets |
| `packages/aarc-helpers/` | Local plugin: `today()` in templates, `passed_event` test, heading anchors |

## Content models

| Section | Model | Notes |
| --- | --- | --- |
| `/` | `home` | Hero text and quick links; news and agenda come from `/news` and `/events` |
| `/about`, `/activities`, `/area-clubs`, `/get-licensed`, `/history`, `/new-ham-faq` | `page` | Markdown body. `## Heading {#anchor}` sets a heading's id |
| `/join`, `/eswap` | `html-page` | Raw HTML body |
| `/news/*` | `news-post` | `event_date` (optional) hides the post from the home page and shows a "this event has passed" note afterwards |
| `/events/*` | `event` | One record per dated event; kinds `meeting`, `testing`, `other`. Past events are hidden |
| `/ham-hums/<year>/` | `hh-year` | Each PDF is an attachment; its `.pdf.lr` file holds title, short label and page count |
| `/photos/<album>/` | `album` | Images are attachments with a caption (`.jpg.lr`); thumbnails are generated |
| `/videos` | `videos` | Flow of `video-section` and `video` (YouTube id) blocks |
| `/contacts` | `contacts` | Flow of `contact-group` and `contact` blocks |
| `/past-presidents` | `past-presidents` | Flow of `president` blocks |
| `/repeaters` | `repeaters` | Tables from `databags/repeaters.json` |

## Differences from the original site

The original is a dynamic ASP.NET application. A static site can't run its server-side features, so:

- **Contact form** (`/contacts`): replaced with a note pointing to the officer email addresses.
- **Ham Hum full-text search**: removed; issues are browsed by year.
- **eSwap listings** (`/eswap/new`, seller ads): the page is kept as captured (no current listings); posting ads needs an external service.
- **Recurring events**: the original generated meetings automatically. Here each event is a record under
  `content/events/`; add new ones in the admin UI (or copy an existing folder).
- URLs end in a slash (`/about/`); the original used `/about`. Most web servers redirect one to the other.
