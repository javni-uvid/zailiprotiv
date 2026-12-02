"""Logging what the broadcaster's channels show and what the Assembly's calendar announces, to learn how far either
can be trusted before anything is built on them (30 Nov 2026, the maintainer: "uradi bilo koji posao koji nam
postavlja temelj (informacije, belezenje itd) ali nista na interfejsu"). Run by the **kanali** workflow every five
minutes on weekdays; the lines until 14 Dec 2026 (STOP below) unless renewed; it writes on the branch `belezenje` only.

    uv run python tools/kanali.py beleži <folder>     # one reading: lines appended only where something changed
    uv run python tools/kanali.py petlja <folder>     # readings every five minutes, sent to the branch (the workflow)
    uv run python tools/kanali.py sažetak <folder>    # what a week of lines says
    uv run python tools/kanali.py dovod <folder>      # one reading of the calendar's feed alone, to look at

The same run is the live page's feed (2 Dec 2026, the maintainer: "moramo praviti redovna citanja da bi uhvatili
konferencije"): the calendar for today and the next 14 days is read every ten minutes (one answer), and `stanje.json`
carries today's and tomorrow's events as the site's `mikrofon-skupstina.json` gives them (`kalendar`: {"read", "dani"}),
read by the live service every two minutes (live/uzivo/skupstina.py); on a change in the calendar the **kalendar**
workflow is started, which writes main and builds the site. The feed has no stop day; the lines (`kanali.csv`,
`kalendar.csv`) stop after STOP as they always did.

The folder holds `kanali.csv` (time in UTC, channel, title the channel shows, the stream's answer: 200, 404 or empty
when no title) and `kalendar.csv` (time, day, hour as written, kind, title, "added" or "removed"), and `stanje.json`,
the last state. A channel's line is written when its title or its stream's answer changes; the calendar (today and
the next 14 days, one answer) is read once a day, and a line written for each event added or gone since the last
reading. The broadcaster is asked as a browser asks; the Assembly with the project's User-Agent."""

from __future__ import annotations

import csv
import datetime as dt
import html
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

STOP = "2026-12-14"  # the last day the lines are written, unless renewed; the state (the live page's feed) goes on
# One run of the workflow reads every STEP seconds while the window is open on a weekday (1 Dec 2026: GitHub started the
# ten-minute schedule once in a day, and that one ten hours late; its hourly ones ran two or three times a day). A run
# lasts at most LONGEST (a job ends at six hours) and then starts the next one itself, overnight too, so one start keeps
# it going (no stop day since 2 Dec 2026: it is the live page's feed). The branch gets the state at least every SEND_EVERY seconds, so that a quiet day is seen read.
WINDOW = (dt.time(6, 0), dt.time(19, 50))  # UTC: 07:00–20:50 in Belgrade (winter)
CAL_EVERY = 600  # the calendar read every ten minutes (2 Dec 2026; until then once a day)
TZ = "Europe/Belgrade"
STEP = 300
# Every minute while something is on today's calendar or a channel's stream goes (2 Dec 2026: the finance committee
# ended at 14.12.30 and the feed had the next title at 14.18; the maintainer: "mozemo sa svim tim promenama"); a
# channel's stream asked at most every STREAM_EVERY, and at once when its title changes.
BUSY_STEP = 60
STREAM_EVERY = 300
LONGEST = 5 * 3600 + 30 * 60
SEND_EVERY = 600  # the live page counts a state older than 20 minutes for nothing (live/uzivo/skupstina.py)
SVI = "https://www.videonet.co.rs/nsrsSvi.htm"
STREAM = "https://rrr.sz.xlcdn.com/?account=frametv&file={}&type=live&service=wowza&protocol=https&output=playlist.m3u8"
AGENT = "Mozilla/5.0 (X11; Linux x86_64; rv:128.0) Gecko/20100101 Firefox/128.0"
# The channels' streams where their name is known (the broadcaster's pages for them); the others get no stream check.
STREAMS = {**{f"Odbori {i}": f"nsOdbor{i}" for i in range(1, 13)}, "Konferencije1": "nsKonf", "Zasedanja": "nsZasedanje1"}


