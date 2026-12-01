"""Today in the Assembly beside the hall: the committees' sittings, the public hearings and the press conferences, on the
live page (1 Dec 2026, the maintainer: "da li mozemo krenuti da pravimo lokalnu test verziju?"; a local test, run by
tools/mikrofon_lokalno.py, nothing of it on the live service until he chooses among the sketches of 30 Nov).

Direction A of the sketches, by their recommendation: on a day the hall sits, its first screen as it is, one line under
the player ("Još danas: …  ↓", in the page from its first load, of a fixed height) and the day's list below the agenda;
on a day it does not, what is live now on top (one, or "N odbora uživo" with their rows), else what comes next, and the
hall's last day below. One row's shape for every event, by the hour, opened on a tap (<details>, without the script):
the full name, which sitting, the room, and the links the Assembly gives. No player for a committee, no "who speaks",
no transcript, no summary, nobody's attendance: what the page says about it stands once, under the list.

An event's state, one rule for all: "završena" once the Assembly gives its recording (a sitting's page, the
calendar's archive file of a conference); "uživo" only where the caller says so (the broadcaster's channels' titles,
`from_channels`, behind a switch until their log is read); otherwise "zakazana", with its hour. The hall's row takes
the page's own state. The events are shaped by the site (zailiprotiv.dan_skupstine.day_events), in the Assembly's
Cyrillic; only the standard library here, as page.py."""

from __future__ import annotations

import csv
import io
from datetime import datetime
from html import escape
from zoneinfo import ZoneInfo

from .names import cyrillic, latin, normalize
from .texts import MONTHS, WEEKDAYS

# The broadcaster's page of all the Assembly's channels (tools/kanali.py reads it): which channel carries which
# committee is not said there before it begins, so every row leads to it.
BROADCASTS = "https://www.videonet.co.rs/nsrsSvi.htm"
SHOWN = ("sala", "odbor", "slusanje", "konferencija")  # each a row of its own; "ostalo" is one grey row
# How long an event is taken as on air in the made-up sample of the local test (`sample_live`), in minutes.
SAMPLE_SPAN = {"odbor": 50, "slusanje": 120, "konferencija": 25}

WORDS = {
    "head": "Danas u Skupštini",
    "jump": "Još danas",
    "kind_sala": "Sala", "kind_odbor": "Odbor", "kind_slusanje": "Javno slušanje", "kind_konferencija": "Konferencija",
    "st_uzivo": "uživo", "st_zavrsena": "završena", "st_zakazana": "zakazana",
    "at": "zakazana za {}",
    "sitting": "sednica",
    "hall_here": "↑ Ko govori i dnevni red su gore na ovoj strani",
    "broadcasts": "Prenosi uživo (Videonet) ↗",
    "notice": "poziv ↗", "announce": "najava ↗", "recording": "snimak ↗", "page": "obaveštenje Skupštine ↗",
    "minutes": "zapisnik ↗", "report": "izveštaj ↗", "youtube": "YouTube ↗", "document": "dokument ↗",
    "bills": "Na dnevnom redu:",
    "other": "Ostalo u kalendaru",
    "note": "Za odbore, javna slušanja i konferencije ne pratimo ko govori: nema prepisa ni sažetka, samo ono što "
            "Skupština objavi (raspored, poziv, snimak, obaveštenje, zapisnik).",
    "source": "Iz kalendara Skupštine i stranica sednica odbora. „Završena“ kad Skupština objavi snimak.",
    "live_now": "Uživo sada",
    "n_live": "{} uživo",
    "next_today": "Danas sledeće",
    "next_none_left": "Danas više nema sednice ni konferencije · sledeće",
    "next_none": "Danas nema sednice ni konferencije · sledeće",
    "next_from": "od {}",
    "nothing": "U kalendaru Skupštine za sledeće dve nedelje nema sednice ni konferencije.",
    "more_rows": "još {}",
    "hall_last": "Sala: poslednji dan sednice, {} ↓",
}
_FORMS = {  # one, two to four, five and more
    "odbor": ("sednica odbora", "sednice odbora", "sednica odbora"),
    "slusanje": ("javno slušanje", "javna slušanja", "javnih slušanja"),
    "konferencija": ("konferencija za novinare", "konferencije za novinare", "konferencija za novinare"),
    "odbor_live": ("odbor", "odbora", "odbora"),
}


