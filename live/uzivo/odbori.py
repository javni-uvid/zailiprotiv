"""Today in the Assembly beside the hall: the committees' sittings, the public hearings and the press conferences, on the
live page (1 Dec 2026, the maintainer: "da li mozemo krenuti da pravimo lokalnu test verziju?"; a local test, run by
tools/mikrofon_lokalno.py, nothing of it on the live service until he chooses among the sketches of 30 Nov).

Direction A of the sketches, by their recommendation: on a day the hall sits, its first screen as it is, one line under
the player ("Još danas: …  ↓", in the page from its first load, of a fixed height) and the day's list below the agenda;
on a day it does not, what is live now on top (one, or "N odbora uživo" with their rows), else what comes next, and the
hall's last day below. One row's shape for every event, by the hour, opened on a tap (<details>, without the script):
the full name, which sitting, the room, and only the links that stand in for the page's player (2 Dec 2026). No "who
speaks", no transcript, no summary, nobody's attendance, and no sentence of explanation under the list. On a day only
they sit, the hall's last day is one line (`quiet`).

One player on the page, the day's list its chooser (1 Dec 2026, the maintainer: "ljudi dodju - mogu da vide raspored
za dan - izaberu koji prenos zele da gledaju i da pustimo taj prenos"; "svakako bih uvek prioritizovao skupstinu"; and
of the exception to principle 5, the broadcaster and hls.js: "1 da / 2 ovo je u redu, sve sredjeno / 3 mozemo"): the
hall first in the list and in the player; a row on air whose channel is sure has "▶ Gledaj" (the broadcaster's HLS,
`go`), a finished one with the archive's file "▶ Snimak"; on a day the hall is not on air the player offers the one
event on air or waits for a choice (`screen`). static/odbori.js plays them, only on a press.

An event's state, one rule for all: "završena" once the Assembly gives its recording (a sitting's page, the
calendar's archive file of a conference); "uživo" only where the caller says so (the broadcaster's channels' titles,
`from_channels`, behind a switch until their log is read); otherwise "zakazana", with its hour. The hall's row takes
the page's own state. The events are shaped by the site (zailiprotiv.dan_skupstine.day_events), in the Assembly's
Cyrillic; only the standard library here, as page.py."""

from __future__ import annotations

import csv
import io
import re
from datetime import datetime, timedelta
from html import escape
from zoneinfo import ZoneInfo

from .names import cyrillic, latin, normalize
from .texts import MONTHS, WEEKDAYS

