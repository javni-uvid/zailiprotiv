"""The committees' sittings, as the Assembly lists them (30 Nov 2026, the maintainer: "napravi … bilo koji posao koji nam
postavlja temelj (informacije, belezenje itd) ali nista na interfejsu"). Nothing on the site reads them yet.

Each sitting of a committee (or of a subcommittee, a working group, an inquiry committee) has a Cyrillic page of the
same shape as a plenary sitting's ("….54125.43.html"): its day, its title ("59. седница Одбора за финансије …"), the
press service's text about it, "Одбори везани за ову активност" naming the body or bodies, the recording from the
broadcaster's archive (a <video> of `arhiva.videonet.co.rs/…mp4`) and "Повезана документа": the convening notice
(`saziv_odbori`), and where the Assembly attached them, the report (`izvestaj_odbori`), the minutes (`zapisnik_odbori`)
and other documents. The current convocation's are listed on one page (`.82.html`), an earlier one's on its archive
of activities ("радна-тела", `?offset=N`, newest first). The Eleventh's to the Thirteenth's archives are known only in
Latin ("radna-tela", 2 Dec 2026): a sitting there links its Latin page ("….48276.941.html"), whose Cyrillic twin has
the next lower number ("….48275.43.html"), as with the plenary sittings (skupstina.archive_sittings). The twin is read
when its title is the listed one; otherwise the Latin page itself. Either way the sitting is kept under the twin's
number, so a run finds it known.

What is kept of a sitting (`data/<N>/odbori.json`): the Assembly's id and page, the day, the title and the sitting's
number as written, the bodies as the page names them, the documents (kind, the Assembly's name of the file, address)
and the recordings, as links. Of the text only the bills it names: the titles of bills as written ("named"), and
those that are one of our bills word for word ("bills", with the string matched). Who chaired, who came or who was
absent is not taken (the maintainer, 30 Nov 2026: "nemoj raditi to sa prisustvom"), nor is the text itself."""

from __future__ import annotations

import re
import urllib.parse
from collections.abc import Callable
from html import unescape

from zailiprotiv.config import BASE
from zailiprotiv.skupstina import _month, fetch, links
from zailiprotiv.translit import latin

# Where each convocation's committee sittings are listed: the current one's page, or its archive of activities.
LISTINGS = {
    "15": BASE + "/активности/народна-скупштина/радна-тела/одбори,-пододбори,-радне-групе.82.html",
    "14": BASE + "/активности/народна-скупштина/архива-активности/сазив-од-6-фебруара-2024/радна-тела.5209.html",
    # Latin only (see the module's words); read for how long a committee waited for its second sitting (2 Dec 2026, the
    # maintainer: "obradi ranije sazive"). Nothing on the site reads them.
    "13": BASE + "/aktivnosti/narodna-skupstina/arhiva-aktivnosti/saziv-od-1-avgusta-2022/radna-tela.4923.html",
    "12": BASE + "/aktivnosti/narodna-skupstina/arhiva-aktivnosti/saziv-od-3-avgusta-2020-godine/radna-tela.4622.html",
    "11": BASE + "/aktivnosti/narodna-skupstina/arhiva-aktivnosti/saziv-od-3-juna-2016/radna-tela.4186.html",
}
# The listings in Latin: read whole in every run (a run may stop at --most, so what is known says nothing of what is
# listed further on), each sitting checked against its Cyrillic twin's title.
LATIN_LISTINGS = frozenset({"11", "12", "13"})

# A sitting of a working body: "седница" and the body ("Одбора", "Пододбора", "Комисије", "радне групе",
# "Анкетног одбора"); the listings also carry the bodies' other news (visits, meetings, public hearings).
_BODY = re.compile(r"odbor|komisij|radn\w* grup", re.I)
_PAGE_ID = re.compile(r"\.(\d+)\.43\.html$")
_LATIN_ID = re.compile(r"\.(\d+)\.941\.html$")
# A document's kind by the folder the Assembly keeps it in.
KINDS = (("saziv_odbori", "poziv"), ("izvestaj_odbori", "izvestaj"), ("zapisnik_odbori", "zapisnik"))
# Where a bill's title, as the text names it, ends.
_ENDS = (",", ";", ".", ":", ")", " koji", " koju", " koje", " kojim", " podnet", " u načelu", " u pojedinostima",
         " na koji", " na koje")
# Where a named title ends in running text: at "koji …", a semicolon, a colon or a full stop, not at a comma or a
# bracket, which titles hold ("…za 2026. godinu, sa Predlogom …", "(Faza 1)"); the join finds a title inside what
# is named. A full stop after a number ("za 2026. godinu") or an abbreviation ("br. 2", "tzv.", "čl.") is no end.
_STOP = re.compile(r"[;:]|(?<!\d)(?<!\bbr)(?<!\btzv)(?<!\bčl)(?<!\bst)\.(?!\s*\d)"
                   r"|\s(?:koj[aiueo]m?|podnet|u načelu|u pojedinostima|na koj[ie])\b")