def _w(key: str, cyr: bool, *values) -> str:
    """The page's own words, in either script, escaped; `values` are of the same kind (numbers, our words)."""
    text = WORDS[key].format(*values) if values else WORDS[key]
    return escape(cyrillic(text) if cyr else text)


def _src(text: str, cyr: bool) -> str:
    """The Assembly's words (Cyrillic), in the page's script, escaped."""
    return escape(text if cyr else latin(text))


def _form(n: int, key: str) -> str:
    one, few, many = _FORMS[key]
    if n % 10 == 1 and n % 100 != 11:
        return f"{n} {one}"
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return f"{n} {few}"
    return f"{n} {many}"


def _cap(s: str) -> str:
    return s[:1].upper() + s[1:]


def hour(ev: dict) -> str:
    """"13.00", "9.30"; "—" without an hour."""
    h = ev.get("sat") or ""
    if len(h) == 5 and h[2] == ":":
        return f"{int(h[:2])}.{h[3:]}"
    return "—"


def starts(ev: dict, day: str, tz: ZoneInfo) -> datetime | None:
    h = ev.get("sat") or ""
    try:
        return datetime.fromisoformat(f"{day}T{h}").replace(tzinfo=tz) if len(h) == 5 else None
    except ValueError:
        return None


def hall_state(snap: dict, day: str) -> str:
    """The hall's row by the page's own state: on air while the broadcast is on; over when the page's day is this one."""
    if snap.get("stanje") not in (None, "nema_prenosa", "nepoznato"):
        return "uzivo"
    return "zavrsena" if snap.get("dan") == day and snap.get("danas") else "zakazana"


def state_of(ev: dict, *, day: str, now: datetime, tz: ZoneInfo, live: frozenset[str] | set[str], hall: str) -> str:
    """"uzivo", "zavrsena" or "zakazana", by the one rule (the module's head)."""
    if ev.get("vrsta") == "sala":
        return hall
    if ev["id"] in live:
        return "uzivo"
    at = starts(ev, day, tz)
    # a day looked at as it was: not over before it began; one without an hour ("30 минута након завршетка" of the
    # hall's sitting) not while the hall sits
    if ev.get("snimak") and (now >= at if at else hall != "uzivo"):
        return "zavrsena"
    return "zakazana"


# --- "uživo" from the broadcaster's channels (the log on the branch belezenje: kanali.csv) ----------------------------

def channel_rows(text: str) -> list[tuple[datetime, str, str, str]]:
    """kanali.csv (time in UTC, channel, the title it showed, the stream's answer) as rows, in order."""
    out = []
    for r in list(csv.reader(io.StringIO(text)))[1:]:
        if len(r) >= 4:
            try:
                out.append((datetime.fromisoformat(r[0]), r[1], r[2], r[3]))
            except ValueError:
                continue
    return sorted(out, key=lambda r: r[0])


def _core(ev: dict) -> str:
    """What a channel's title must hold for the event: a committee's name after "za", a conference's after "новинаре"."""
    if ev.get("telo"):
        name = normalize(ev["telo"])
        return name.split(" za ", 1)[1] if " za " in name else name
    t = normalize(ev.get("naslov", ""))
    return t.split(" novinare ", 1)[1] if " novinare " in t else ""


def from_channels(rows: list[tuple[datetime, str, str, str]], now: datetime, events: list[dict]) -> set[str]:
    """The events on air at `now` by the channels' titles: a channel whose last line before `now` shows a title (and
    whose stream answered, where it is checked) is on air with the event whose name stands in that title. The hall's
    channel is left out: the page knows the hall by itself."""
    last: dict[str, tuple[str, str]] = {}
    for t, ch, title, answer in rows:
        if t <= now:
            last[ch] = (title, answer)
    out = set()
    for ch, (title, answer) in last.items():
        if not title or answer not in ("200", "") or ch.startswith("Zasedanja"):
            continue
        said = f" {normalize(title)} "
        for ev in events:
            core = _core(ev) if ev.get("vrsta") in ("odbor", "slusanje", "konferencija") else ""
            if core and f" {core} " in said:
                out.add(ev["id"])
    return out