def channels(page: str) -> dict[str, str]:
    """`nsrsSvi.htm`: each channel's name and the title it shows ("" for none)."""
    out = {}
    for name, title in re.findall(r"<br>\s*([^<]+?)\s*<br>\s*<div[^>]*class=\"style\w+\"[^>]*>(.*?)</div>", page, re.S):
        out[" ".join(name.split())] = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", title)).split())
    return out


def _get(url: str, agent: str = AGENT, timeout: float = 20) -> tuple[int, bytes]:
    req = urllib.request.Request(url, headers={"User-Agent": agent})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, b""


def _rows(path: Path) -> list[list[str]]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.reader(f))[1:]


def _append(path: Path, head: list[str], rows: list[list[str]]) -> None:
    if not rows:
        return
    new = not path.exists()
    with path.open("a", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        if new:
            w.writerow(head)
        w.writerows(rows)


def log(folder: Path, now: dt.datetime | None = None, get=_get, calendar=None, feed=None, changed=None,
        archive=None, start_odbori=None, fresh=None, tela=None) -> int:
    """One reading. Returns the number of lines written, and one more where the live page's feed changed. `fresh`:
    main's data brought into the checkout before the feed is made (`_fresh`, in the workflow); `tela`: the committees'
    members for the feed (`bodies`, in the workflow)."""
    import time
    now = now or dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
    lines_too = now.date().isoformat() <= STOP
    folder.mkdir(parents=True, exist_ok=True)
    state_path = folder / "stanje.json"
    state = json.loads(state_path.read_text(encoding="utf-8")) if state_path.exists() else {}
    t = now.isoformat()
    status, body = get(SVI)
    seen = channels(body.decode("utf-8", "replace")) if status == 200 else {}
    old = state.get("channels", {})
    lines = []
    asked = state.get("streams_read", "")
    streams_due = not asked or (now - dt.datetime.fromisoformat(asked)).total_seconds() >= STREAM_EVERY - 5
    if streams_due:
        state["streams_read"] = t
    for name, title in sorted(seen.items()):
        answer = ""
        if title and name in STREAMS and (streams_due or (old.get(name) or [""])[0] != title):
            time.sleep(1)
            answer = str(get(STREAM.format(STREAMS[name]))[0])
        elif title and name in STREAMS:
            answer = (old.get(name) or ["", ""])[1]
        if old.get(name) != [title, answer]:
            lines.append([t, name, title, answer])
        old[name] = [title, answer]
    if lines_too:
        _append(folder / "kanali.csv", ["vreme", "kanal", "naslov", "prenos"], lines)
    state["channels"] = old
    state["read"] = t  # the last reading, changed or not
    written = len(lines) if lines_too else 0
    today = now.date().isoformat()
    last = state.get("calendar_read", "")
    if not last or (now - dt.datetime.fromisoformat(last)).total_seconds() >= CAL_EVERY - 5:
        try:
            events = (calendar or _calendar)(now.date())
        except Exception as e:  # the feed ages and the live page goes back to the site's file (live/uzivo/skupstina.py)
            print(f"::warning::kanali: the calendar not read ({e})", flush=True)
            events = None
        if events is not None:
            keys = {f"{e['day']}|{e['when']}|{e['kind']}|{e['title']}" for e in events}
            before = {k for k in state.get("events", []) if k.split("|", 1)[0] >= today}
            keys_ahead = {k for k in keys if k.split("|", 1)[0] >= today}
            rows = [[t, *k.split("|", 3), "added"] for k in sorted(keys_ahead - before)]
            rows += [[t, *k.split("|", 3), "removed"] for k in sorted(before - keys_ahead)]
            if lines_too:
                _append(folder / "kalendar.csv", ["vreme", "dan", "sat", "vrsta", "naslov", "promena"], rows)
                written += len(rows)
            if rows and "events" in state:  # not on the very first reading: main is written and the site built anew
                (changed or _start_kalendar)()
            state["events"], state["calendar_day"], state["calendar_read"] = sorted(keys), today, t
            if fresh:
                try:
                    fresh()
                except Exception as e:  # the checkout's data stays as it was
                    print(f"::warning::kanali: main's data not brought ({e})", flush=True)
            try:
                days = (feed or _feed)(events, now)
            except Exception as e:  # the feed's old reading stays and ages
                print(f"::warning::kanali: the feed not made ({e})", flush=True)
                days = None
            if days is not None:
                _recordings(state, days, seen, now, get, archive, start_odbori)
                kept = state.get("kalendar") or {}
                new = {"read": t, "dani": days}
                if tela:
                    try:
                        new["tela"] = tela(state, days, now)
                    except Exception as e:  # the members stay as the site gives them
                        print(f"::warning::kanali: the committees' members not made ({e})", flush=True)
                if days != kept.get("dani") or new.get("tela") != kept.get("tela"):
                    written += 1
                state["kalendar"] = new
    state_path.write_text(json.dumps(state, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(f"kanali: {written} lines")
    return written


def opens(now: dt.datetime) -> dt.datetime | None:
    """When the window is next open from `now` (`now` itself while it is open). No stop day: the run is the live page's
    feed too (2 Dec 2026); `gh workflow disable kanali` stops it."""
    day = now.date()
    for _ in range(8):
        start = dt.datetime.combine(day, WINDOW[0], dt.timezone.utc)
        end = dt.datetime.combine(day, WINDOW[1], dt.timezone.utc)
        if day.weekday() < 5 and now < end:
            return max(now, start)
        day += dt.timedelta(days=1)
    return None


def busy(folder: Path, now: dt.datetime) -> bool:
    """Whether today's calendar (the feed's) has an event, or a channel's stream answered: then a reading every BUSY_STEP."""
    from zoneinfo import ZoneInfo
    try:
        state = json.loads((folder / "stanje.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    today = now.astimezone(ZoneInfo(TZ)).date().isoformat()
    return bool(((state.get("kalendar") or {}).get("dani") or {}).get(today)) or any(
        (v or ["", ""])[1] == "200" for v in (state.get("channels") or {}).values())


def loop(folder: Path, send, clock=None, sleep=None, read=None, pace=None) -> bool:
    """One run: wait for the window, read every STEP seconds while it is open (`pace`: the seconds to the next reading,
    BUSY_STEP on a busy day in the workflow), send what changed (and the state at least every SEND_EVERY), for at most
    LONGEST. Returns whether a next run is needed (always, as the feed has no stop day)."""
    import time
    clock = clock or (lambda: dt.datetime.now(dt.timezone.utc).replace(microsecond=0))
    sleep = sleep or time.sleep
    read = read or (lambda now: log(folder, now))
    began = clock()
    sent = began
    while True:
        now = clock()
        at = opens(now)
        if at is None:
            return False
        left = LONGEST - (now - began).total_seconds()
        if at > now:  # closed: wait for it within this run's share, else hand over to the next run
            if (at - now).total_seconds() >= left:
                sleep(max(0, left))
                return True
            sleep((at - now).total_seconds())
            continue
        if left <= 0:
            return True
        if read(now) or (now - sent).total_seconds() >= SEND_EVERY:
            send(f"What the channels showed and the calendar announced, {now.strftime('%Y-%m-%dT%H:%M')}")
            sent = now
        sleep(pace(now) if pace else STEP)


def _send(folder: Path):
    """Commit what the reading changed and send it to the branch (tools/predaj.sh); a failed send is tried again
    with the next one, as the commit stays."""
    import subprocess
    predaj = Path(__file__).resolve().parent / "predaj.sh"

    def send(message: str) -> None:
        subprocess.run(["git", "add", "-A"], cwd=folder, check=False)
        staged = subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=folder).returncode != 0
        r = subprocess.run(["sh", str(predaj)] + ([message] if staged else []), cwd=folder)
        if r.returncode:
            print("::warning::kanali: not sent this time; the next send tries again", flush=True)
    return send


ODBORI_EVERY = 1200  # the **odbori** workflow started at most every 20 minutes (2 Dec 2026; it was an hour)
ARCHIVE_FROM, ARCHIVE_UNTIL = dt.timedelta(minutes=20), dt.timedelta(hours=8)  # after an event's hour, asked for its file


def _core(e: dict) -> str:
    """What a channel's title holds while the event is on air: a committee's name after "za", a conference's after
    "novinare" (as live/uzivo/odbori.py joins them)."""
    from zailiprotiv.translit import latin
    if e.get("telo"):
        name = " ".join(latin(e["telo"]).lower().split())
        return name.split(" za ", 1)[1] if " za " in name else name
    t = " ".join(latin(e.get("naslov", "")).lower().split())
    return t.split(" novinare ", 1)[1] if " novinare " in t else ""


def archive(rows: list[dict], titles: dict[str, str], now: dt.datetime, found: dict[str, str], get=_get,
            conv: str | None = None) -> dict[str, str]:
    """The broadcaster's archive files of today's committee sittings and press conferences that are over (2 Dec 2026,
    the maintainer: "da li je izasao snimak za zastitnu zivotne sredine?", of a recording out in the archive hours before
    the Assembly's page had it): {event id: MP4 address}. An event is asked for from 20 minutes after its hour, while no
    channel shows its name, for eight hours, until found: a committee's by its page in the archive, found by its full
    name word for word, the day's one file, or with more sittings of it that day the one file with the hour in its name
    (`kalendar.committee_file`); a conference's by its title and day (`kalendar.tie`). Where it is not sure, nothing."""
    import time
    from zoneinfo import ZoneInfo

    from zailiprotiv import kalendar
    from zailiprotiv.config import NEWEST
    from zailiprotiv.translit import latin
    conv = conv or str(NEWEST)
    local = now.astimezone(ZoneInfo(TZ))
    day = local.date().isoformat()
    shown = [" ".join(latin(x).lower().split()) for x in titles.values() if x]

    def due(e: dict) -> bool:
        if e.get("snimak") or e["id"] in found or e.get("vrsta") not in ("odbor", "slusanje", "konferencija"):
            return False
        if not re.fullmatch(r"\d{2}:\d{2}", e.get("sat", "")):
            return False
        if not (e.get("telo") or e.get("vrsta") == "konferencija"):
            return False
        at = dt.datetime.combine(local.date(), dt.time.fromisoformat(e["sat"]), local.tzinfo)
        if not ARCHIVE_FROM <= local - at <= ARCHIVE_UNTIL:
            return False
        core = _core(e)
        return not (core and any(core in s for s in shown))  # still on a channel: not over

    todo = [e for e in rows if due(e)]
    if not todo:
        return {}

    def fetch(url: str) -> str:
        time.sleep(1)
        status, body = get(url)
        return body.decode("utf-8", "replace") if status == 200 else ""

    out: dict[str, str] = {}
    sittings = [e for e in todo if e.get("telo")]
    if sittings:
        pages = kalendar.committee_pages(fetch(f"{kalendar.VIDEONET}nsrsArhiva{conv}O.htm"))
        for body in sorted({e["telo"] for e in sittings}):
            files = kalendar.committee_recording(pages, body, fetch)
            hours = [r.get("sat", "") for r in rows if r.get("telo") and kalendar._same_body(r["telo"], body)]
            for e in sittings:
                if e["telo"] == body and (f := kalendar.committee_file(files, day, e["sat"], hours)):
                    out[e["id"]] = f
    conferences = [e for e in todo if e.get("vrsta") == "konferencija"]
    if conferences:
        files = kalendar.archive_files(fetch(f"{kalendar.VIDEONET}nsrsArhiva{conv}K.htm"))
        for e in conferences:
            tied = kalendar.tie({"day": day, "title": e.get("naslov", "")}, files, [])
            if tied.get("recording"):
                out[e["id"]] = tied["recording"]
    return out


def _recordings(state: dict, days: dict[str, list[dict]], titles: dict[str, str], now: dt.datetime, get,
                archive_=None, start_odbori=None) -> None:
    """Today's finished events' archive files into the feed's rows (`snimak`), kept in the state (`snimci`) for the days
    of the feed; a committee's new file starts **odbori** (its page at the Assembly: the notice, the minutes; who sits
    on each committee; the notices' agendas), at most once an hour, later where an hour has not passed; and the first
    reading of a day starts it too."""
    found = {k: v for k, v in (state.get("snimci") or {}).items() if k[:10] in days}
    today = min(days) if days else ""
    try:
        new = (archive_ or archive)(days.get(today, []), titles, now, found, get)
    except Exception as e:  # asked again at the next reading
        print(f"::warning::kanali: the archive not read ({e})", flush=True)
        new = {}
    if any(e["id"] in new and e.get("telo") for e in days.get(today, [])):
        state["odbori_pending"] = True
    # a sitting of today begun 20 minutes ago or more whose page (the notice: who was elected, the recording) the
    # Assembly's listing has not given yet (2 Dec 2026, the maintainer: "Proveravaj automatski cesto za odbore kad je
    # dan zakazanih odbora")
    if any(e.get("telo") and not e.get("stranica") and _begun(e, now) for e in days.get(today, [])):
        state["odbori_pending"] = True
    if state.get("odbori_dan") != today:  # once a day too: the committees' members and the notices (2 Dec 2026)
        state["odbori_pending"], state["odbori_dan"] = True, today
    found.update(new)
    state["snimci"] = found
    for evs in days.values():
        for e in evs:
            if e["id"] in found and not e.get("snimak"):
                e["snimak"] = found[e["id"]]
    last = state.get("odbori_started", "")
    if state.get("odbori_pending") and (not last or (now - dt.datetime.fromisoformat(last)).total_seconds() >= ODBORI_EVERY):
        (start_odbori or _start_odbori)()
        state["odbori_pending"], state["odbori_started"] = False, now.isoformat()


def _begun(e: dict, now: dt.datetime, after: dt.timedelta = ARCHIVE_FROM) -> bool:
    """An event of today whose hour was `after` ago or more (Belgrade's time), or with its recording already."""
    from zoneinfo import ZoneInfo
    if e.get("snimak"):
        return True
    if not re.fullmatch(r"\d{2}:\d{2}", e.get("sat", "")):
        return False
    local = now.astimezone(ZoneInfo(TZ))
    return local - dt.datetime.combine(local.date(), dt.time.fromisoformat(e["sat"]), local.tzinfo) >= after


BODY_EVERY = 900  # a committee's page of its composition and its sitting's page, asked again this often on its day
SITE_FILE = "https://zailiprotiv.rs/mikrofon-skupstina.json"  # the site's own: names and pages as it writes them
_people_cache: dict = {}


def _assembly(url: str) -> str:
    from zailiprotiv import pozivi, skupstina
    return skupstina.fetch(pozivi.address(url)).decode("utf-8", "replace")  # the project named, a second apart


def _site_people(get=_get, now: dt.datetime | None = None) -> dict[str, dict]:
    """offices.mp_key of a name → {"ime", "adresa", "foto", "lista"} as the site's last mikrofon-skupstina.json writes
    them; once an hour."""
    from zailiprotiv import offices
    now = now or dt.datetime.now(dt.timezone.utc)
    if _people_cache.get("at") and (now - _people_cache["at"]).total_seconds() < 3600:
        return _people_cache["people"]
    status, body = get(SITE_FILE)
    people = dict(_people_cache.get("people") or {})
    if status == 200:
        try:
            tela = json.loads(body.decode("utf-8")).get("tela") or {}
        except ValueError:
            tela = {}
        for b in tela.values():
            for p in [b.get("predsednik"), b.get("zamenik"), *(b.get("clanovi") or [])]:
                if p and p.get("adresa") and p.get("ime"):
                    people[offices.mp_key(p["ime"])] = {k: p[k] for k in ("ime", "adresa", "foto", "lista") if p.get(k)}
    _people_cache.update(at=now, people=people)
    return people


def bodies(state: dict, days: dict[str, list[dict]], now: dt.datetime, data: Path | None = None, ask=None,
           people=None) -> dict[str, dict]:
    """The committees' members for the feed (`kalendar.tela`), in the shape of the site's `tela` (dan_skupstine.bodies),
    for the committees of the feed's days and those read here: from main's offices.json and odbori.json, and from what
    this logging read itself (2 Dec 2026, the maintainer: "Proveravaj automatski cesto za odbore kad je dan zakazanih
    odbora"). On a committee's day, once its sitting has begun 20 minutes ago, while the page of its composition names
    no chair or no deputy chair: that page, and the sitting's page (the Assembly's notice: who was elected, offices.elected), every
    BODY_EVERY, until the day ends. What was read is kept in the state ("sastav", "izbor") until main has caught up."""
    from zoneinfo import ZoneInfo

    from zailiprotiv import dan_skupstine, offices, site
    from zailiprotiv.config import NEWEST
    data = data or Path(__file__).resolve().parents[1] / "data"
    ask = ask or _assembly
    kept = dan_skupstine._read(data / str(NEWEST) / "offices.json")
    rows_main = [o for o in kept.get("offices") or [] if o.get("kind") == "committee"]
    sittings = dan_skupstine._read(data / str(NEWEST) / "odbori.json").get("sittings") or {}
    read_main = kept.get("parts_read", "")
    today = now.astimezone(ZoneInfo(TZ)).date().isoformat()
    t = now.isoformat()
    sastav = {b: v for b, v in (state.get("sastav") or {}).items() if v.get("read", "") > read_main}
    izbor = dict(state.get("izbor") or {})
    asked = {b: v for b, v in (state.get("tela_citano") or {}).items() if v[:10] == t[:10]}
    by_body: dict[str, list[dict]] = {}
    for o in rows_main:
        by_body.setdefault(o["body"], []).append(o)

    def rows_of(b: str) -> list[dict]:
        return sastav[b]["rows"] if b in sastav else by_body.get(b, [])

    def has(b: str, role: str) -> bool:
        return any(o.get("role") == role for o in rows_of(b))

    def whole(b: str) -> bool:  # the chair and the deputy chair (2 Dec 2026, the maintainer: "ne samo predsednika,
        return has(b, "председник") and has(b, "заменик председника")  # nego i potpredsednika treba zabeleziti")
    for e in days.get(today, []):
        b = e.get("telo", "")
        if not b or not _begun(e, now) or whole(b):
            continue
        if b in asked and (now - dt.datetime.fromisoformat(asked[b])).total_seconds() < BODY_EVERY - 5:
            continue
        asked[b] = t
        page = next((o.get("source") for o in by_body.get(b, []) if o.get("source")), "")
        if page:
            try:
                got = offices.members(ask(page))
            except Exception as ex:
                print(f"::warning::kanali: {b}'s page not read ({ex})", flush=True)
                got = []
            if got:
                since = {(o["name"], o["role"]): o.get("since", "") for o in by_body.get(b, [])}
                sastav[b] = {"read": t, "rows": [
                    {"kind": "committee", "body": b, "name": m["name"], "role": m["role"], "source": page,
                     **({"group": m["group"]} if m.get("group") else {}),
                     "since": since.get((m["name"], m["role"])) or today} for m in got]}
        if e.get("stranica") and not whole(b) and not all(r in izbor.get(b, {}) or has(b, r)
                                                          for r in ("председник", "заменик председника")):
            try:
                got = offices.elected(ask(e["stranica"]), rows_of(b))
            except Exception as ex:
                print(f"::warning::kanali: {b}'s sitting's page not read ({ex})", flush=True)
                got = {}
            if got:
                izbor[b] = {"dan": today, **{r: {k: o[k] for k in ("name", "group") if k in o} for r, o in got.items()}}
    izbor = {b: v for b, v in izbor.items() if not whole(b)}
    state["sastav"], state["izbor"], state["tela_citano"] = sastav, izbor, asked
    chosen = dan_skupstine.chosen(sittings, rows_main)
    for b, v in izbor.items():
        chosen[b] = {**chosen.get(b, {}), **v}
    want = {e["telo"] for evs in days.values() for e in evs if e.get("telo")} | set(sastav) | set(izbor)
    rows = [o for b in sorted(want) for o in rows_of(b)]
    got = dan_skupstine.bodies(rows, _site_people() if people is None else people, site.collate, chosen)
    return {b: got[b] for b in sorted(want) if b in got}


def _fresh(root: Path | None = None) -> None:
    """main's data of the newest convocation, as it is now, into this checkout (a run lasts five hours; the **kalendar**
    and **odbori** runs write main meanwhile: the notices' agendas, the sittings' pages, the members)."""
    import subprocess

    from zailiprotiv.config import NEWEST
    root = root or Path(__file__).resolve().parents[1]
    subprocess.run(["git", "-C", str(root), "fetch", "-q", "--depth=1", "origin", "main"], check=True, timeout=120)
    subprocess.run(["git", "-C", str(root), "checkout", "FETCH_HEAD", "--", f"data/{NEWEST}", "data/odbori-kratko.json"],
                   check=True, timeout=120)

def _start_odbori() -> None:
    """The **odbori** workflow started: the sittings' pages at the Assembly read, main written, the site built."""
    import subprocess
    if not os.environ.get("GH_TOKEN"):
        print("kanali: a sitting's file came (no token here: odbori not started)", flush=True)
        return
    r = subprocess.run(["gh", "workflow", "run", "odbori.yml", "--ref", "main"], check=False)
    print(f"kanali: a sitting's file came, odbori {'started' if r.returncode == 0 else 'NOT started'}", flush=True)


def _start_kalendar() -> None:
    """The **kalendar** workflow started, which writes main and builds the site (where a token is given: the workflow)."""
    import subprocess
    if not os.environ.get("GH_TOKEN"):
        print("kanali: the calendar changed (no token here: kalendar not started)", flush=True)
        return
    r = subprocess.run(["gh", "workflow", "run", "kalendar.yml", "--ref", "main"], check=False)
    print(f"kanali: the calendar changed, kalendar {'started' if r.returncode == 0 else 'NOT started'}", flush=True)


def feed(events: list[dict], now: dt.datetime, data: Path | None = None) -> dict[str, list[dict]]:
    """Today's and tomorrow's events (Belgrade's days) as the site's `mikrofon-skupstina.json` gives them
    (dan_skupstine.load), from this reading of the calendar over the newest convocation's files of main: an event keeps
    the archive file and video the kept one of the same key has, a conference its groups named word for word. A day with
    nothing is there too, empty: for the live page this word is the newer one."""
    from zoneinfo import ZoneInfo

    from zailiprotiv import dan_skupstine, kalendar
    from zailiprotiv.config import NEWEST
    data = data or Path(__file__).resolve().parents[1] / "data"
    conv = str(NEWEST)
    local = now.astimezone(ZoneInfo(TZ)).date()
    want = [local.isoformat(), (local + dt.timedelta(days=1)).isoformat()]
    try:
        kept = json.loads((data / conv / "kalendar.json").read_text(encoding="utf-8")).get("events") or {}
    except (OSError, ValueError):
        kept = {}
    try:
        members = json.loads((data / conv / "members.json").read_text(encoding="utf-8")).get("members") or []
    except (OSError, ValueError):
        members = []
    groups = sorted({m.get("group", "") for m in members if m.get("group")})
    cal = {k: v for k, v in kept.items() if v.get("day") not in want}
    for e in events:
        if e.get("day") not in want:
            continue
        k = kalendar.key(e)
        row = {**{f: kept[k][f] for f in ("recording", "youtube") if kept.get(k, {}).get(f)}, **e}
        if e["kind"] == "konferencija":
            row["groups"] = kalendar.groups_named(e["title"], groups)
        cal[k] = row
    days = dan_skupstine.load(data, conv, calendar=cal)
    return {d: days.get(d, []) for d in want}


def _feed(events: list[dict], now: dt.datetime) -> dict[str, list[dict]]:
    return feed(events, now)


def _calendar(day: dt.date) -> list[dict]:
    from zailiprotiv import kalendar, skupstina
    end = day + dt.timedelta(days=14)
    page = skupstina.fetch(kalendar.url(day.isoformat(), end.isoformat())).decode("utf-8", "replace")
    return kalendar.parse(page, day.isoformat())


def _norm(title: str) -> str:
    """For comparing a channel's title with the calendar's: Latin, lower case, the sitting's ordinal and the date and
    hour the channel adds taken off."""
    from zailiprotiv.translit import latin
    t = latin(title).lower().replace("sednicа", "sednica")
    t = re.sub(r"\d{1,2}\.\s*\d{1,2}\.\s*\d{4}\.?.*$", "", t)
    t = re.sub(r"^.*?\b(sednic\w*)", r"\1", t) if "sednic" in t else t
    return " ".join(re.sub(r"[^\w]+", " ", t).split())


def summary(folder: Path) -> list[str]:
    """What the lines say, by one rule for every event: for each committee sitting and press conference the calendar
    announced, how long before its day it was first listed, when a channel first showed it (and how long after its hour),
    and whether its stream answered 404 while its title was up; then the conferences a channel showed that the calendar
    never listed, and the events gone from the calendar."""
    cal = _rows(folder / "kalendar.csv")
    ch = _rows(folder / "kanali.csv")
    out = []
    first_listed: dict[tuple, str] = {}
    gone = []
    for t, day, when, kind, title, change in cal:
        if change == "added":
            first_listed.setdefault((day, when, kind, title), t)
        else:
            gone.append((t, day, when, title))
    shown: dict[str, list] = {}  # normalized title → [(time, channel, answer)]
    for t, name, title, answer in ch:
        if title:
            shown.setdefault(_norm(title), []).append((t, name, answer))
    out.append("dan | sat | vrsta | naslov | najavljen pre (dana) | kanal prvi put | posle sata (min) | 404 dok traje")
    matched = set()
    for (day, when, kind, title), t in sorted(first_listed.items()):
        if kind not in ("odbor", "konferencija"):
            continue
        lead = (dt.date.fromisoformat(day) - dt.date.fromisoformat(t[:10])).days
        n = _norm(title)
        hits = [(tt, name, a) for key, v in shown.items() if n and n in key for tt, name, a in v if tt[:10] == day]
        matched |= {key for key, v in shown.items() if n and n in key}
        first = min(hits)[0] if hits else ""
        after = ""
        m = re.match(r"(\d{1,2})[.:](\d{2})", when)
        if first and m:
            at = dt.datetime.fromisoformat(f"{day}T{int(m.group(1)):02d}:{m.group(2)}:00+01:00")
            after = str(round((dt.datetime.fromisoformat(first) - at).total_seconds() / 60))
        f404 = "da" if any(a == "404" for _, _, a in hits) else ""
        out.append(f"{day} | {when} | {kind} | {title} | {lead} | {first[11:16] if first else '-'} | {after} | {f404}")
    unlisted = sorted({k for k in shown if "konferencij" in k and k not in matched})
    out.append(f"konferencije na kanalu bez najave u kalendaru: {len(unlisted)}")
    out += [f"  {k}" for k in unlisted]
    out.append(f"nestalo iz kalendara: {len(gone)}")
    out += [f"  {t[:16]} {day} {when} {title}" for t, day, when, title in gone]
    return out


if __name__ == "__main__":
    what, where = sys.argv[1], Path(sys.argv[2])
    if what == "beleži":
        log(where)
    elif what == "petlja":
        again = loop(where, _send(where), read=lambda now: log(where, now, fresh=_fresh, tela=bodies),
                     pace=lambda now: BUSY_STEP if busy(where, now) else STEP)
        print(f"kanali: {'the next run is needed' if again else 'nothing more to log'}", flush=True)
        if os.environ.get("GITHUB_OUTPUT"):
            with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
                f.write(f"dalje={'da' if again else 'ne'}" + chr(10))
    elif what == "sažetak":
        print("\n".join(summary(where)))
    elif what == "dovod":
        at = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
        print(json.dumps(feed(_calendar(at.date()), at), ensure_ascii=False, indent=1))
    else:
        sys.exit(f"kanali: unknown command {what}")
