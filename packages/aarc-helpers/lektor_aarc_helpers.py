"""Small helpers for the Ak-Sar-Ben ARC site.

* ``today`` in templates: the build date, used to hide past events.
* ``site_data(name)`` and ``agenda_items()``: read the JSON files in
  ``assets/data/`` (meetings, events, repeaters, nets) so the build renders
  them too. ``assets/js/site.js`` renders the same files again in the
  browser, with the visitor's date; keep the two in step.
* ``contacts`` filter: turns ``contact:<id>`` links (``[](contact:board)`` in
  Markdown, ``<a href="contact:board"></a>`` in HTML) into ``mailto:`` links
  with the address from ``assets/data/contacts.json``; an empty link text
  becomes the address. ``layout.html`` runs every page body through it, so the
  JSON file is the only place an officer address is written down.
* ``claude_log()``: the entries of ``claude-log.md``, newest first, for the
  "About this site" page.
* ``site_version()``: the git commit being built and its date in Central time.
  Used by ``version.json`` (polled by pages to notice a new deploy), ``sw.js``
  (the service worker's cache is named after the commit) and "About this site".
* Markdown headings get an ``id``: either an explicit ``{#anchor}`` at the
  end of the heading text, or a slug of the heading text. This keeps the
  in-page links (``/history#the-1950s``) of the original site working.
"""
import datetime
import json
import os
import re
import subprocess

from lektor.context import get_ctx
from lektor.pluginsystem import Plugin
from markupsafe import Markup

_EXPLICIT_ID = re.compile(r"\s*\{#([A-Za-z0-9_-]+)\}\s*$")


def _slugify(text):
    text = re.sub(r"<[^>]+>", "", text).lower()
    text = re.sub(r"[^a-z0-9\s-]", "", text)
    return re.sub(r"[\s-]+", "-", text).strip("-") or "section"


class HeadingIdMixin:
    def header(self, text, level, raw=None):
        match = _EXPLICIT_ID.search(text)
        if match:
            anchor = match.group(1)
            text = text[: match.start()]
        else:
            anchor = _slugify(text)
        return '<h%d id="%s">%s</h%d>\n' % (level, anchor, text, level)


def _passed_event(record):
    """True for a news post about an event that has already happened."""
    try:
        event_date = record["event_date"]
    except KeyError:
        return False
    return isinstance(event_date, datetime.date) and event_date < datetime.date.today()


_TIME = re.compile(r"(\d{1,2})(?::(\d{2}))?\s*([AP])M", re.I)


def time_sort_key(time):
    """Minutes after midnight of the first time in "7:30 PM – 9 PM" (unknown times sort last)."""
    match = _TIME.search(time or "")
    if not match:
        return 24 * 60
    hour = int(match.group(1)) % 12 + (12 if match.group(3).upper() == "P" else 0)
    return hour * 60 + int(match.group(2) or 0)


def meeting_program(meeting):
    """ "Topic by Speaker", or whichever of the two is given."""
    topic = (meeting.get("topic") or "").strip()
    speaker = (meeting.get("speaker") or "").strip()
    if topic and speaker:
        return "%s by %s" % (topic, speaker)
    return topic or speaker


_LOG_HEADING = re.compile(r"^##\s+(\d{4}-\d{2}-\d{2})\s*[—–-]\s*(.*?)\s*$")


def parse_claude_log(text):
    """``## YYYY-MM-DD — Title`` sections of the log as dicts (date, title, slug, body), file order."""
    entries, current, fence = [], None, False
    for line in text.splitlines():
        if line.lstrip().startswith(("```", "~~~")):
            fence = not fence
        match = None if fence else _LOG_HEADING.match(line)
        if match:
            current = {"date": match.group(1), "title": match.group(2), "body": []}
            entries.append(current)
        elif current is not None:
            current["body"].append(line)
    seen = {}
    for n, e in enumerate(entries, 1):
        e["body"] = "\n".join(e["body"]).strip()
        e["number"] = n
        slug = "log-%s-%s" % (e["date"], _slugify(e["title"]))
        seen[slug] = seen.get(slug, 0) + 1
        e["slug"] = slug if seen[slug] == 1 else "%s-%d" % (slug, seen[slug])
    return entries


_CONTACT_LINK = re.compile(r'(<a\b[^>]*?\bhref=")contact:([A-Za-z0-9_-]+)("[^>]*>)(\s*</a>)?')


def contact_emails(data):
    """``{id: email}`` from contacts.json: ids of contacts, and of groups that have an email."""
    emails = {}
    for group in data.get("groups", []):
        if group.get("id") and group.get("email"):
            emails[group["id"]] = group["email"]
        for contact in group.get("contacts", []):
            email = contact.get("email") or group.get("email")
            if contact.get("id") and email:
                emails[contact["id"]] = email
    return emails


