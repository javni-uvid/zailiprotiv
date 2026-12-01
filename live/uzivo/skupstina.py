"""Today in the Assembly beside the hall, for the live page (2 Dec 2026, the maintainer: "Napravi za sutra sve te
promene", of the local test of 1 Dec; the page's parts are odbori.py's). In the page's process, in memory only:
nothing of it is written under /data.

Two things are kept, each by a thread of its own, so that neither ever holds a page up:
- the days' events, from the site's file (config.ASSEMBLY_URL, zailiprotiv.dan_skupstine.publish), asked for at the
  start and every half hour; the last good copy stays when it does not come;
- the titles the broadcaster's channels show (config.CHANNELS_URL, 6 KB), asked for once a minute only on a day with
  a committee, a hearing or a conference, from 7 to 22 o'clock. A title older than three minutes counts for nothing: with
  the broadcaster silent, the list is as with no channels at all (no "uživo", the links), never stale.

`what(snap, video)` gives the page odbori.parts' `what`, or None when off (config.SHOW_ASSEMBLY) or without the site's
file: the page is then as it was. Only the standard library, as page.py."""
from __future__ import annotations

import hashlib
import html
import json
import logging
import re
import threading
import time
import urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

from . import config, mreza, odbori

log = logging.getLogger("skupstina")

EVENTS_EVERY = 1800  # seconds between readings of the site's file
CHANNELS_EVERY = 60  # … and of the channels, on a day with something on
CHANNELS_FRESH = 180  # a reading older than this says nothing
HOURS = (7, 22)  # the channels are read from 7 to 22 o'clock
# The broadcaster's page is asked as a browser asks it (tools/kanali.py does the same since 30 Nov 2026).
AGENT = "Mozilla/5.0 (X11; Linux x86_64; rv:128.0) Gecko/20100101 Firefox/128.0"


def channels(page: str) -> dict[str, str]:
    """`nsrsSvi.htm`: each channel's name and the title it shows ("" for none); as tools/kanali.py reads it."""
    out = {}
    for name, title in re.findall(r"<br>\s*([^<]+?)\s*<br>\s*<div[^>]*class=\"style\w+\"[^>]*>(.*?)</div>", page, re.S):
        out[" ".join(name.split())] = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", title)).split())
    return out


def _get(url: str, timeout: float = 15) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read(1 << 20).decode("utf-8", "replace")


def has_events(evs: list[dict]) -> bool:
    return any(e.get("vrsta") in ("odbor", "slusanje", "konferencija") for e in evs)


class Today:
    def __init__(self, tz: str = config.TZ, fetch_site=None, fetch_channels=None) -> None:
        self.tz = ZoneInfo(tz)
        self.days: dict[str, list[dict]] = {}
        self.titles: dict[str, str] = {}
        self.read_at = 0.0  # when the channels were last read well
        self._site = fetch_site or (lambda: mreza.site(config.ASSEMBLY_URL, timeout=10, whole=20))
        self._channels = fetch_channels or (lambda: _get(config.CHANNELS_URL))

    # -- reading -----------------------------------------------------------------------------------------------------
    def read_events(self) -> None:
        try:
            got = json.loads(self._site())
            days = got.get("dani") if isinstance(got, dict) else None
            if isinstance(days, dict):
                self.days = {d: [e for e in evs if isinstance(e, dict) and e.get("id")] for d, evs in days.items()
                             if isinstance(evs, list)}
        except Exception as exc:  # the last good copy stays
            log.warning("events not fetched (%s)", exc)

    def wanted(self, now: datetime) -> bool:
        """Whether the channels are worth reading now: a day with any event, in the day's hours."""
        return HOURS[0] <= now.hour < HOURS[1] and has_events(self.days.get(now.date().isoformat(), []))

    def read_channels(self, now: datetime | None = None) -> None:
        now = now or datetime.now(self.tz)
        if not self.wanted(now):
            return
        try:
            self.titles = channels(self._channels())
            self.read_at = time.time()
        except Exception as exc:  # stale titles go on their own (CHANNELS_FRESH)
            log.warning("channels not read (%s)", exc)

    def start(self, stop: threading.Event) -> None:
        def events():
            while not stop.is_set():
                self.read_events()
                stop.wait(EVENTS_EVERY)

        def chans():
            while not stop.is_set():
                self.read_channels()
                stop.wait(CHANNELS_EVERY)
        threading.Thread(target=events, name="skupstina-dogadjaji", daemon=True).start()
        threading.Thread(target=chans, name="skupstina-kanali", daemon=True).start()

    # -- for the page ------------------------------------------------------------------------------------------------
    def live(self, now: datetime, events: list[dict]) -> dict[str, str]:
        """The events on air, with their streams where the channel is sure (odbori.from_channels), from a fresh reading only."""
        if time.time() - self.read_at > CHANNELS_FRESH:
            return {}
        rows = [(now, ch, title, "") for ch, title in self.titles.items()]
        return odbori.from_channels(rows, now, events)

    def what(self, snap: dict, video: str = "", now: float | None = None) -> dict | None:
        if not config.SHOW_ASSEMBLY or not self.days:
            return None
        at = datetime.fromtimestamp(now or time.time(), self.tz)
        day = at.date().isoformat()
        today = self.days.get(day, [])
        on_air = snap.get("stanje") not in (None, "nema_prenosa", "nepoznato")
        return {"dan": day, "sada": at.timestamp(), "danas": today, "dalje": odbori.next_day(self.days, day),
                "uzivo": self.live(at, today), "video": video if on_air else ""}

    def mark(self, what: dict | None) -> str:
        """What the part depends on besides the snapshot, short: the drawn part is kept while this stays (main._part)."""
        if what is None:
            return ""
        minute = int(what["sada"] // 60)
        return hashlib.blake2s(json.dumps([minute, sorted(what["uzivo"].items()), what["video"], len(what["danas"])],
                                          ensure_ascii=False).encode(), digest_size=6).hexdigest()

