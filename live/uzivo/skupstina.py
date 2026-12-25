"""Today in the Assembly beside the hall, for the live page (2 Dec 2026, the maintainer: "Napravi za sutra sve te
promene", of the local test of 1 Dec; the page's parts are odbori.py's). In the page's process, in memory only:
nothing of it is written under /data.

Two things are kept, each by a thread of its own, so that neither ever holds a page up:
- the days' events, from the site's file (config.ASSEMBLY_URL, zailiprotiv.dan_skupstine.publish), asked for at the
  start and every half hour; the last good copy stays when it does not come. Today's and tomorrow's, fresher, from the
  logging's state too (2 Dec 2026, the maintainer: "moramo praviti redovna citanja da bi uhvatili konferencije"): the
  runner reads the calendar every ten minutes and puts the two days there as the site's file has them (`kalendar`);
  while that reading is under STATE_FRESH old its list of a day is the day's (`day`), each event the site's file has
  too as the site's file has it, and a sitting the calendar lacks from the site's file; older, the site's file alone;
- the titles the broadcaster's channels show (config.CHANNELS_URL), only on a day with a committee, a hearing or a
  conference, from 7 to 22 o'clock. By default the logging's state on the branch `belezenje` (2 Dec 2026: from this
  computer www.videonet.co.rs takes no connection; GitHub's runner reads it every five minutes, tools/kanali.py), asked
  of GitHub's API every two minutes (60 an hour without a token); the broadcaster's page itself (`nsrsSvi.htm`) where
  KANALI_URL names it, once a minute. Which of the two came is told by its form (`parse`). A state whose own reading
  ("read") is older than STATE_FRESH, or a page older than three minutes, counts for nothing: the list is then as with
  no channels at all (no "uživo", the links), never stale.
- whether a channel's stream is on, asked of the stream itself (`stream_on`) at most once a minute, for each known
  channel (odbori.STREAMS) that shows a title, its redirect followed: "uživo" goes the minute the stream stops, and the
  player's chooser offers every channel that goes (`what["kanali"]`), whether or not its title names a row.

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
import urllib.error
import urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

from . import config, mreza, odbori

log = logging.getLogger("skupstina")

EVENTS_EVERY = 1800  # seconds between readings of the site's file
CHANNELS_EVERY = 60  # … and of the channels, on a day with something on
CHANNELS_FRESH = 180  # a reading of the broadcaster's page older than this says nothing
STATE_EVERY = 120  # GitHub's API, without a token: 60 an hour; once in two minutes leaves room
STATE_FRESH = 1200  # the logging's state whose own reading is older than this says nothing (it sends every ten minutes)
HOURS = (7, 22)  # the channels are read from 7 to 22 o'clock
# The broadcaster's page is asked as a browser asks it (tools/kanali.py does the same since 30 Nov 2026).
AGENT = "Mozilla/5.0 (X11; Linux x86_64; rv:128.0) Gecko/20100101 Firefox/128.0"


def channels(page: str) -> dict[str, str]:
    """`nsrsSvi.htm`: each channel's name and the title it shows ("" for none); as tools/kanali.py reads it."""
    out = {}
    for name, title in re.findall(r"<br>\s*([^<]+?)\s*<br>\s*<div[^>]*class=\"style\w+\"[^>]*>(.*?)</div>", page, re.S):
        out[" ".join(name.split())] = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", title)).split())
    return out


def feed(body: str) -> tuple[dict[str, list[dict]], float] | None:
    """The logging's state's `kalendar`: today's and tomorrow's events by day, and when the runner read the calendar;
    None where the body has none (the broadcaster's page, or a state before 2 Dec 2026)."""
    if not body.lstrip().startswith("{"):
        return None
    got = json.loads(body)
    cal = got.get("kalendar") if isinstance(got, dict) else None
    if not isinstance(cal, dict) or not isinstance(cal.get("dani"), dict):
        return None
    days = {d: [e for e in evs if isinstance(e, dict) and e.get("id")] for d, evs in cal["dani"].items()
            if isinstance(evs, list)}
    return days, datetime.fromisoformat(str(cal.get("read", ""))).timestamp()