def link_contacts(html, emails):
    """Replace ``contact:<id>`` hrefs with ``mailto:`` links; fill empty links with the address."""
    def replace(match):
        key = match.group(2)
        if key not in emails:
            raise ValueError("contact:%s is not an id in assets/data/contacts.json (ids: %s)"
                             % (key, ", ".join(sorted(emails))))
        email = emails[key]
        link = match.group(1) + "mailto:" + email + match.group(3)
        return link + email + "</a>" if match.group(4) is not None else link
    return _CONTACT_LINK.sub(replace, html)


CENTRAL = "America/Chicago"


def _git(root, *args):
    try:
        out = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, timeout=10, check=True)
        return out.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def _central(moment):
    """ "December 17, 2026 at 8:42 AM CST" """
    from zoneinfo import ZoneInfo  # pylint: disable=import-outside-toplevel

    local = moment.astimezone(ZoneInfo(CENTRAL))
    return "%s %d, %d at %d:%02d %s %s" % (
        local.strftime("%B"), local.day, local.year, (local.hour % 12) or 12, local.minute,
        "AM" if local.hour < 12 else "PM", local.tzname())


class AarcHelpersPlugin(Plugin):
    name = "AARC helpers"
    description = "Build-date global and heading anchors for the AARC site."

    def on_setup_env(self, **extra):
        self.env.jinja_env.globals["today"] = datetime.date.today
        self.env.jinja_env.tests["passed_event"] = _passed_event
        self.env.jinja_env.globals["site_data"] = self.site_data
        self.env.jinja_env.globals["agenda_items"] = self.agenda_items
        self.env.jinja_env.globals["meeting_program"] = meeting_program
        self.env.jinja_env.globals["claude_log"] = self.claude_log
        self.env.jinja_env.globals["site_version"] = self.site_version
        self.env.jinja_env.filters["contacts"] = self.contacts_filter

    def contacts_filter(self, html):
        """Jinja filter: resolve ``contact:<id>`` links (see ``link_contacts``)."""
        text = str(html)
        if "contact:" not in text:
            return html
        return Markup(link_contacts(text, contact_emails(self.site_data("contacts"))))

    def site_version(self):
        """The commit being built: short and full hash, commit time (ISO and Central), build time."""
        if getattr(self, "_version", None) is None:
            root = self.env.root_path
            full = _git(root, "rev-parse", "HEAD")
            committed = _git(root, "log", "-1", "--format=%cI")
            # Uncommitted changes (a local build) are marked, so the version differs from the deployed one.
            dirty = bool(_git(root, "status", "--porcelain", "--untracked-files=no"))
            now = datetime.datetime.now(datetime.timezone.utc)
            moment = datetime.datetime.fromisoformat(committed) if committed else now
            short = full[:7] if full else "unknown"
            self._version = {
                "commit": short + ("-dirty" if dirty else ""),
                "commit_full": full,
                "commit_url": "https://github.com/payne/LektorAARC/commit/" + full if full else "",
                "updated": moment.isoformat(),
                "updated_central": _central(moment),
                "built": now.replace(microsecond=0).isoformat(),
            }
        return self._version

    def on_before_build_all(self, builder, **extra):
        self._version = None  # the server rebuilds after commits: look again

    def claude_log(self):
        """Entries of claude-log.md (project root), newest first."""
        path = os.path.join(self.env.root_path, "claude-log.md")
        ctx = get_ctx()
        if ctx is not None:
            ctx.record_dependency(path)
        with open(path, encoding="utf-8") as f:
            return list(reversed(parse_claude_log(f.read())))

    def site_data(self, name):
        """The parsed contents of ``assets/data/<name>.json``."""
        path = os.path.join(self.env.root_path, "assets", "data", name + ".json")
        ctx = get_ctx()
        if ctx is not None:
            ctx.record_dependency(path)
        with open(path, encoding="utf-8") as f:
            return json.load(f)

    def agenda_items(self):
        """Club meetings and other events as one list, sorted by date and time.

        Each item has ``date`` (a date), ``title``, ``kind``, ``time``, ``link``,
        ``details`` (the program, or else the location) and, for meetings, ``program``.
        """
        data = self.site_data("meetings")
        defaults = data.get("defaults", {})
        items = []
        for m in data.get("meetings", []):
            program = meeting_program(m)
            location = m.get("location") or defaults.get("location", "")
            items.append({
                "date": m["date"], "kind": "meeting",
                "title": m.get("title") or defaults.get("title", "Club meeting"),
                "time": m.get("time") or defaults.get("time", ""),
                "link": m.get("link", ""), "program": program, "location": location,
                "details": program or location,
            })
        for e in self.site_data("events"):
            items.append(dict(e, kind=e.get("kind") or "other",
                              details=e.get("program") or e.get("location", "")))
        for item in items:
            item["date"] = datetime.date.fromisoformat(item["date"])
        items.sort(key=lambda i: (i["date"], time_sort_key(i.get("time")), i["title"]))
        return items

    def on_markdown_config(self, config, **extra):
        config.renderer_mixins.append(HeadingIdMixin)
