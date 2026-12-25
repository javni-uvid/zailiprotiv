"""What is on in the Assembly on a day, for the live page (1 Dec 2026, the maintainer: "da li mozemo krenuti da pravimo
lokalnu test verziju?", of the live page with the committees and the press conferences; a local test only, nothing of
it on the site or the live service until he chooses).

One list per day, every event by one rule, in the order of the hour: the calendar's events (kalendar.json), each
committee's sitting joined to its page in the committees' listing (odbori.json) by the day and the body's name, so
that it carries the sitting's number, its page, the convening notice, the recording, the minutes and the bills it names
that are one of ours word for word (odbori.join_bills); a sitting the listing has and the calendar does not, without an
hour. Words as the Assembly writes them (Cyrillic); the live page writes them in either script. Nothing about who
came, who chaired or who spoke (the maintainer, 30 Nov 2026: "nemoj raditi to sa prisustvom").

A committee's short name is the full one without "Одбор за", with a capital first letter, one rule for all twenty;
the list made by the rule is kept in `data/odbori-kratko.json` as a proposal the maintainer approves (`short_names`),
and a name the file lacks takes the rule."""

from __future__ import annotations

import datetime as dt
import json
import re
from pathlib import Path

SHORT_FILE = "odbori-kratko.json"
SUMMARIES = "odbori-sazeci"  # data/<N>/odbori-sazeci/<id>.json: a sitting's summary once it is over (odbor_obrada.py)
LIVE_FILE = "mikrofon-skupstina.json"  # for the live service (live/uzivo/skupstina.py)
# "седница Одбора за …", "седницa Одбора …" (the Assembly writes a Latin "a" now and then), "седница Пододбора …"
_SITTING = re.compile(r"^\s*(?:\S+\s+)?седниц[аa]\s+(.+?)\s*$", re.I)
_GENITIVE = (("Одбора ", "Одбор "), ("Пододбора ", "Пододбор "), ("Анкетног одбора ", "Анкетни одбор "),
             ("Комисије ", "Комисија "))


def body_of(title: str) -> str:
    """The body whose sitting a calendar title names, in the nominative ("седница Одбора за спољне послове" → "Одбор за
    спољне послове"); "" when the title names no body this way."""
    m = _SITTING.match(title.replace("седницa", "седница"))
    if not m:
        return ""
    rest = m.group(1)
    for gen, nom in _GENITIVE:
        if rest.startswith(gen):
            return nom + rest[len(gen):]
    return ""


def short_rule(name: str) -> str:
    """A committee's short name by the one rule: without "Одбор за", the first letter capital ("Одбор за спољне
    послове" → "Спољне послове"). Another body keeps its name."""
    for head in ("Одбор за ", "Odbor za "):
        if name.startswith(head):
            rest = name[len(head):]
            return rest[:1].upper() + rest[1:]
    return name


def short_names(root: Path) -> dict[str, str]:
    """The approved short names (data/odbori-kratko.json: {"odbori": {full name: short name}}), {} without the file."""
    try:
        return dict(json.loads((root / SHORT_FILE).read_text(encoding="utf-8")).get("odbori") or {})
    except (OSError, ValueError):
        return {}


def committees(offices: dict) -> list[str]:
    """The convocation's committees (offices.json, kind "committee"), by name."""
    return sorted({o["body"] for o in offices.get("offices") or [] if o.get("kind") == "committee" and o.get("body")})


def bill_base(title: str) -> str:
    """A bill's page's name from its title: its slug, "predlog-zakona-…" written "zakon-…"."""
    from zailiprotiv.site import slug
    base = slug(title)
    return "zakon-" + base[len("predlog-zakona-"):] if base.startswith("predlog-zakona-") else base


def bill_slugs(bills: dict) -> dict[str, str]:
    """Each bill's page on the site (predlog/<slug>), by its PDF: `bill_base`, and when two bills share one, with the
    file's own name at the Assembly (pages_procedure)."""
    from zailiprotiv.site import slug
    names: dict[str, list[str]] = {}
    for pdf, b in bills.items():
        names.setdefault(bill_base(b["title"]), []).append(pdf)
    return {pdf: base if len(pdfs) == 1 else f"{base}-{slug(pdf.rsplit('/', 1)[-1].removesuffix('.pdf'))}"
            for base, pdfs in names.items() for pdf in pdfs}