def feed_bodies(body: str) -> dict[str, dict]:
    """The logging's state's `kalendar.tela`: the committees with an event today or tomorrow, each as the site's file
    gives one (`tela`), a chair newly elected there within ten minutes (2 Dec 2026, the calendar's worker); {} without."""
    got = json.loads(body) if body.lstrip().startswith("{") else None
    cal = got.get("kalendar") if isinstance(got, dict) else None
    tela = cal.get("tela") if isinstance(cal, dict) else None
    return {k: v for k, v in tela.items() if isinstance(v, dict)} if isinstance(tela, dict) else {}


def _with_faces(fresh: dict, site: dict | None) -> dict:
    """A committee from the logging's state, a person's portrait and list ("foto", "lista") taken from the site's entry
    by the same address where the state's has none (2 Dec 2026: a state made by code older than the two keys drew
    initials only); nothing else of the site's."""
    if not isinstance(site, dict):
        return fresh
    known = {p["adresa"]: p for p in [site.get("predsednik"), site.get("zamenik"), *(site.get("clanovi") or [])]
             if isinstance(p, dict) and p.get("adresa")}

    def add(p):
        if not isinstance(p, dict) or p.get("adresa") not in known:
            return p
        return {**{k: known[p["adresa"]][k] for k in ("foto", "lista") if known[p["adresa"]].get(k)}, **{k: v for k, v in p.items() if v or k not in ("foto", "lista")}}
    out = {k: add(v) for k, v in fresh.items() if k != "clanovi"}
    if isinstance(fresh.get("clanovi"), list):
        out["clanovi"] = [add(p) for p in fresh["clanovi"]]
    return out


def parse(body: str) -> tuple[dict[str, tuple[str, str]], float | None]:
    """Either source, told by its form: the logging's `stanje.json` ({"channels": {name: [title, the stream's answer]},
    "read": an ISO time}) gives each channel's title and answer and when the runner read them; the broadcaster's page
    gives the titles alone (answer "") and None, as it is read now."""
    if body.lstrip().startswith("{"):
        got = json.loads(body)
        chans = got.get("channels") if isinstance(got, dict) else None
        if not isinstance(chans, dict):
            raise ValueError("no channels in the state")
        out = {}
        for name, v in chans.items():
            if isinstance(v, list) and v and isinstance(v[0], str):
                out[" ".join(str(name).split())] = (" ".join(v[0].split()), str(v[1]) if len(v) > 1 else "")
        return out, datetime.fromisoformat(str(got.get("read", ""))).timestamp()
    return {k: (v, "") for k, v in channels(body).items()}, None


def _get(url: str, timeout: float = 15) -> str:
    if url.startswith("https://api.github.com/"):  # the file itself, not its description; the project by name
        head = {"User-Agent": "zailiprotiv-uzivo", "Accept": "application/vnd.github.raw"}
    else:  # the broadcaster's page is asked as a browser asks it
        head = {"User-Agent": AGENT}
    req = urllib.request.Request(url, headers=head)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read(1 << 20).decode("utf-8", "replace")


def stream_on(name: str, timeout: float = 8, opener=None) -> str:
    """The broadcaster's stream of a channel asked once, as tools/kanali.py asks it: the first answer is a redirect to
    its server whether it goes or not (measured 2 Dec 2026), so the redirect is followed and its answer said: "200"
    where the playlist came, "404" where it did not; a channel the server does not know gets its film of "404"
    (`VDO-X-404`), which is said as "404"; "" where nothing came (the last answer then stands)."""
    url = odbori.stream_url(name)
    if not url:
        return ""
    opener = opener or urllib.request.build_opener()
    try:
        with opener.open(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=timeout) as r:
            r.read(4096)
            return "404" if "VDO-X-404" in r.geturl() else str(r.status)
    except urllib.error.HTTPError as exc:
        return str(exc.code)
    except Exception:
        return ""


def has_events(evs: list[dict]) -> bool:
    return any(e.get("vrsta") in ("odbor", "slusanje", "konferencija") for e in evs)


