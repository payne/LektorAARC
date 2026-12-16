"""Small helpers for the Ak-Sar-Ben ARC site.

* ``today`` in templates: the build date, used to hide past events.
* Markdown headings get an ``id``: either an explicit ``{#anchor}`` at the
  end of the heading text, or a slug of the heading text. This keeps the
  in-page links (``/history#the-1950s``) of the original site working.
"""
import datetime
import re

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


class AarcHelpersPlugin(Plugin):
    name = "AARC helpers"
    description = "Build-date global and heading anchors for the AARC site."

    def on_setup_env(self, **extra):
        self.env.jinja_env.globals["today"] = datetime.date.today
        self.env.jinja_env.tests["passed_event"] = _passed_event

    def on_markdown_config(self, config, **extra):
        config.renderer_mixins.append(HeadingIdMixin)