def _place(place: str) -> str:
    """The room, the place's last part ("Дом Народне скупштине, Трг Николе Пашића 13, сала 2" → "сала 2")."""
    last = place.rsplit(",", 1)[-1].strip()
    return last if last and last != place.strip() else ""


def _docs(sitting: dict, kind: str) -> str:
    return next((d["url"] for d in sitting.get("documents") or [] if d.get("kind") == kind and d.get("url")), "")


def summaries(data: Path, conv: str) -> dict[str, dict]:
    """The summaries written once a sitting was over (tools/odbor_obrada.py `upisi`), by their id: "odbor-<the
    Assembly's sitting id>" for a committee's sitting, a press conference's own. {} without the folder."""
    out = {}
    for f in sorted((data / conv / SUMMARIES).glob("*.json")) if (data / conv / SUMMARIES).exists() else []:
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except ValueError:
            continue
        if d.get("id") and d.get("recenice"):
            out[d["id"]] = d
    return out


def _summed(row: dict, sid: str, summed: dict[str, dict]) -> None:
    """A row's summary, when one is written (2 Dec 2026, the maintainer: "moze na stranu - nek stoji"): its sentences,
    each with its source (the Assembly's text, "objava", or the automatic transcript, "prepis"); and a link it brought
    that the row lacks (a recording the sitting's page did not list yet)."""
    d = summed.get(f"odbor-{sid}") if sid else None
    d = d or summed.get(row["id"])
    if not d:
        return
    row["sazetak"] = [{"t": x["t"], "izvor": x["izvor"]} for x in d["recenice"]]
    for k, v in (d.get("linkovi") or {}).items():
        if k in ("snimak", "stranica") and v and not row.get(k):
            row[k] = v


def day_events(calendar: dict, sittings: dict, *, short: dict[str, str] | None = None,
               bill_pages: dict[str, str] | None = None, summed: dict[str, dict] | None = None,
               agendas: dict[str, list[str]] | None = None) -> dict[str, list[dict]]:
    """Every day's events, by day, each one shaped for the live page (live/uzivo/odbori.py):
    {"id", "vrsta" (sala, odbor, slusanje, konferencija, ostalo), "sat" ("13:00" or ""), "kada" (the hour as written),
    "naslov" (the calendar's title), "telo" and "kratko" (a committee's name, full and short), "sednica" (its number
    as written: "Прва"), "mesto" (the room), "poziv", "stranica" (the sitting's page at the Assembly), "snimak",
    "youtube", "zapisnik", "izvestaj", "najava" (a conference's notice), "predlozi" ([{"naslov", "adresa"}]: our bill
    pages), "grupe", "sazetak" ([{"t", "izvor"}], once written: `summaries`), "dnevni_red" (the items of its notice as
    written, where read cleanly: pozivi.py)}. A key is left out when empty. `bill_pages`: a bill's file (bill_file) →
    its page's address; `agendas`: a notice's address → its items."""
    agendas = agendas or {}
    short = short or {}
    summed = summed or {}
    bill_pages = bill_pages or {}
    by_body: dict[tuple[str, str], list[dict]] = {}
    for s in sorted(sittings.values(), key=lambda s: int(s.get("id") or 0)):
        for b in s.get("bodies") or []:
            by_body.setdefault((s.get("day", ""), b.get("name", "")), []).append(s)
    used: set[str] = set()
    days: dict[str, list[dict]] = {}
    for key, e in sorted(calendar.items(), key=lambda kv: (kv[1]["day"], kv[1].get("hour") or "99", kv[0])):
        kind = e.get("kind", "ostalo")
        row = {"id": key, "vrsta": kind, "sat": e.get("hour", ""), "kada": e.get("when", ""), "naslov": e.get("title", ""),
               "mesto": _place(e.get("place", ""))}
        if kind == "konferencija":
            row.update(najava=e.get("document", ""), snimak=e.get("recording", ""), youtube=e.get("youtube", ""),
                       grupe=e.get("groups") or [])
        elif kind in ("odbor", "slusanje"):
            row["poziv"] = e.get("document", "")
            body = body_of(e.get("title", ""))
            if body:
                row.update(telo=body, kratko=short.get(body) or short_rule(body))
                s = next((s for s in by_body.get((e["day"], body), []) if s["id"] not in used), None)
                if s:
                    used.add(s["id"])
                    row.update(_sitting(s, bill_pages))
                    _summed(row, s["id"], summed)
        if "sazetak" not in row:
            _summed(row, "", summed)
        else:
            row["dokument"] = e.get("document", "")
        if kind in ("odbor", "slusanje") and agendas.get(row.get("poziv", "")):
            row["dnevni_red"] = agendas[row["poziv"]]
        days.setdefault(e["day"], []).append({k: v for k, v in row.items() if v})
    for s in sittings.values():  # a sitting the calendar did not list: without an hour, after the day's others
        if s["id"] in used or not s.get("day"):
            continue
        body = ((s.get("bodies") or [{}])[0]).get("name", "")
        row = {"id": "odbor-" + s["id"], "vrsta": "odbor", "sat": "", "naslov": s.get("title", ""),
               "telo": body, "kratko": short.get(body) or short_rule(body) if body else "", **_sitting(s, bill_pages)}
        _summed(row, s["id"], summed)
        if agendas.get(row.get("poziv", "")):
            row["dnevni_red"] = agendas[row["poziv"]]
        days.setdefault(s["day"], []).append({k: v for k, v in row.items() if v})
    return days