# The broadcaster's streams by the channel's name on nsrsSvi.htm, where the name is known (tools/kanali.py, STREAMS): a
# channel not here (the hearings', "Ostalo", "Predsednik") gets no player and no link to a broadcast elsewhere.
STREAMS = {**{f"Odbori {i}": f"nsOdbor{i}" for i in range(1, 13)}, "Konferencije1": "nsKonf"}
# What a live stream's address may be built from, here and in odbori.js: nothing else is ever played.
STREAM_NAME = re.compile(r"^ns(Odbor([1-9]|1[0-2])|Konf)$")
ARCHIVE = "https://arhiva.videonet.co.rs/"  # a finished event's recording plays in the page's player (mikrofon.js)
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
    "recording": "snimak ↗", "youtube": "YouTube ↗",
    "bills": "Na dnevnom redu:",
    "other": "Ostalo u kalendaru",
    "live_now": "Uživo sada",
    "n_live": "{} uživo",
    "next_none_left": "Danas više nema sednice ni konferencije · sledeće",
    "next_none": "Danas nema sednice ni konferencije · sledeće",
    "next_from": "od {}",
    "nothing": "U kalendaru Skupštine za sledeće dve nedelje nema sednice ni konferencije.",
    "more_rows": "još {}",
    "recent": "Poslednji snimak odbora",
    "earlier": "Još iz odbora",
    "play_recent": "▶ Pusti snimak",
    "hall_last": "Sala: poslednji dan sednice, {}",
    # where a finished sitting's summary says each thing from (2 Dec 2026, the maintainer: "moze na stranu - nek stoji")
    "src_objava": "objava Skupštine", "src_prepis": "automatski prepis",
    # the day's wholes (2 Dec 2026, the maintainer: "B"; of the third's heading: "Može Završeno"): "Uživo sada" is live_now
    "b_next": "Sledeće", "b_done": "Završeno",
    # what opens under it: the agenda, and the committee's chair, deputy and members, the Assembly's own words
    "inf_agenda": "Dnevni red", "inf_chair": "Predsednik", "inf_deputy": "Zamenik predsednika", "inf_members": "Članovi",
    # one player, the day's list its chooser (1 Dec 2026, the maintainer: "ljudi dodju - mogu da vide raspored za dan -
    # izaberu koji prenos zele da gledaju i da pustimo taj prenos"; "svakako bih uvek prioritizovao skupstinu")
    "watch": "▶ Gledaj", "rec": "▶ Snimak",
    "watching": "Gledate", "back": "Nazad na salu",
    "resumed": "Sala je nastavila: vrati se na salu",
    "stopped": "Prenos je stao.", "next": "Sledeće: {}", "schedule": "Raspored ↓",
    "no_hls": "Ovaj pregledač ne pušta prenos na našoj strani.",
    "wait": "{} uživo · izaberite u rasporedu ↓",
}
_FORMS = {  # one, two to four, five and more
    "odbor": ("sednica odbora", "sednice odbora", "sednica odbora"),
    "agenda": ("tačka dnevnog reda", "tačke dnevnog reda", "tačaka dnevnog reda"),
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


def stream_url(name: str) -> str:
    """The broadcaster's live stream (HLS) of a channel; "" for a name not among the known ones."""
    if not STREAM_NAME.match(name or ""):
        return ""
    return f"https://rrr.sz.xlcdn.com/?account=frametv&file={name}&type=live&service=wowza&protocol=https&output=playlist.m3u8"


def player_url(name: str) -> str:
    """The broadcaster's own player of a channel, the link where a browser does not play HLS itself."""
    return f"https://rrr.sz.xlcdn.com/?account=frametv&file={name}&type=live&service=wowza&output=player" if STREAM_NAME.match(name or "") else "#"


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


def state_of(ev: dict, *, day: str, now: datetime, tz: ZoneInfo, live: frozenset[str] | set[str], hall: str,
             was: frozenset[str] | set[str] = frozenset()) -> str:
    """"uzivo", "zavrsena", "zakazana" or "prosla", by the one rule (the module's head). "prosla": its hour has passed,
    nothing says it is on air and the Assembly has not given its recording yet; shown with no state at all, rather than
    "zakazana" for a sitting that may be over or late (2 Dec 2026: on 30 Nov the sitting of 12.15 stood as "zakazana" all
    afternoon), and with no sentence saying why."""
    if ev.get("vrsta") == "sala":
        return hall
    if ev["id"] in live:
        return "uzivo"
    at = starts(ev, day, tz)
    # a day looked at as it was: not over before it began; one without an hour ("30 минута након завршетка" of the
    # hall's sitting) not while the hall sits
    if ev.get("snimak") and (now >= at if at else hall != "uzivo"):
        return "zavrsena"
    if ev["id"] in was:  # seen on air today, its channel stopped since: over, with no word said (2 Dec 2026)
        return "bila"
    if at and now >= at:
        return "prosla"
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


def from_channels(rows: list[tuple[datetime, str, str, str]], now: datetime, events: list[dict]) -> dict[str, str]:
    """The events on air at `now` by the channels' titles, each with its channel's stream ("" where it is not sure): a
    channel whose last line before `now` shows a title (and whose stream answered, where it is checked) is on air with
    the event whose name stands in that title. A stream goes with an event only when the channel's name is known
    (STREAMS), its title names that one event alone, and no other channel names it: where the link is not sure there
    is no player, only the link to all the channels. The hall's channel is left out: the page knows the hall by itself."""
    last: dict[str, tuple[str, str]] = {}
    for t, ch, title, answer in rows:
        if t <= now:
            last[ch] = (title, answer)
    found: dict[str, list[str]] = {}  # event -> channels naming it
    for ch, (title, answer) in sorted(last.items()):
        if not title or answer not in ("200", "") or ch.startswith("Zasedanja"):
            continue
        said = f" {normalize(title)} "
        named = [ev["id"] for ev in events if ev.get("vrsta") in ("odbor", "slusanje", "konferencija")
                 and (core := _core(ev)) and f" {core} " in said]
        for i in named:
            found.setdefault(i, []).append(ch if len(named) == 1 else "")
    return {i: (STREAMS.get(chs[0], "") if len(chs) == 1 else "") for i, chs in found.items()}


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


def _bills(ev: dict, *, cyr: bool, site: str) -> list[tuple[dict, str]]:
    """Our pages of the bills on the sitting's agenda, each with its link (the title as matched is Latin: join_bills)."""
    return [(b, f'<a href="{escape(site + ("cir/" if cyr else "") + b["adresa"])}">{escape(cyrillic(b["naslov"]) if cyr else b["naslov"])}</a>')
            for b in ev.get("predlozi") or [] if isinstance(b, dict) and b.get("adresa") and b.get("naslov")]


def _links(ev: dict, st: str, *, cyr: bool, site: str, played: bool = False, bills: bool = True) -> str:
    """Only the links that stand in for the page's own player (2 Dec 2026, the maintainer: "Skloni link ka pozivima";
    "trebaju ostati samo linkovi koji zamene plejer kod nas"): the broadcaster's channels while there is no "Gledaj" here,
    the recording elsewhere (a file not in the archive, YouTube) while there is no "Snimak" here (`played`: the row has
    either). No notice, announcement, page, minutes or report of the Assembly's; the data keeps them. Our own pages of
    the bills on the agenda stay."""
    a = lambda href, key: f'<a href="{escape(href)}">{_w(key, cyr)}</a>'
    out = []
    if ev.get("vrsta") == "sala":
        return ""
    if not played and st == "zavrsena":
        if ev.get("snimak") and not ev["snimak"].startswith(ARCHIVE):
            out.append(a(ev["snimak"], "recording"))
        elif ev.get("youtube"):
            out.append(a("https://www.youtube.com/watch?v=" + ev["youtube"], "youtube"))
    links = " · ".join(out)
    ours = [a for _, a in _bills(ev, cyr=cyr, site=site)] if bills else []
    if ours:  # where the row has no fold; with one, they are under its agenda (`info`)
        links += (f'<br>' if links else "") + f'{_w("bills", cyr)} ' + "; ".join(ours)
    return links


def go(ev: dict, st: str, *, cyr: bool, stream: str = "", video: str = "", featured: bool = False) -> str:
    """The row's button for the page's one player, or "": the hall's broadcast while it sits (`video`, its YouTube id),
    an event on air whose channel is sure (`stream`), a finished one's recording in the broadcaster's archive. Each a
    link without the script: the broadcaster's player, the recording's file."""
    full = _full(ev, cyr)
    if ev.get("vrsta") == "sala":
        if st == "uzivo" and video:
            return (f'<a class="dsk-go" href="https://www.youtube.com/watch?v={escape(video)}" data-yt="{escape(video)}" data-t="0" '
                    f'data-izbor="sala" data-naziv="{full}">{_w("watch", cyr)}</a>')
        return ""
    if st == "uzivo" and stream and STREAM_NAME.match(stream):
        return (f'<a class="dsk-go" href="{escape(player_url(stream))}" data-hls="{escape(stream)}" data-izbor="{escape(ev["id"])}" '
                f'data-naziv="{full}">{_w("watch", cyr)}</a>')
    if st == "zavrsena" and (ev.get("snimak") or "").startswith(ARCHIVE):
        return (f'<a class="dsk-go dsk-rec" href="{escape(ev["snimak"])}" data-file="{escape(ev["snimak"])}" data-t="0" '
                f'data-izbor="{escape(ev["id"])}" data-naziv="{full}">{_w("play_recent" if featured else "rec", cyr)}</a>')
    return ""


def _quiet_kind(evs: list[dict]) -> str:
    """The kind more than half of the rows (the hall's aside) are of, said once over the list, so no row says it; "" when
    no kind is. One rule for every list."""
    kinds = [e.get("vrsta") for e in evs if e.get("vrsta") != "sala"]
    top = max(set(kinds), key=kinds.count) if kinds else ""
    return top if top and kinds.count(top) * 2 > len(kinds) else ""


def _count(evs: list[dict], cyr: bool) -> str:
    """"16 sednica odbora", "3 sednice odbora, 1 konferencija za novinare": the day's events by kind, our words."""
    said = ", ".join(_form(n, k) for k in ("odbor", "slusanje", "konferencija") if (n := sum(1 for e in evs if e.get("vrsta") == k)))
    return escape(cyrillic(said) if cyr else said)


def _next_hour(rows: list[tuple[dict, str]]) -> str:
    """The hour of what comes next: the earliest of the rows not begun ("zakazana" is before its hour)."""
    return min((e.get("sat") for e, st in rows if st == "zakazana" and e.get("sat")), default="")


SUMMARY_SHOWN = 1  # a summary's sentences on its card, the rest once opened: 17 in full were 10.5 screens


def _said(ev: dict) -> list[tuple[str, str]]:
    """A finished sitting's summary (`sazetak`: [{"t": a sentence, "izvor": "objava" | "prepis"}], written in Latin), as
    (source, sentence); a sentence of no known source, or empty, left out."""
    return [(x["izvor"], " ".join(x["t"].split())) for x in ev.get("sazetak") or []
            if isinstance(x, dict) and x.get("izvor") in ("objava", "prepis") and isinstance(x.get("t"), str) and x["t"].strip()]


def _runs(part: list[tuple[str, str]], cyr: bool) -> str:
    """Sentences as text, each run from one source followed by a quiet word of where it is from: the Assembly's notice
    or the automatic transcript (2 Dec 2026, the maintainer: "moze na stranu - nek stoji / 2 u redu je ovako")."""
    out: list[tuple[str, list[str]]] = []
    for src, text in part:
        if out and out[-1][0] == src:
            out[-1][1].append(text)
        else:
            out.append((src, [text]))
    return "".join(f'<span class="dsk-sz-p">{escape(cyrillic(" ".join(ts)) if cyr else " ".join(ts))} '
                   f'<span class="dsk-izv">{_w("src_" + src, cyr)}</span></span>' for src, ts in out)


# The day as three wholes (2 Dec 2026, the maintainer, of the three looks: "B"; asked of: "ulepsaj malo trenutni kalendar
# / ne svidja mi se kako je podeseno da se kartice otvaraju pa onda ima jos jedno otvaranje / dodatno sve izgleda mnogo
# bazicno"): what is on air now (dark cards, "Gledaj"), what comes next (close rows, the hour and the name), what is over
# (cards with the summary's first sentence and "Snimak"). Every card opens once, where there is anything to show, and
# shows it all at once: no fold in a fold. The hall first and on its own while it sits.

# The members as a grid of faces in an opened card; False leaves them out, the chair and the deputy staying (2 Dec 2026,
# the conductor: one switch, should the data of who sits on a committee prove wrong).
MEMBERS_SHOWN = True
# The lists' colours of the faces' rings, as page.LIST_COLOURS (a test keeps the two the same): the rest grey.
RING = {"Aleksandar Vučić - Srbija pobeđuje": "c-av", "Studentska lista": "c-sl"}
# An opened card's closing at its foot, for a long one (2 Dec 2026, the maintainer: "Daj opciju da se kartice sklope nazad
# isto"): the arrow of its line turned up, no word; for touch and the mouse only (odbori.js shows it when the open part is
# long), as the card's own line, a disclosure with its state, closes it for the keyboard and screen readers.
FOOT = '<button type="button" class="dsk-zatvori" hidden tabindex="-1" aria-hidden="true"><i></i></button>'
_PHOTO = re.compile(r"[0-9A-Za-z-]+\.(jpg|jpeg|png|webp)")
_MP = re.compile(r"poslanik/[a-z0-9-]+")


def _face(p: dict, *, cyr: bool, site: str, role: str = "") -> str:
    """A member's face, linked to our MP's page where the address is one: the portrait the site serves (`foto`), round,
    in a ring of the list's colour (`lista`), of a fixed size so nothing moves as it loads, and loaded only once shown
    (an opened card); the initials where there is no portrait. With `role` (the chair, the deputy) larger, the name and
    the role beside it; else the given name and the surname under it."""
    raw = " ".join(str(p.get("ime", "")).split())
    words = (raw if cyr else latin(raw)).split(" ")
    first, last = words[0], " ".join(words[1:])
    foto = str(p.get("foto") or "")
    px = 56 if role else 48
    img = (f'<img src="{escape(site)}foto/{escape(foto)}" width="{px}" height="{px}" alt="" loading="lazy">' if _PHOTO.fullmatch(foto)
           else f'<i aria-hidden="true">{escape(first[:1] + last[:1])}</i>')
    body = (f'{img}<span><b>{escape(" ".join(words))}</b><small>{role}</small></span>' if role
            else f'{img}<small>{escape(first)}</small><b>{escape(last)}</b>')
    cls = f'{"dsk-fb" if role else "dsk-fc"} r-{RING.get(str(p.get("lista") or ""), "lx")}'
    href = str(p.get("adresa", ""))
    if _MP.fullmatch(href):
        return f'<a class="{cls}" href="{escape(site + ("cir/" if cyr else "") + href)}">{body}</a>'
    return f'<span class="{cls}">{body}</span>'


def _faces_small(body: dict, *, site: str) -> str:
    """The chair's and the deputy's faces beside a finished card's "Snimak", small, for the eye only (the card names them
    once opened); "" where neither is known."""
    out = []
    for key in ("predsednik", "zamenik"):
        p = body.get(key)
        if isinstance(p, dict) and p.get("ime"):
            raw = latin(" ".join(str(p["ime"]).split())).split(" ")
            foto = str(p.get("foto") or "")
            img = (f'<img src="{escape(site)}foto/{escape(foto)}" width="36" height="36" alt="" loading="lazy">' if _PHOTO.fullmatch(foto)
                   else f'<i>{escape(raw[0][:1] + raw[-1][:1])}</i>')
            out.append(f'<span class="r-{RING.get(str(p.get("lista") or ""), "lx")}">{img}</span>')
    return f'<span class="dsk-st" aria-hidden="true">{"".join(out)}</span>' if out else ""


def info(ev: dict, st: str, *, cyr: bool, site: str) -> tuple[str, str]:
    """What is known of a sitting, before it begins too (2 Dec 2026, the maintainer: "mozda pod time da se rasiri info o
    sednici cak i pre nego sto pocne mozemo staviti na primer ko su clanovi, ko je predsednik ako znamo koja je tema
    itd"): (what stands on the card, what its one opening shows). Standing: once it is over, its summary's first
    sentence. Opened, in short blocks with quiet headings: the rest of the summary; its agenda as the notice gives it
    (`dnevni_red`), our bills right under it; who chairs the committee and its deputy, a face with the name and the role;
    its members as a grid of faces (`_telo`: the site's `tela`, by the body's name), each linked to our MP's page.
    Membership only, never who was at the sitting."""
    said = _said(ev) if st in ("zavrsena", "prosla") else []
    head = _runs(said[:SUMMARY_SHOWN], cyr)
    blocks = []
    if said[SUMMARY_SHOWN:]:
        blocks.append(f'<p class="dsk-sz">{_runs(said[SUMMARY_SHOWN:], cyr)}</p>')
    items = [x for x in ev.get("dnevni_red") or [] if isinstance(x, str) and x.strip()]
    # Our bills right under the agenda (2 Dec 2026, the conductor, of the first look): an item that names one word for
    # word is itself the link, and the separate line goes for that one.
    bills, named = _bills(ev, cyr=cyr, site=site), set()
    lis = []
    for x in items:
        plain = " ".join(latin(x).lower().split())
        b = next(((i, (bill, a)) for i, (bill, a) in enumerate(bills)
                  if i not in named and " ".join(bill["naslov"].lower().split()) in plain), None)
        text = _src(x.strip(), cyr)
        if b:
            named.add(b[0])
            text = f'<a href="{escape(site + ("cir/" if cyr else "") + b[1][0]["adresa"])}">{text}</a>'
        lis.append(f"<li>{text}</li>")
    rest = [a for i, (_, a) in enumerate(bills) if i not in named]
    line = f'<p class="dsk-zak">{_w("bills", cyr)} {"; ".join(rest)}</p>' if rest else ""
    if items:
        blocks.append(f'<div class="dsk-inf"><p class="dsk-inf-h">{_w("inf_agenda", cyr)}</p><ol>{"".join(lis)}</ol>{line}</div>')
    elif line:
        blocks.append(f'<div class="dsk-inf">{line}</div>')
    body = ev.get("_telo") if isinstance(ev.get("_telo"), dict) else {}
    top = "".join(_face(body[k], cyr=cyr, site=site, role=_w(w, cyr)) for k, w in (("predsednik", "inf_chair"), ("zamenik", "inf_deputy"))
                  if isinstance(body.get(k), dict) and body[k].get("ime"))
    if top:
        blocks.append(f'<div class="dsk-pp">{top}</div>')
    members = [m for m in body.get("clanovi") or [] if isinstance(m, dict) and m.get("ime")] if MEMBERS_SHOWN else []
    if members:
        blocks.append(f'<div class="dsk-inf"><p class="dsk-inf-h">{_w("inf_members", cyr)}</p><div class="dsk-mr">'
                      + "".join(_face(m, cyr=cyr, site=site) for m in members) + "</div></div>")
    if not blocks or blocks == [f'<div class="dsk-inf">{line}</div>']:  # the bills alone open nothing: under the name
        return head, ""
    return head, "".join(blocks)


def card(ev: dict, st: str, *, cyr: bool, site: str, whole: str, stream: str = "", video: str = "", plain: str = "",
         nx: bool = False, offered: bool = False, recorded: str = "", featured: bool = False) -> str:
    """One event as a card of its whole (`whole`): "on" on air, "sl" what comes next (a close row: the hour, the name),
    "gt" over. The card's line is its one control where it opens (<details>, kept open over a refresh by its id); the
    buttons in one row under it: the player's ("▶ Gledaj", "▶ Snimak"; none where the player on top already offers this
    one, `offered`), beside a finished one's the chair's and the deputy's faces, then the links that stand in for the
    player. Above the name what is news of it and its kind where the list does not say it (`plain`); the full name and
    which sitting only for screen readers. `nx`: what comes next."""
    button = "" if offered else go(ev, st, cyr=cyr, stream=stream, video=video, featured=featured)
    short, full = _name(ev, cyr), _full(ev, cyr)
    name = short if full == short else f'<span aria-hidden="true">{short}</span><span class="sr">{full}</span>'
    first, more = info(ev, st, cyr=cyr, site=site)
    links = _links(ev, st, cyr=cyr, site=site, played=bool(go(ev, st, cyr=cyr, stream=stream, video=video)), bills=not more)
    kind = _w("kind_" + ev["vrsta"], cyr) if ev.get("vrsta") != plain else ""
    if whole == "sl":
        head = (f'<span class="h">{hour(ev)}</span><span class="dsk-nm">{name}</span>'
                + (f'<span class="dsk-m">{kind}</span>' if kind else ""))
        agenda = [x.strip() for x in ev.get("dnevni_red") or [] if isinstance(x, str) and x.strip()]
        if nx:
            label = _w("b_next", cyr) + (f" · {kind}" if kind else "")
            head += f'<span class="plan-kind">{label}</span>'
            if agenda:
                first_item = " ".join(agenda[0].split())
                if len(first_item) > 108:
                    first_item = first_item[:108].rsplit(" ", 1)[0].rstrip(" ,;") + "…"
                head += f'<span class="plan-topic">{_src(first_item, cyr)}</span>'
        if agenda:
            count = _form(len(agenda), "agenda")
            head += f'<span class="plan-count">{cyrillic(count) if cyr else count}</span>'
    else:
        bits = []
        if recorded:
            bits.append(_date(recorded, cyr))
            if ev.get("sat"):
                bits.append(hour(ev))
        elif st == "uzivo":
            bits.append(f'<b class="dsk-uzivo">{_w("st_uzivo", cyr)}</b>')
            if ev.get("sat"):
                bits.append(_w("next_from", cyr, hour(ev)))
        else:
            bits.append(f'<span class="h">{hour(ev)}</span>')
            if st == "zavrsena":
                bits.append(f'<b class="dsk-zavrsena">{_w("st_zavrsena", cyr)}</b>')
        if kind:
            bits.append(kind)
        head = (f'<span class="dsk-m">{" · ".join(bits)}</span><span class="dsk-nm">{name}</span>'
                + (f'<span class="dsk-sz">{first}</span>' if first else ""))
    fid = "o-" + re.sub(r"[^A-Za-z0-9-]", "", str(ev.get("id", "")))
    top = (f'<details class="dsk-o" id="{fid}"><summary>{head}</summary><div class="dsk-in">{more}</div></details>' if more
           else f'<div class="dsk-o">{head}</div>')
    small = whole == "gt" and not first and not button  # over, with neither summary nor recording: its name alone
    faces = _faces_small(ev.get("_telo") or {}, site=site) if whole == "gt" and not small else ""
    acts = button + faces + (f'<span class="dsk-z">{links}</span>' if links else "")
    cls = f"dsk-e dsk-{st} dsk-k-{whole}" + (" dsk-nx" if nx else "") + (" dsk-mala" if small else "") + (" dsk-ima" if more else "")
    return (f'<li class="{cls}">{top}' + (f'<div class="dsk-a">{acts}{FOOT if more else ""}</div>' if acts or more else "")
            + "</li>")


def _other(events: list[dict], cyr: bool) -> str:
    """The calendar's other events (the Speaker's meetings, visits) as one grey line at the end, opened on a tap."""
    if not events:
        return ""
    items = "".join(f'<li><span class="h">{hour(e)}</span> {_src(_cap(e.get("naslov", "")), cyr)}</li>' for e in events)
    return (f'<details class="dsk-ost" id="dsk-ost"><summary>{_w("other", cyr)}: {len(events)}</summary>'
            f'<ul>{items}</ul></details>')


def _cards(evs: list[tuple[dict, str]], whole: str, *, cyr: bool, site: str, live: dict | None = None, video: str = "",
           plain: str = "", nx: str = "", offered: str = "") -> str:
    live = live or {}
    return "".join(card(e, st, cyr=cyr, site=site, whole=whole, stream=live.get(e["id"], ""), video=video, plain=plain,
                        nx=bool(nx) and st == "zakazana" and e.get("sat") == nx, offered=e["id"] == offered) for e, st in evs)


def _unjoined(what: dict, *, cyr: bool) -> str:
    """The broadcaster's channels on air that no card is joined to for sure, each a card of its own in "Uživo sada" by
    the channel's title without its date and hour (the player's chooser of 2 Dec 2026, in the list now: nothing twice)."""
    joined: dict[str, list[str]] = {}
    for i, s in _live(what).items():
        if s:
            joined.setdefault(s, []).append(i)
    by_id = {e["id"] for e in what.get("danas") or []}
    out = []
    for k in what.get("kanali") or []:
        s = k.get("tok", "")
        ids = joined.get(s, [])
        if not STREAM_NAME.match(s) or (len(ids) == 1 and ids[0] in by_id):
            continue
        name = _src(channel_name(k.get("naslov", "")), cyr)
        if name:
            out.append(f'<li class="dsk-e dsk-uzivo dsk-k-on"><div class="dsk-o"><span class="dsk-m"><b class="dsk-uzivo">'
                       f'{_w("st_uzivo", cyr)}</b></span><span class="dsk-nm">{name}</span></div><div class="dsk-a">'
                       f'<a class="dsk-go" href="{escape(player_url(s))}" data-hls="{escape(s)}" data-izbor="{escape(s)}" '
                       f'data-naziv="{name}">{_w("watch", cyr)}</a></div></li>')
    return "".join(out)


# How long after its hour a sitting never seen on air nor over stays among what comes next (it may be late, or on air on
# no channel we know), quiet and after what is still to come; after that it stands among the finished ones, with no
# state said (2 Dec 2026). One seen on air whose channel stopped is among the finished at once ("bila").
LATE_WAIT = 60 * 60


def day_list(today: list[tuple[dict, str]], others: list[dict], *, cyr: bool, site: str, top: bool,
             live: dict | None = None, video: str = "", what: dict | None = None, offered: str = "",
             now: datetime | None = None, tz: ZoneInfo | None = None) -> str:
    """"Danas u Skupštini" as three wholes, each by the hour: "Uživo sada", "Sledeće" (with what has passed its hour
    and is neither on air nor over, quiet), "Završeno"; the hall first and on its own; the others in one grey line at
    the end. Under the heading how many of each kind, so that a card need not say the kind most are of. No sentence of
    explanation (1 Dec 2026, the maintainer: "ovo brisi i ovakva objasnjenja")."""
    if not today and not others:
        return ""
    evs = [e for e, _ in today]
    plain = _quiet_kind(evs)
    count = _count(evs, cyr)
    hall = [(e, st) for e, st in today if e["vrsta"] == "sala"]
    rest = [(e, st) for e, st in today if e["vrsta"] != "sala"]
    kw = dict(cyr=cyr, site=site, live=live, video=video, plain=plain)
    on = _cards([r for r in rest if r[1] == "uzivo"], "on", offered=offered, **kw) + (_unjoined(what, cyr=cyr) if what else "")
    day = (what or {}).get("dan", "")

    def late(e: dict) -> bool:
        at = starts(e, day, tz) if day and tz else None
        return bool(at and now and (now - at).total_seconds() > LATE_WAIT)
    nxt = ([r for r in rest if r[1] == "zakazana"] + [r for r in rest if r[1] == "prosla" and not late(r[0])])
    done = [r for r in rest if r[1] in ("zavrsena", "bila") or (r[1] == "prosla" and late(r[0]))]
    out = []
    if hall:
        out.append(f'<ul class="dsk-kt dsk-b-sala">{_cards(hall, "on" if hall[0][1] == "uzivo" else "gt", **kw)}</ul>')
    if on:
        out.append(f'<div class="dsk-b dsk-b-on"><h3 class="dsk-bh">{_w("live_now", cyr)}</h3><ul class="dsk-kt">{on}</ul></div>')
    if nxt:
        out.append(f'<div class="dsk-b dsk-b-sl"><h3 class="dsk-bh">{_w("b_next", cyr)}</h3><ol class="dsk-sl">'
                   f'{_cards(nxt, "sl", nx=_next_hour(today), **kw)}</ol></div>')
    if done:
        out.append(f'<div class="dsk-b dsk-b-gt"><h3 class="dsk-bh">{_w("b_done", cyr)}</h3><ul class="dsk-kt">'
                   f'{_cards(done, "gt", **kw)}</ul></div>')
    date_line = (f'<p class="plan-date">{_date(day, cyr)}</p>' if nxt and day and top else "")
    return (f'<section class="dsk{" dsk-up" if top else ""}" id="danas-u-skupstini"><h2>{_w("head", cyr)}</h2>' + date_line
            + (f'<p class="dsk-c">{count}</p>' if count else "") + "".join(out) + _other(others, cyr) + f"{_words(cyr)}</section>")


def _words(cyr: bool) -> str:
    """The script's words (odbori.js), in the page's script: written here once, read there."""
    keys = ("watching", "back", "resumed", "stopped", "next", "schedule", "no_hls")
    return '<div id="dsk-w" hidden>' + "".join(f'<span data-w="{k}">{_w(k, cyr)}</span>' for k in keys) + "</div>"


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
        tz: ZoneInfo, cyr: bool, site: str, live: dict | None = None) -> str:
    """On a day the hall does not sit: what is on air now (one in a box of its own, several as their rows), else what
    is next today, else the next day with anything in the calendar, its first rows."""
    on = [(e, st) for e, st in today if st == "uzivo" and e["vrsta"] != "sala"]
    if len(on) == 1:
        e, _ = on[0]
        x = [_w("kind_" + e["vrsta"], cyr)]
        if e.get("sat"):
            x.append(_w("at", cyr, hour(e)))
        return (f'<div class="dsk-top dsk-live"><p class="k">{_w("live_now", cyr)}</p><p class="nm">{_full(e, cyr)}</p>'
                f'<p class="x">{" · ".join(x)}</p>{go(e, "uzivo", cyr=cyr, stream=(live or {}).get(e["id"], ""))}'
                f'<p class="l">{_links(e, "uzivo", cyr=cyr, site=site, played=bool(go(e, "uzivo", cyr=cyr, stream=(live or {}).get(e["id"], ""))))}</p></div>')
    if on:
        name = _form(len(on), "odbor_live") if all(e["vrsta"] == "odbor" for e, _ in on) else str(len(on))
        return (f'<div class="dsk-top dsk-live"><p class="k">{_w("live_now", cyr)}</p><p class="nm">{_w("n_live", cyr, name)}</p>'
                f'<ul class="dsk-kt">{_cards(on, "on", cyr=cyr, site=site, live=live)}</ul></div>')
    coming = [(e, st) for e, st in today if st == "zakazana" and e["vrsta"] != "sala"
              and (at := starts(e, day, tz)) is not None and at >= now]  # one without an hour can't be said next
    if coming:  # marked in the list below (`dsk-nx`), not said twice in a row
        return ""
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
    more = (f'<details class="dsk-more" id="dsk-more"><summary>{_w("more_rows", cyr, len(rest))}</summary><ol class="dsk-sl">'
            f'{_cards(rest, "sl", cyr=cyr, site=site)}</ol></details>') if rest else ""
    head = "next_none_left" if any(e["vrsta"] in SHOWN for e, _ in today) else "next_none"
    return (f'<div class="dsk-top"><p class="k">{_w(head, cyr)}</p><p class="nm">{_date(when, cyr)}: {escape(cyrillic(said) if cyr else said)}</p>'
            f'<ol class="dsk-sl">{_cards(shown, "sl", cyr=cyr, site=site)}</ol>{more}</div>')


