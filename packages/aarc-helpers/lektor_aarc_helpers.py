"""Small helpers for the Ak-Sar-Ben ARC site.

* ``today`` in templates: the build date, used to hide past events.
* ``site_data(name)`` and ``agenda_items()``: read the JSON files in
  ``assets/data/`` (meetings, events, repeaters, nets) so the build renders
  them too. ``assets/js/site.js`` renders the same files again in the
  browser, with the visitor's date; keep the two in step.
* ``claude_log()``: the entries of ``claude-log.md``, newest first, for the
  "About this site" page.
* Markdown headings get an ``id``: either an explicit ``{#anchor}`` at the
  end of the heading text, or a slug of the heading text. This keeps the
  in-page links (``/history#the-1950s``) of the original site working.
"""
import datetime
import json
import os
import re

from lektor.context import get_ctx
from lektor.pluginsystem import Plugin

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