class Today:
    def __init__(self, tz: str = config.TZ, fetch_site=None, fetch_channels=None, check_stream=None, fetch_log=None) -> None:
        self.tz = ZoneInfo(tz)
        self.days: dict[str, list[dict]] = {}
        self.tela: dict[str, dict] = {}  # the committees' chairs and members, by the body's full name (the site's file)
        self.fresh_days: dict[str, list[dict]] = {}  # today's and tomorrow's from the logging's state (`feed`)
        self.fresh_tela: dict[str, dict] = {}  # their committees from the same (`feed_bodies`)
        self.fresh_at = 0.0  # when the runner read the calendar for them
        self.titles: dict[str, str] = {}
        self.answers: dict[str, str] = {}  # each channel's stream's answer: the logging's, then our own (stream_on)
        self.read_at = 0.0  # when the channels were read well: by the runner (the state) or here (the page)
        self.fresh = CHANNELS_FRESH  # how long that reading counts: by its source
        self.asked_at = 0.0  # when the source was last asked
        self._site = fetch_site or (lambda: mreza.site(config.ASSEMBLY_URL, timeout=10, whole=20))
        self._channels = fetch_channels or (lambda: _get(config.CHANNELS_URL))
        self._stream = check_stream or stream_on
        # what was on air today, by the event's id (`what`'s "bila"): seen here, and once a day after a start from the
        # logging's lines (kanali.csv beside stanje.json), so that a restart of the page keeps it without /data
        self.seen: dict[str, set[str]] = {}
        self.seeded: tuple[str, float] = ("", 0.0)  # the day read from the lines, and when last tried
        log_url = config.CHANNELS_URL.replace("/stanje.json?", "/kanali.csv?") if "/stanje.json?" in config.CHANNELS_URL else ""
        self._log = fetch_log or ((lambda: _get(log_url)) if log_url else None)

    # -- reading -----------------------------------------------------------------------------------------------------
    def read_events(self) -> None:
        try:
            got = json.loads(self._site())
            days = got.get("dani") if isinstance(got, dict) else None
            if isinstance(days, dict):
                self.days = {d: [e for e in evs if isinstance(e, dict) and e.get("id")] for d, evs in days.items()
                             if isinstance(evs, list)}
            if isinstance(got, dict) and isinstance(got.get("tela"), dict):
                self.tela = got["tela"]
        except Exception as exc:  # the last good copy stays
            log.warning("events not fetched (%s)", exc)

    def day(self, day: str) -> list[dict]:
        """A day's events: the logging's fresh reading of the calendar where it has the day, each event the site's file
        has too as the site's file has it (with its sitting's page, recording, minutes) and with what only the logging
        has added (the archive file it found, 2 Dec 2026), and the site's sittings the
        calendar does not list after them; otherwise the site's file."""
        site = self.days.get(day, [])
        if time.time() - self.fresh_at > STATE_FRESH or day not in self.fresh_days:
            return site
        by_id = {e["id"]: e for e in site}
        # the site's row where it has the event; what only the logging has (an archive file found since) added to it
        rows = [{**e, **by_id[e["id"]]} if e["id"] in by_id else e for e in self.fresh_days[day]]
        pages = {e.get("stranica") for e in rows if e.get("stranica")}
        ids = {e["id"] for e in rows}
        return rows + [e for e in site if e["id"].startswith("odbor-") and e["id"] not in ids
                       and e.get("stranica") not in pages]

    def bodies(self) -> dict[str, dict]:
        """The committees: the site's file's, each one the logging's fresh state has taken whole from there (its entry
        is the newer, read from a fresh main and its own readings), while that state is fresh as its days are."""
        if time.time() - self.fresh_at > STATE_FRESH:
            return self.tela
        return {**self.tela, **{k: _with_faces(v, self.tela.get(k)) for k, v in self.fresh_tela.items()}}

    def all_days(self) -> dict[str, list[dict]]:
        return {**self.days, **{d: self.day(d) for d in self.fresh_days}}

    def wanted(self, now: datetime) -> bool:
        """Whether the channels are worth reading now: in the day's hours, a day with any event, or always where the
        source is the logging's state (it carries the day's events too: a conference announced in the day comes so)."""
        return HOURS[0] <= now.hour < HOURS[1] and (
            config.CHANNELS_URL.startswith("https://api.github.com/") or has_events(self.day(now.date().isoformat())))

    def read_channels(self, now: datetime | None = None) -> None:
        now = now or datetime.now(self.tz)
        if not self.wanted(now):
            return
        clock = time.time()
        every = STATE_EVERY if config.CHANNELS_URL.startswith("https://api.github.com/") else CHANNELS_EVERY
        if clock - self.asked_at >= every - 5:
            self.asked_at = clock
            try:
                body = self._channels()
                got, read = parse(body)
                try:
                    fresh = feed(body)
                except (ValueError, TypeError) as exc:
                    log.warning("the state's calendar not read (%s)", exc)
                    fresh = None
                if fresh:
                    self.fresh_days, self.fresh_at = fresh
                    try:
                        self.fresh_tela = feed_bodies(body)
                    except (ValueError, TypeError) as exc:
                        log.warning("the state's committees not read (%s)", exc)
                self.titles = {k: v[0] for k, v in got.items()}
                self.answers = {k: v[1] for k, v in got.items()}
                self.read_at, self.fresh = (read, STATE_FRESH) if read is not None else (clock, CHANNELS_FRESH)
            except Exception as exc:  # stale titles go on their own (self.fresh)
                log.warning("channels not read (%s)", exc)
        self.check_streams(now)
        self.seed(now)

    def seed(self, now: datetime) -> None:
        """What was on air earlier today, from the logging's lines (each channel's title and answer as it changed): read
        once a day after a start, again ten minutes after a failure; the events by the same rule as now (from_channels)
        at each moment a line was written."""
        day = now.date().isoformat()
        if self._log is None or self.seeded[0] == day or time.time() - self.seeded[1] < 600:
            return
        self.seeded = ("", time.time())
        try:
            rows = odbori.channel_rows(self._log())
        except Exception as exc:
            log.warning("the channels' lines not read (%s)", exc)
            return
        events = self.day(day)
        today = [r for r in rows if r[0].astimezone(self.tz).date().isoformat() == day]
        found = self.seen.setdefault(day, set())
        for at in sorted({r[0] for r in today}):
            found.update(odbori.from_channels(today, at, events))  # today's lines alone: yesterday's last title is not today's
        self.seeded = (day, time.time())

    def check_streams(self, now: datetime) -> None:
        """Each known channel's stream whose channel shows a title, asked once (stream_on); with nothing fresh, none."""
        if time.time() - self.read_at > self.fresh:
            return
        for ch in sorted(c for c, t in self.titles.items() if t and c in odbori.STREAMS):
            answer = self._stream(odbori.STREAMS[ch])
            if answer:
                self.answers[ch] = answer

    def going(self) -> list[dict]:
        """The known channels whose stream goes, from a fresh reading only, in the channels' order: {"kanal", "tok",
        "naslov"} (the title as the broadcaster writes it)."""
        if time.time() - self.read_at > self.fresh:
            return []
        out = [{"kanal": ch, "tok": odbori.STREAMS[ch], "naslov": t} for ch, t in self.titles.items()
               if t and ch in odbori.STREAMS and self.answers.get(ch) == "200"]
        return sorted(out, key=lambda k: list(odbori.STREAMS).index(k["kanal"]))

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
        if time.time() - self.read_at > self.fresh:
            return {}
        rows = [(now, ch, title, self.answers.get(ch, "")) for ch, title in self.titles.items()]
        return odbori.from_channels(rows, now, events)

    def what(self, snap: dict, video: str = "", now: float | None = None) -> dict | None:
        if not config.SHOW_ASSEMBLY or not self.days:
            return None
        at = datetime.fromtimestamp(now or time.time(), self.tz)
        day = at.date().isoformat()
        today = self.day(day)
        on_air = snap.get("stanje") not in (None, "nema_prenosa", "nepoznato")
        live = self.live(at, today)
        if any(d != day for d in self.seen):  # only today's is kept
            self.seen = {day: self.seen.get(day, set())}
        was = self.seen.setdefault(day, set())
        was.update(live)
        days = self.all_days()
        recent = odbori.recent(days, day) if not any(e.get("vrsta") in odbori.SHOWN for e in today) else []
        return {"prethodni": recent, "dan": day, "sada": at.timestamp(), "danas": today, "dalje": odbori.next_day(days, day),
                "uzivo": live, "bila": sorted(was), "video": video if on_air else "", "kanali": self.going(), "tela": self.bodies()}

    def mark(self, what: dict | None) -> str:
        """What the part depends on besides the snapshot, short: the drawn part is kept while this stays (main._part)."""
        if what is None:
            return ""
        minute = int(what["sada"] // 60)
        return hashlib.blake2s(json.dumps([minute, what.get("prethodni"), sorted(what["uzivo"].items()), what.get("bila", []), what["video"], len(what["danas"]),
                                           [k["tok"] + k["naslov"] for k in what.get("kanali") or []]],
                                          ensure_ascii=False).encode(), digest_size=6).hexdigest()