def sample_live(events: list[dict], *, day: str, now: datetime, tz: ZoneInfo) -> set[str]:
    """A MADE-UP "uživo", for the local test only, so that the states can be looked at: an event is on air from its
    hour for SAMPLE_SPAN minutes. Never on a page anyone else sees."""
    out = set()
    for ev in events:
        at, span = starts(ev, day, tz), SAMPLE_SPAN.get(ev.get("vrsta", ""))
        if at and span and 0 <= (now - at).total_seconds() < span * 60:
            out.add(ev["id"])
    return out


# --- the parts of the page -------------------------------------------------------------------------------------------

def _name(ev: dict, cyr: bool) -> str:
    """The row's short name: a committee's short name, a conference's who, the hall's or another's title."""
    if ev.get("kratko"):
        return _src(ev["kratko"], cyr)
    t = ev.get("naslov", "")
    for head in ("конференција за новинаре ", "јавно слушање "):
        if t.lower().startswith(head):
            t = t[len(head):]
    return _src(_cap(t), cyr)


def _full(ev: dict, cyr: bool) -> str:
    """The open row's full name and which sitting: "Odbor za spoljne poslove, Prva sednica"."""
    if ev.get("telo"):
        out = _src(ev["telo"], cyr)
        if ev.get("sednica"):  # "Прва", as the Assembly writes it
            out += f', {_src(ev["sednica"], cyr)} {_w("sitting", cyr)}'
        return out
    return _src(_cap(ev.get("naslov", "")), cyr)


def _links(ev: dict, st: str, *, cyr: bool, site: str) -> str:
    a = lambda href, key: f'<a href="{escape(href)}">{_w(key, cyr)}</a>'
    out = []
    if ev.get("vrsta") == "sala":
        return f'<a href="#sadrzaj">{_w("hall_here", cyr)}</a>'
    if st != "zavrsena":
        out.append(a(BROADCASTS, "broadcasts"))
    if ev.get("poziv"):
        out.append(a(ev["poziv"], "notice"))
    if ev.get("najava"):
        out.append(a(ev["najava"], "announce"))
    if ev.get("dokument"):
        out.append(a(ev["dokument"], "document"))
    if st == "zavrsena":
        if ev.get("snimak"):
            out.append(a(ev["snimak"], "recording"))
        if ev.get("youtube"):
            out.append(a("https://www.youtube.com/watch?v=" + ev["youtube"], "youtube"))
        if ev.get("stranica"):
            out.append(a(ev["stranica"], "page"))
    if ev.get("izvestaj"):
        out.append(a(ev["izvestaj"], "report"))
    if ev.get("zapisnik"):
        out.append(a(ev["zapisnik"], "minutes"))
    links = " · ".join(out)
    bills = [f'<a href="{escape(site + ("cir/" if cyr else "") + b["adresa"])}">{escape(cyrillic(b["naslov"]) if cyr else b["naslov"])}</a>'
             for b in ev.get("predlozi") or [] if b.get("adresa")]
    if bills:  # the bill's title as matched is Latin (odbori.join_bills)
        links += f'<br>{_w("bills", cyr)} ' + "; ".join(bills)
    return links


def _state(st: str, cyr: bool) -> str:
    return f'<span class="dsk-s dsk-{st}">{_w("st_" + st, cyr)}</span>'


def row(ev: dict, st: str, *, cyr: bool, site: str) -> str:
    """One event: hour, kind and short name, state; opened, the full name, which sitting, the room, the links."""
    x = [_src(ev["mesto"], cyr)] if ev.get("mesto") else []
    if ev.get("sat") and st == "zakazana":
        x.append(_w("at", cyr, hour(ev)))
    elif not ev.get("sat") and ev.get("kada"):
        x.append(_src(ev["kada"], cyr))
    return (f'<li class="dsk-{st}"><details><summary><span class="h">{hour(ev)}</span><span class="n"><i>{_w("kind_" + ev["vrsta"], cyr)} · </i>'
            f'<b>{_name(ev, cyr)}</b></span>{_state(st, cyr)}</summary><div class="dsk-o"><p class="t">{_full(ev, cyr)}</p>'
            + (f'<p class="x">{" · ".join(x)}</p>' if x else "") + f'<p class="l">{_links(ev, st, cyr=cyr, site=site)}</p></div></details></li>')