# Dashes and quotation marks the Assembly writes in more than one way, made one for comparing (each one character).
_SAME = str.maketrans({"–": "-", "—": "-", "„": '"', "“": '"', "”": '"', "«": '"', "»": '"'})


def is_sitting(title: str) -> bool:
    t = latin(title).lower()
    return "sednic" in t and bool(_BODY.search(t))


def page_id(url: str) -> str:
    """The number a sitting is kept under: its Cyrillic page's, or for a Latin page its Cyrillic twin's (one lower)."""
    path = urllib.parse.unquote(urllib.parse.urlsplit(url).path)
    m = _PAGE_ID.search(path)
    if m:
        return m.group(1)
    m = _LATIN_ID.search(path)
    return str(int(m.group(1)) - 1) if m else ""


def twin(url: str) -> str:
    """A Latin sitting page's Cyrillic twin ("….48276.941.html" → ".../sednica.48275.43.html"); a Cyrillic page as it
    is. The site goes by the number, not the words before it."""
    m = _LATIN_ID.search(urllib.parse.unquote(urllib.parse.urlsplit(url).path))
    return f"{BASE}/sednica.{int(m.group(1)) - 1}.43.html" if m else url


def latin_page(sid: str) -> str:
    """The Latin page of the sitting kept under `sid` (its Cyrillic twin's number)."""
    return f"{BASE}/sednica.{int(sid) + 1}.941.html"


def same_title(a: str, b: str) -> bool:
    """Two titles of a sitting as one, in Latin, letter case, spaces and dashes aside."""
    def norm(s: str) -> str:
        return " ".join(latin(s).lower().translate(_SAME).replace("-", " ").split())
    return norm(a) == norm(b)


def listed(listing: str, get: Callable[[str], bytes] = fetch, known: set[str] | frozenset = frozenset()) -> list[tuple[str, str]]:
    """The committee sittings a listing links to, (address, title), newest first, once each; a Latin page's address as
    its Cyrillic twin's (twin). Its pages (?offset=N) are followed in order until one brings nothing that is not
    already known."""
    out, seen, pages, todo = [], set(), set(), [listing]
    while todo:
        page = todo.pop(0)
        if page in pages:
            continue
        pages.add(page)
        found, more = [], []
        for url, text in links(get(page).decode("utf-8", "replace"), page):
            if "offset=" in url and url.split("?")[0] == listing.split("?")[0]:
                more.append(url)
            sid = page_id(url)
            if sid and is_sitting(text) and sid not in seen:
                seen.add(sid)
                found.append((twin(url), " ".join(text.split())))
        out += found
        if any(page_id(u) not in known for u, _ in found):
            todo += sorted((u for u in more if u not in pages), key=lambda u: int(re.search(r"offset=(\d+)", u).group(1)))
    return out


def _day(text: str) -> str:
    """"Четвртак, 3. септембар 2026." → "2026-09-03"; "" when it is none."""
    m = re.search(r"(\d{1,2})\.\s*([^\W\d]+)\s+(\d{4})", text)
    if not m:
        return ""
    # the month by its whole word, as written or after a day ("септембра"): "јул" is no "јун" (30 Nov 2026: a match
    # by the first letters had read every July's sitting as June's, and 51578's "31. јул 2025." as no day)
    month = _month(m.group(2))
    if not month:
        return ""
    import datetime
    try:  # a day the calendar has not is no day
        return datetime.date(int(m.group(3)), month, int(m.group(1))).isoformat()
    except ValueError:
        return ""


def _text(html: str) -> str:
    return " ".join(unescape(re.sub(r"<[^>]+>", " ", html)).split())


def number(title: str) -> str:
    """The sitting's number as its title writes it: "59.", "Прва", "15, 16. и 17.", "Прва заједничка"."""
    m = re.match(r"\s*(.*?)\s+(?:седниц|sednic)", title, re.I)
    return m.group(1).strip() if m else ""


def named(text: str) -> list[str]:
    """The bills a text names, as it writes them, in Latin: from "Predlog(a) zakona" to where the title ends."""
    t = latin(text)
    out = []
    for m in re.finditer(r"\bPredlog\w{0,2}\s+zakona\b", t, re.I):
        rest = t[m.start():m.start() + 400]
        stop = _STOP.search(rest, len(m.group(0)))
        name = rest[:stop.start() if stop else len(rest)].strip().rstrip(",").strip()
        if re.match(r"Predlog\w{0,2}\s+zakona\s+(?:o|za)\s", name, re.I) and name not in out:
            out.append(name)
    return out