def _live(what: dict) -> dict[str, str]:
    """The events on air, each with its stream ("" where not sure): `what["uzivo"]` as from_channels gives it, or a
    plain set of ids (no stream for any)."""
    got = what.get("uzivo") or {}
    return dict(got) if isinstance(got, dict) else {i: "" for i in got}


def _today(events: list[dict], *, day: str, now: datetime, tz: ZoneInfo, live: dict, hall: str,
           was: frozenset[str] | set[str] = frozenset()) -> list[tuple[dict, str]]:
    """The day's rows with their states: the hall first whatever its hour (1 Dec 2026, the maintainer: "svakako bih
    uvek prioritizovao skupstinu"), the rest by the hour, as given."""
    rows = [(e, state_of(e, day=day, now=now, tz=tz, live=live, hall=hall, was=was)) for e in events if e.get("vrsta") in SHOWN]
    return sorted(rows, key=lambda r: r[0].get("vrsta") != "sala")


def screen(snap: dict, what: dict, *, cyr: bool, tz: ZoneInfo) -> str:
    """What the page's one player offers on a day the hall is not on air, or "" for the player as it is: one event on
    air with a sure channel, its button (still only a press plays it); several on air, or one without a sure channel, a
    line that waits for a choice in the list below."""
    day, now = what["dan"], datetime.fromtimestamp(what["sada"], tz)
    hall = hall_state(snap, day)
    if hall == "uzivo":
        return ""
    live = _live(what)
    on = [e for e, st in _today(what.get("danas") or [], day=day, now=now, tz=tz, live=live, hall=hall)
          if st == "uzivo" and e["vrsta"] != "sala"]
    if not on:
        return ""
    if len(on) == 1 and STREAM_NAME.match(live.get(on[0]["id"], "")):
        e, stream = on[0], live[on[0]["id"]]
        name = _full(e, cyr)
        return (f'<a class="play dsk-offer" href="{escape(player_url(stream))}" data-hls="{escape(stream)}" '
                f'data-izbor="{escape(e["id"])}" data-naziv="{name}"><span class="dsk-of-k">{_w("st_uzivo", cyr)}</span>'
                f'<span class="dsk-of-t">{name}</span><span class="dsk-of-p">{_w("watch", cyr)}</span></a>')
    n = _form(len(on), "odbor_live") if all(e["vrsta"] == "odbor" for e in on) else str(len(on))
    return f'<a class="dsk-wait" href="#danas-u-skupstini">{_w("wait", cyr, n)}</a>'