def _other(events: list[dict], cyr: bool) -> str:
    """The calendar's other events (the Speaker's meetings, visits) as one grey row, opened on a tap."""
    if not events:
        return ""
    items = "".join(f'<li><span class="h">{hour(e)}</span> {_src(_cap(e.get("naslov", "")), cyr)}</li>' for e in events)
    return (f'<li class="dsk-ost"><details><summary><span class="h"></span><span class="n">{_w("other", cyr)}: {len(events)}</span>'
            f'<span class="dsk-s"></span></summary><ul>{items}</ul></details></li>')


def _rows(evs: list[tuple[dict, str]], *, cyr: bool, site: str) -> str:
    return "".join(row(e, st, cyr=cyr, site=site) for e, st in evs)


def day_list(today: list[tuple[dict, str]], others: list[dict], *, cyr: bool, site: str, top: bool) -> str:
    """"Danas u Skupštini": every event of the day by the hour, the others in one grey row, and once, under it, what
    the page does not follow."""
    if not today and not others:
        return ""
    return (f'<section class="dsk{" dsk-up" if top else ""}" id="danas-u-skupstini"><h2>{_w("head", cyr)}</h2>'
            f'<ol class="dsk-l">{_rows(today, cyr=cyr, site=site)}{_other(others, cyr)}</ol>'
            f'<p class="dsk-note">{_w("note", cyr)} {_w("source", cyr)}</p></section>')


def jump(today: list[tuple[dict, str]], *, cyr: bool) -> str:
    """The line under the player on a day the hall sits: that there is more today, how much is on air, and a way down."""
    rest = [(e, st) for e, st in today if e["vrsta"] != "sala"]
    if not rest:
        return ""
    on = sum(1 for _, st in rest if st == "uzivo")
    kinds = [_form(n, k) for k in ("odbor", "slusanje", "konferencija") if (n := sum(1 for e, _ in rest if e["vrsta"] == k))]
    said = ", ".join(kinds)
    text = escape(cyrillic(said) if cyr else said)
    live = f'<b class="dsk-on">{_w("n_live", cyr, on)}</b> · ' if on else ""
    return f'<a class="dsk-jump" href="#danas-u-skupstini">{_w("jump", cyr)}: {live}{text} ↓</a>'


def _date(day: str, cyr: bool) -> str:
    d = datetime.fromisoformat(day)
    text = f"{_cap(WEEKDAYS[d.weekday()])}, {d.day}. {MONTHS[d.month - 1]}"
    return escape(cyrillic(text) if cyr else text)