def join_bills(text: str, bills: dict, day: str = "") -> list[dict]:
    """Our bills the text (the sitting's "named", joined by "; ") names word for word: {bill_file: its title, "Predlog
    zakona o …", or {"title", "submitted", "passed"}} → [{"bill", "matched"}]. The title after "Predlog" must stand in the
    text after "Predlog", "Predloga", "Predlogu" … (dashes and quotation marks compared as one) and end where a title
    ends there (_ENDS, or the text's end). At one place the longest title wins. A title several of our bills share joins
    the one that was in procedure on the sitting's day (submitted by then, not yet passed), when that is one; else
    none."""
    t = latin(text)
    low = t.lower().translate(_SAME)
    by_title: dict[str, list[str]] = {}
    about: dict[str, dict] = {}
    for bill, row in bills.items():
        row = row if isinstance(row, dict) else {"title": row}
        about[bill] = row
        by_title.setdefault(" ".join(row.get("title", "").split()).lower().translate(_SAME), []).append(bill)
    hits = []
    for title, which in by_title.items():
        if not title.startswith("predlog "):
            continue
        tail = title[len("predlog "):]
        for m in re.finditer(r"\bpredlog\w{0,2}\s+" + re.escape(tail), low):
            after = low[m.end():]
            if after and not any(after.startswith(e) for e in _ENDS):
                continue
            hits.append((m.start(), m.end(), which))
    out, taken = [], []
    for start, end, which in sorted(hits, key=lambda h: (h[0], -(h[1] - h[0]))):
        if any(s <= start < e for s, e in taken):
            continue
        taken.append((start, end))
        if len(which) > 1 and day:
            which = [b for b in which if (about[b].get("submitted") or "9999") <= day
                     and (about[b].get("passed") or "9999") >= day]
        if len(which) == 1:
            out.append({"bill": which[0], "matched": t[start:end]})
    return out


def read(html: str, url: str, bills: dict | None = None) -> dict:
    """What is kept of one sitting's page (see the module's words)."""
    block = html[html.find('<div class="block">'):] if '<div class="block">' in html else html
    end = block.find("<!-- /block -->")
    body = block[:end] if end > 0 else block
    posted = re.search(r'<p class="posted">(.*?)</p>', body, re.S)
    h2 = re.search(r"<h2>(.*?)</h2>", body, re.S)
    title = _text(h2.group(1)) if h2 else ""
    rel = body.find("Одбори везани за ову активност")
    if rel < 0:
        rel = body.find("Odbori vezani za ovu aktivnost")  # a Latin page (11th–13th convocations)
    text_part = body[:rel] if rel > 0 else body
    bodies = []
    if rel > 0:
        for href, name in re.findall(r'<a href="([^"]+)"[^>]*>(.*?)</a>', body[rel:body.find("</ul>", rel)], re.S):
            bodies.append({"name": _text(name), "page": urllib.parse.urljoin(BASE, unescape(href))})
    recordings = []
    for src in re.findall(r'<source[^>]+src="([^"]+\.mp4)"', body):
        if src not in recordings:
            recordings.append(src)
    docs = []
    r0 = html.find('<div class="related_docs">')
    if r0 > 0:
        r1 = html.find("<!-- /related_news -->", r0)
        for href, label in re.findall(r'<a href="([^"]+)"[^>]*>(.*?)</a>', html[r0:r1 if r1 > 0 else len(html)], re.S):
            u = urllib.parse.urljoin(BASE, unescape(href))
            kind = next((k for folder, k in KINDS if f"/{folder}/" in urllib.parse.unquote(u)), "dokument")
            docs.append({"kind": kind, "name": _text(label), "url": u})
    found = named(_text(text_part))
    day = _day(_text(posted.group(1))) if posted else ""
    from zailiprotiv.offices import elected_names
    out = {"id": page_id(url), "url": url, "day": day, "title": title,
           "number": number(title), "bodies": bodies, "documents": docs, "recordings": recordings, "named": found,
           "bills": join_bills("; ".join(found), bills or {}, day)}
    chosen = elected_names(_text(text_part))  # who the notice says was elected chair and deputy, as written (2 Dec 2026)
    if chosen:
        out["izabran"] = chosen
    return out


def bills_of(data_dir) -> dict[str, dict]:
    """Our bills of a convocation, bill_file → {"title" ("Predlog zakona o …"), "submitted", "passed"}: the laws passed
    and those in procedure."""
    import json
    from pathlib import Path
    out = {}
    root = Path(data_dir)
    for name, key in (("laws.json", "laws"), ("procedure.json", "bills")):
        p = root / name
        if not p.exists():
            continue
        for row in (json.loads(p.read_text(encoding="utf-8")).get(key) or {}).values():
            title = row.get("bill_title") or row.get("title") or ""
            if row.get("bill_file") and title.lower().startswith("predlog"):
                out.setdefault(row["bill_file"], {"title": title, "submitted": row.get("submitted") or "",
                                                  "passed": row.get("passed") or ""})
    return out