# A date and an hour in a channel's title ("… 02.12.2026. у 09.30 часова"): the chooser names the channel without them.
_WHEN = re.compile(r"\s*\b\d{1,2}\.\s?\d{1,2}\.\s?\d{4}\.?|\s*\b[уu]\s+\d{1,2}[.:]\d{2}(?:\s*(?:часова|časova|h)\b)?", re.I)


def channel_name(title: str) -> str:
    """The broadcaster's title of a channel without its date and hour."""
    return " ".join(_WHEN.sub(" ", title).split()).strip(" ,.-")


def parts(snap: dict, what: dict, *, cyr: bool, site: str, tz: ZoneInfo) -> str:
    """The page's new parts for `snap`, ordered by the styles: `what` is {"dan": the day, "sada": the moment (seconds),
    "danas": the day's events, "dalje": (the next day with any, its events) or None, "uzivo": the ids on air (a set, or
    from_channels' {id: stream}), "video": the hall's YouTube id while it is on air}."""
    day, now = what["dan"], datetime.fromtimestamp(what["sada"], tz)
    hall = hall_state(snap, day)
    live = _live(what)
    tela = what.get("tela") if isinstance(what.get("tela"), dict) else {}
    events = [{**e, "_telo": tela[e["telo"]]} if e.get("vrsta") in ("odbor", "slusanje") and e.get("telo") in tela else e
              for e in what.get("danas") or []]
    today = _today(events, day=day, now=now, tz=tz, live=live, hall=hall, was=set(what.get("bila") or []))
    others = [e for e in events if e.get("vrsta") not in SHOWN]
    later = what.get("dalje")
    later = (later[0], [e for e in later[1] if e.get("vrsta") in SHOWN]) if later else None
    if hall == "uzivo":
        return (jump(today, cyr=cyr)
                + day_list(today, others, cyr=cyr, site=site, top=False, live=live, video=what.get("video") or "", what=what,
                           now=now, tz=tz))
    # with anything on air the player on top offers it or waits for a choice (`screen`): no box of its own above the
    # list, and the one it offers has no button of its own in "Uživo sada" (nothing twice)
    on = [e for e, st in today if st == "uzivo" and e["vrsta"] != "sala"]
    offered = on[0]["id"] if len(on) == 1 and STREAM_NAME.match(live.get(on[0]["id"], "")) else ""
    out = "" if on else top(today, later if later and later[1] else None, now=now, day=day, tz=tz, cyr=cyr, site=site, live=live)
    if _show_recent(snap, what):
        out = _replays(what, cyr=cyr, site=site) + out
    out += day_list(today, others, cyr=cyr, site=site, top=True, live=live, what=what, offered=offered, now=now, tz=tz)
    if snap.get("ranije") and snap.get("dan") and snap.get("danas") and not quiet(snap, what):  # else page.fragment
        out += f'<p class="dsk-sala meta">{hall_last(snap["dan"], cyr)} ↓</p>'
    return out + _offer_now(snap, what, cyr=cyr, tz=tz)