def _sitting(s: dict, bill_pages: dict[str, str]) -> dict:
    """What a committee's sitting adds from its page: number, page, notice, recording, minutes, report, our bills."""
    bills, seen = [], set()
    for b in s.get("bills") or []:
        if b.get("bill") in bill_pages and b["bill"] not in seen:
            seen.add(b["bill"])
            bills.append({"naslov": b.get("matched", ""), "adresa": bill_pages[b["bill"]]})
    out = {"sednica": s.get("number", ""), "stranica": s.get("url", ""), "snimak": (s.get("recordings") or [""])[0],
           "zapisnik": _docs(s, "zapisnik"), "izvestaj": _docs(s, "izvestaj"), "predlozi": bills}
    if _docs(s, "poziv"):
        out["poziv"] = _docs(s, "poziv")
    return {k: v for k, v in out.items() if v}


def load(data: Path, conv: str, calendar: dict | None = None) -> dict[str, list[dict]]:
    """`day_events` from a convocation's files under data/ (kalendar.json, odbori.json, procedure.json); `calendar`, the
    events as kalendar.json keeps them, in place of the file's (tools/kanali.py, a fresher reading)."""
    def read(name: str) -> dict:
        try:
            return json.loads((data / conv / name).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
    proc = read("procedure.json").get("bills") or {}
    slugs = bill_slugs(proc)
    pages = {b["bill_file"]: f"predlog/{slugs[pdf]}" for pdf, b in proc.items() if b.get("bill_file")}
    if calendar is None:
        calendar = read("kalendar.json").get("events") or {}
    agendas = {u: v["dnevni_red"] for u, v in (read("pozivi.json").get("pozivi") or {}).items() if v.get("dnevni_red")}
    return day_events(calendar, read("odbori.json").get("sittings") or {},
                      short=short_names(data), bill_pages=pages, summed=summaries(data, conv), agendas=agendas)


def bodies(offices_: list[dict], people: dict[str, dict] | None = None, order=None,
           chosen: dict[str, dict] | None = None) -> dict[str, dict]:
    """Each committee's members as the Assembly's page of its composition lists them (offices.json, kind "committee"),
    for the live page's row of a sitting (2 Dec 2026, the maintainer: "ko su clanovi, ko je predsednik"): {full name:
    {"predsednik": {"ime", "adresa", "grupa"}, "zamenik": {…}, "clanovi": [{…}]}}. The chair and the deputy chair only
    where the page names them; "clanovi" the members ("члан"), not the chair, the deputy nor the deputy members, by
    surname in the Latin alphabet (`order`). `people`: offices.mp_key of a name → {"ime" (given name first, as the site
    writes it), "adresa" ("poslanik/<slug>"), "foto" and "lista" (the portrait's file and the electoral list in Latin,
    as mikrofon-poslanici.json has them)}, for an MP whose name only one MP has; another keeps the page's name and no
    address. Membership, never who came to a sitting. A chair and a deputy chair say where from: "izvor"
    "sastav" (the page of the composition) with "dan" (since when it lists them), or "obavestenje" (the Assembly's notice
    of the sitting that elected them, `chosen`: {committee: {"dan", role: a row of its members}}, offices.elected) where
    the page names no one yet; the page comes first, and one elected is no longer among the members."""
    from zailiprotiv import offices
    people = people or {}
    out: dict[str, dict] = {}

    def person(o: dict) -> dict:
        p = people.get(offices.mp_key(o["name"]))
        row = {k: p[k] for k in ("ime", "adresa", "foto", "lista") if p.get(k)} if p else {"ime": _given_first_cyr(o["name"])}
        if o.get("group"):
            row["grupa"] = o["group"]
        return row
    chosen = chosen or {}
    for o in offices_:
        if o.get("kind") != "committee" or not o.get("body"):
            continue
        body = out.setdefault(o["body"], {"clanovi": []})
        role = o.get("role", "")
        if role in ("председник", "заменик председника"):
            body["predsednik" if role == "председник" else "zamenik"] = {**person(o), "izvor": "sastav",
                                                                           **({"dan": o["since"]} if o.get("since") else {})}
        elif role == "члан":
            body["clanovi"].append((o["name"], person(o)))
    for name, said in chosen.items():
        body = out.get(name)
        if not body:
            continue
        for role, key in (("председник", "predsednik"), ("заменик председника", "zamenik")):
            row = said.get(role)
            if row and key not in body:
                body[key] = {**person(row), "izvor": "obavestenje", **({"dan": said["dan"]} if said.get("dan") else {})}
                body["clanovi"] = [(n, p) for n, p in body["clanovi"] if offices.mp_key(n) != offices.mp_key(row["name"])]
    for body in out.values():
        body["clanovi"] = [p for _, p in sorted(body["clanovi"], key=lambda np: (order or _plain_order)(np[0]))]
    return out


def _given_first_cyr(name: str) -> str:
    """"ВАЛЕНТИК САРА" → "Сара Валентик": the page's name, surname first in capitals, as a sentence says it."""
    words = [w if not w.isupper() else "-".join(p.capitalize() for p in w.split("-")) for w in name.split()]
    return " ".join(words[-1:] + words[:-1])


def _plain_order(name: str):
    from zailiprotiv.translit import latin
    return latin(name).lower()


def publish(data: Path, conv: str, today: dt.date, before: int = 14, after: int = 14,
            people: dict[str, dict] | None = None, order=None) -> dict:
    """mikrofon-skupstina.json, what the live service shows beside the hall (2 Dec 2026, the maintainer: "Napravi za sutra
    sve te promene"): the newest convocation's events from `before` days ago to `after` days on, by day; and once, the
    committees' members (`bodies`, "tela"), each event naming its committee by "telo"."""
    lo, hi = (today - dt.timedelta(days=before)).isoformat(), (today + dt.timedelta(days=after)).isoformat()
    days = load(data, conv)
    offices_ = _read(data / conv / "offices.json").get("offices") or []
    sittings = _read(data / conv / "odbori.json").get("sittings") or {}
    return {"saziv": conv, "dani": {d: evs for d, evs in sorted(days.items()) if lo <= d <= hi},
            "tela": bodies(offices_, people, order, chosen(sittings, offices_))}


def _read(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def chosen(sittings: dict, offices_: list[dict]) -> dict[str, dict]:
    """Who each committee's latest notice that says so names elected chair and deputy chair (odbori.json "izabran", the
    notice's words), each joined to one member of that committee (offices.elected): {committee: {"dan", role: row}}."""
    from zailiprotiv import offices
    out: dict[str, dict] = {}
    for s in sorted(sittings.values(), key=lambda s: (s.get("day", ""), int(s.get("id") or 0))):
        if not s.get("izabran") or len(s.get("bodies") or []) != 1:
            continue
        body = s["bodies"][0].get("name", "")
        rows = [o for o in offices_ if o.get("kind") == "committee" and o.get("body") == body]
        got = offices.elected(s["izabran"], rows)
        if got:
            out[body] = {**out.get(body, {}), **got, "dan": s.get("day", "")}
    return out
