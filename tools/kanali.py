"""Logging what the broadcaster's channels show and what the Assembly's calendar announces, to learn how far either
can be trusted before anything is built on them (30 Nov 2026, the maintainer: "uradi bilo koji posao koji nam
postavlja temelj (informacije, belezenje itd) ali nista na interfejsu"). Run by the **kanali** workflow every ten
minutes on weekdays, until 14 Dec 2026 (STOP below) unless renewed; it writes on the branch `belezenje` only.

    uv run python tools/kanali.py beleži <folder>     # one reading: lines appended only where something changed
    uv run python tools/kanali.py sažetak <folder>    # what a week of lines says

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
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

STOP = "2026-12-14"  # the last day it logs, unless renewed (here and in the workflow)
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


def log(folder: Path, now: dt.datetime | None = None, get=_get, calendar=None) -> int:
    """One reading. Returns the number of lines written."""
    import time
    now = now or dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
    if now.date().isoformat() > STOP:
        print(f"kanali: past {STOP}, nothing logged (renew STOP here and in the workflow)")
        return 0
    folder.mkdir(parents=True, exist_ok=True)
    state_path = folder / "stanje.json"
    state = json.loads(state_path.read_text(encoding="utf-8")) if state_path.exists() else {}
    t = now.isoformat()
    status, body = get(SVI)
    seen = channels(body.decode("utf-8", "replace")) if status == 200 else {}
    old = state.get("channels", {})
    lines = []
    for name, title in sorted(seen.items()):
        answer = ""
        if title and name in STREAMS:
            time.sleep(1)
            answer = str(get(STREAM.format(STREAMS[name]))[0])
        if old.get(name) != [title, answer]:
            lines.append([t, name, title, answer])
        old[name] = [title, answer]
    _append(folder / "kanali.csv", ["vreme", "kanal", "naslov", "prenos"], lines)
    state["channels"] = old
    written = len(lines)
    today = now.date().isoformat()
    if state.get("calendar_day") != today:  # once a day
        events = (calendar or _calendar)(now.date())
        keys = {f"{e['day']}|{e['when']}|{e['kind']}|{e['title']}" for e in events}
        before = set(state.get("events", []))
        rows = [[t, *k.split("|", 3), "added"] for k in sorted(keys - before)]
        rows += [[t, *k.split("|", 3), "removed"] for k in sorted(before - keys) if k.split("|", 1)[0] >= today]
        _append(folder / "kalendar.csv", ["vreme", "dan", "sat", "vrsta", "naslov", "promena"], rows)
        state["events"], state["calendar_day"] = sorted(keys), today
        written += len(rows)
    state_path.write_text(json.dumps(state, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(f"kanali: {written} lines")
    return written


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
    elif what == "sažetak":
        print("\n".join(summary(where)))
    else:
        sys.exit(f"kanali: unknown command {what}")