def top(today: list[tuple[dict, str]], later: tuple[str, list[dict]] | None, *, now: datetime, day: str,
        tz: ZoneInfo, cyr: bool, site: str) -> str:
    """On a day the hall does not sit: what is on air now (one in a box of its own, several as their rows), else what
    is next today, else the next day with anything in the calendar, its first rows."""
    on = [(e, st) for e, st in today if st == "uzivo" and e["vrsta"] != "sala"]
    if len(on) == 1:
        e, _ = on[0]
        x = [_w("kind_" + e["vrsta"], cyr)]
        if e.get("sat"):
            x.append(_w("at", cyr, hour(e)))
        if e.get("mesto"):
            x.append(_src(e["mesto"], cyr))
        return (f'<div class="dsk-top dsk-live"><p class="k">{_w("live_now", cyr)}</p><p class="nm">{_full(e, cyr)}</p>'
                f'<p class="x">{" · ".join(x)}</p><p class="l">{_links(e, "uzivo", cyr=cyr, site=site)}</p></div>')
    if on:
        name = _form(len(on), "odbor_live") if all(e["vrsta"] == "odbor" for e, _ in on) else str(len(on))
        return (f'<div class="dsk-top dsk-live"><p class="k">{_w("live_now", cyr)}</p><p class="nm">{_w("n_live", cyr, name)}</p>'
                f'<ol class="dsk-l">{_rows(on, cyr=cyr, site=site)}</ol></div>')
    coming = [(e, st) for e, st in today if st == "zakazana" and e["vrsta"] != "sala"
              and (at := starts(e, day, tz)) is not None and at >= now]  # one without an hour can't be said next
    if coming:
        e, st = coming[0]
        return (f'<div class="dsk-top"><p class="k">{_w("next_today", cyr)}</p><p class="nm">{hour(e)} · {_full(e, cyr)}</p>'
                + (f'<p class="x">{_src(e["mesto"], cyr)}</p>' if e.get("mesto") else "")
                + f'<p class="l">{_links(e, st, cyr=cyr, site=site)}</p></div>')
    if not later:
        return f'<div class="dsk-top"><p class="k">{_w("nothing", cyr)}</p></div>'
    when, evs = later
    kinds = [_form(n, k) for k in ("odbor", "slusanje", "konferencija") if (n := sum(1 for e in evs if e["vrsta"] == k))]
    if any(e["vrsta"] == "sala" for e in evs):
        kinds.insert(0, cyrillic("sednica u sali") if cyr else "sednica u sali")
    first = next((hour(e) for e in evs if e.get("sat")), "")
    said = ", ".join(kinds) + (", " + WORDS["next_from"].format(first) if first else "")
    rows = [(e, "zakazana") for e in evs]
    shown, rest = rows[:3], rows[3:]
    more = (f'<details class="dsk-more"><summary>{_w("more_rows", cyr, len(rest))}</summary><ol class="dsk-l">'
            f'{_rows(rest, cyr=cyr, site=site)}</ol></details>') if rest else ""
    head = "next_none_left" if any(e["vrsta"] in SHOWN for e, _ in today) else "next_none"
    return (f'<div class="dsk-top"><p class="k">{_w(head, cyr)}</p><p class="nm">{_date(when, cyr)}: {escape(cyrillic(said) if cyr else said)}</p>'
            f'<ol class="dsk-l">{_rows(shown, cyr=cyr, site=site)}</ol>{more}</div>')


def parts(snap: dict, what: dict, *, cyr: bool, site: str, tz: ZoneInfo) -> str:
    """The page's new parts for `snap`, ordered by the styles: `what` is {"dan": the day, "sada": the moment (seconds),
    "danas": the day's events, "dalje": (the next day with any, its events) or None, "uzivo": the ids on air}."""
    day, now = what["dan"], datetime.fromtimestamp(what["sada"], tz)
    hall = hall_state(snap, day)
    live = frozenset(what.get("uzivo") or ())
    events = what.get("danas") or []
    today = [(e, state_of(e, day=day, now=now, tz=tz, live=live, hall=hall)) for e in events if e.get("vrsta") in SHOWN]
    others = [e for e in events if e.get("vrsta") not in SHOWN]
    later = what.get("dalje")
    later = (later[0], [e for e in later[1] if e.get("vrsta") in SHOWN]) if later else None
    if hall == "uzivo":
        return jump(today, cyr=cyr) + day_list(today, others, cyr=cyr, site=site, top=False)
    out = top(today, later if later and later[1] else None, now=now, day=day, tz=tz, cyr=cyr, site=site)
    out += day_list(today, others, cyr=cyr, site=site, top=True)
    if snap.get("ranije") and snap.get("dan") and snap.get("danas"):
        d = datetime.fromisoformat(snap["dan"])
        when = f"{d.day}. {MONTHS[d.month - 1]}"
        out += f'<p class="dsk-sala meta">{_w("hall_last", cyr, when)}</p>'
    return out


def next_day(days: dict[str, list[dict]], day: str) -> tuple[str, list[dict]] | None:
    """The first day after `day` with a sitting, a hearing or a conference in the calendar."""
    for d in sorted(days):
        if d > day and any(e.get("vrsta") in SHOWN for e in days[d]):
            return d, days[d]
    return None