def hall_last(day: str, cyr: bool) -> str:
    """"Sala: poslednji dan sednice, 25. novembar", escaped."""
    d = datetime.fromisoformat(day)
    return _w("hall_last", cyr, f"{d.day}. {MONTHS[d.month - 1]}")


def recent(days: dict, day: str) -> list[tuple[str, dict]]:
    """Three distinct recordings, newest first. Bound stale calendar copies by the actual day."""
    since = (datetime.fromisoformat(day) - timedelta(days=14)).date().isoformat()
    found = []
    seen = set()
    for when in sorted((d for d in days if since <= d < day), reverse=True):
        for ev in sorted(days[when], key=lambda e: e.get("sat") or "", reverse=True):
            url = ev.get("snimak") or ""
            if ev.get("vrsta") != "odbor" or not url.startswith(ARCHIVE) or url in seen:
                continue
            seen.add(url)
            found.append((when, ev))
            if len(found) == 3:
                return found
    return found


def _show_recent(snap: dict, what: dict) -> bool:
    return (snap.get("stanje") == "nema_prenosa" and (snap.get("ranije") or not snap.get("dan"))
            and bool(what.get("prethodni")) and not what.get("uzivo") and not what.get("kanali")
            and not any(e.get("vrsta") in SHOWN for e in what.get("danas") or []))


def _replays(what: dict, *, cyr: bool, site: str) -> str:
    rows = []
    for i, (when, ev) in enumerate(what["prethodni"]):
        body = (what.get("tela") or {}).get(ev.get("telo"))
        if i == 1:
            rows.append(f'</ol><h2>{_w("earlier", cyr)}</h2><ol class="dsk-kt">')
        row = card({**ev, "_telo": body}, "zavrsena", cyr=cyr, site=site, whole="gt",
                   plain="odbor", recorded=when, featured=not i)
        rows.append(row)
    return (f'<section class="replays"><h2>{_w("recent", cyr)}</h2><ol class="dsk-kt">'
            + "".join(rows) + '</ol></section>')


def quiet(snap: dict, what: dict | None) -> bool:
    """A day the hall does not sit and something else is announced for today (a committee, a hearing, a conference):
    the hall's last day steps aside, down to one line that leads to it (2 Dec 2026, the maintainer: "Kada imamo
    najavljen odbor za danas možemo skloniti pregled dana bivše sednice"). A day with the hall in the calendar, or the
    hall's own day shown, stays as it was. On idle days recent recordings also take priority."""
    if not what or snap.get("stanje") != "nema_prenosa" or not snap.get("ranije"):
        return False
    if _show_recent(snap, what):
        return True
    evs = what.get("danas") or []
    return (not any(e.get("vrsta") == "sala" for e in evs)
            and any(e.get("vrsta") in ("odbor", "slusanje", "konferencija") for e in evs))


def _offer_now(snap: dict, what: dict, *, cyr: bool, tz: ZoneInfo) -> str:
    """What the player would offer now (`screen`), in the part, which the page asks for again every few seconds: the
    script puts it in the player while nothing plays there, so the offer follows what goes on and off air without the
    page being opened again. Inside the player's fixed box: nothing on the page moves."""
    return f'<template id="dsk-ponuda">{screen(snap, what, cyr=cyr, tz=tz)}</template>'


def next_day(days: dict[str, list[dict]], day: str) -> tuple[str, list[dict]] | None:
    """The first day after `day` with a sitting, a hearing or a conference in the calendar."""
    for d in sorted(days):
        if d > day and any(e.get("vrsta") in SHOWN for e in days[d]):
            return d, days[d]
    return None
