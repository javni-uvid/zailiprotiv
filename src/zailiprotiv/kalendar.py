"""The Assembly's calendar of events, as data (30 Nov 2026, the maintainer of press conferences: "Obavezno, ovo nam je
bitno i za glavna zasedanja parlamentarna koja sad obrađujemo"). Nothing on the site reads it yet.

The calendar's page shows one day, but the script behind it asks `/php/calendar/calendar_ajax.php?display=list&
startDate=YYYY-MM-DD&endDate=YYYY-MM-DD` for any span, past or to come, in one answer: each day ("понедељак, 30.
новембар", no year), then its events, each its hour as written ("10.30 -", or "30 минута након завршетка Прве седнице
…"), its title with the place in brackets ("конференција за новинаре Посланичке групе „Студентска листа“ (Дом Народне
скупштине, Трг Николе Пашића 13, централни хол)"), and a link to the notice or the convening document where there
is one. Every event is kept by one rule, in the order of the day and the hour; its kind is read from its title alone:
a press conference, a committee's sitting, a plenary sitting, a public hearing, or anything else.

For a press conference the title is kept as written, and a group that holds it is named only when one of the
convocation's groups' names stands in the title word for word; an MP's name stands there in the genitive
("народног посланика Срђана Миливојевића"), which is never the list's name, so no MP is named by us. Its recording is
the broadcaster's archive file whose title is the same as the calendar's, on the same day (`nsrsArhiva<N>K.htm`), and
the Assembly's YouTube video whose title is the same (the channel's feed: its last 15); one that two fit is tied to
neither. No summary, no transcript, no model."""

from __future__ import annotations

import datetime as dt
import hashlib
import html as htmllib
import re
import urllib.request

from zailiprotiv import skupstina
from zailiprotiv.config import BASE
from zailiprotiv.translit import latin

AJAX = BASE + "/php/calendar/calendar_ajax.php"
VIDEONET = "https://www.videonet.co.rs/"
YOUTUBE_FEED = "https://www.youtube.com/feeds/videos.xml?channel_id=UCghngrfQwzJ4aaPZ-UgNIZQ"
# The broadcaster's and YouTube's pages are read as a browser reads them, saying nothing of the project.
GENERIC_AGENT = "Mozilla/5.0 (X11; Linux x86_64; rv:128.0) Gecko/20100101 Firefox/128.0"


def url(start: str, end: str) -> str:
    return f"{AJAX}?display=list&startDate={start}&endDate={end}&cats1=0&title1=Сви догађаји"


# A plenary sitting of the Assembly, as the calendar writes one (2 Dec 2026): the title begins with the sitting itself,
# its continuation or its day for voting ("наставак Прве седнице …", "Девето ванредно заседање …", "Дан за гласање о …
# дневног реда Друге седнице …"), the sitting named by ordinals and kinds only. "Sednic" alone stood in "потпредседнице"
# and "председнице", so every meeting of the Speaker or a Deputy Speaker was a sitting in the hall.
_ORD = (r"(?:\w*(?:prv|drug|treć|četvrt|pet|šest|sedm|osm|devet|deset|naest)\w*"
        r"|posebn\w*|vanredn\w*|redovn\w*|konstitutivn\w*|svečan\w*)")
_SALA = re.compile(rf"(?:nastavak\s+|dan za glasanje\b[^()]*?\bdnevnog reda\s+)?(?:{_ORD}\s+){{0,2}}"
                   r"(?:sednic|zasedanj)\w*\b[^()]*\bnarodne skupštine\b")


def kind(title: str) -> str:
    t = latin(title).lower()
    if "konferencij" in t and "novinar" in t:
        return "konferencija"
    if "javno slušanje" in t or "javnog slušanja" in t:
        return "slusanje"
    if re.search(r"sednic|zasedanj", t) and re.search(r"odbor|komisij|radn\w* grup", t):
        return "odbor"
    if _SALA.match(t) and skupstina.plenary(title):
        return "sala"
    return "ostalo"


def _clean(s: str) -> str:
    return " ".join(htmllib.unescape(re.sub(r"<[^>]+>", " ", s)).split())


def _day(text: str, start: dt.date) -> str:
    """"понедељак, 30. новембар" in a span that begins on start → "2026-11-30" (the span's year, or the next for a
    month before the span's first)."""
    m = re.search(r"(\d{1,2})\.\s*([^\W\d]+)", text)
    if not m:
        return ""
    from zailiprotiv.skupstina import _month
    month = _month(m.group(2))  # by the whole word: "јул" is no "јун"
    if not month:
        return ""
    year = start.year + (1 if month < start.month else 0)
    try:
        return dt.date(year, month, int(m.group(1))).isoformat()
    except ValueError:  # a day the calendar has not
        return ""


def _hour(when: str) -> str:
    m = re.match(r"\s*(\d{1,2})[.:](\d{2})\b", when)
    return f"{int(m.group(1)):02d}:{m.group(2)}" if m else ""


def parse(page: str, start: str) -> list[dict]:
    """The events of a calendar answer for a span beginning on start, in its order."""
    first = dt.date.fromisoformat(start)
    out, day = [], ""
    for m in re.finditer(r'<li class="([^"]*)">(.*?)</li>', page, re.S):
        cls, body = m.group(1), m.group(2)
        if "date" in cls.split():
            day = _day(_clean(body), first)
            continue
        if not day:  # the tabs above the list
            continue
        a = re.search(r'<a href="([^"]+)"[^>]*title="([^"]*)"', body)
        if a:
            when = _clean(body[:a.start()])
            whole = _clean(a.group(2))
            document = BASE + htmllib.unescape(a.group(1)) if a.group(1).startswith("/") else htmllib.unescape(a.group(1))
        else:
            text = _clean(body)
            mm = re.match(r"(\d{1,2}[.:]\d{2})\s*-\s*(.*)", text)
            when, whole = (mm.group(1), mm.group(2)) if mm else ("", text)
            document = ""
        when = when.rstrip(" -").strip()
        p = re.match(r"(.*)\s+\(([^()]*)\)\s*$", whole)
        title, place = (p.group(1), p.group(2)) if p else (whole, "")
        if not title:
            continue
        out.append({"day": day, "when": when, "hour": _hour(when), "title": title, "place": place,
                    "document": document, "kind": kind(title)})
    return out


def key(e: dict) -> str:
    """An event's key: its day and a short fingerprint of its hour as written and its title."""
    return e["day"] + "-" + hashlib.sha256(f"{e['when']}|{e['title']}".encode("utf-8")).hexdigest()[:10]


def groups_named(title: str, groups: list[str]) -> list[str]:
    """The groups whose name stands in a title word for word (quotes and case as the list has them, in either script)."""
    t = latin(title).lower()
    return sorted({g for g in groups if g and latin(g).lower() in t})


def _norm(title: str) -> str:
    t = latin(htmllib.unescape(title)).lower()
    t = re.sub(r"\(?\b\d{1,2}\s*\.\s*\d{1,2}\s*\.\s*\d{4}\s*\.?\)?", " ", t)  # the archive's and YouTube's date
    t = re.sub(r"\((?:i|ii|iii|iv|v|vi)\)", " ", t)  # a part's number
    return " ".join(re.sub(r"[^\w„“\"]+", " ", t).split())


def archive_files(page: str) -> list[tuple[str, str, str]]:
    """The broadcaster's archive page of press conferences (or any of its lists): (day, title, MP4 address)."""
    out = []
    for m in re.finditer(r"(.*?)\(\s*<a[^>]+href=\"([^\"]+\.mp4)\"", page, re.S):
        text = re.split(r"[)>]", _clean(m.group(1).rsplit("<br", 1)[-1]))[-1].strip()
        d = re.search(r"(\d{1,2})\s*\.\s*(\d{1,2})\s*\.\s*(\d{4})", text)
        if d:
            out.append((f"{d.group(3)}-{int(d.group(2)):02d}-{int(d.group(1)):02d}", text, m.group(2)))
    return out


def committee_pages(page: str) -> dict[str, str]:
    """The broadcaster's archive of a convocation's committees (`nsrsArhiva<N>O.htm`): each committee's full name, as
    the page writes it, and the address of its own page (2 Dec 2026)."""
    out = {}
    for href, text in re.findall(r'<a href="([^"]*nsrsArhiva\d+O-[^"]+\.htm)"[^>]*>(.*?)</a>', page, re.S):
        name = _clean(text)
        if name:
            out[name] = htmllib.unescape(href)
    return out


def committee_files(page: str) -> list[tuple[str, str, str]]:
    """A committee's page in the broadcaster's archive: (the sitting's number as written, "01"; day; MP4 address), one
    per line "01.  02.12.2026. (MP4 … / MPEG …)"."""
    out = []
    for m in re.finditer(r"(\d{1,3})\.\s+(\d{1,2})\.(\d{1,2})\.(\d{4})\.?\s*\(\s*<a[^>]+href=\"([^\"]+\.mp4)\"",
                         htmllib.unescape(page).replace("\xa0", " ")):
        out.append((m.group(1), f"{m.group(4)}-{int(m.group(3)):02d}-{int(m.group(2)):02d}", m.group(5)))
    return out


def _same_body(a: str, b: str) -> bool:
    return " ".join(latin(a).lower().split()) == " ".join(latin(b).lower().split())


def committee_recording(pages: dict[str, str], body: str, fetch) -> list[tuple[str, str, str]]:
    """The files of a committee's page in the archive, its page found by the committee's full name word for word
    (`committee_pages`); `fetch(address) -> str`. [] where the archive has no page of that name."""
    page = next((u for name, u in pages.items() if _same_body(name, body)), "")
    return committee_files(fetch(page)) if page else []


def committee_file(files: list[tuple[str, str, str]], day: str, hour: str, hours: list[str]) -> str:
    """The one archive file of a committee's sitting on `day` at `hour` ("09:30"), `hours` all that committee's sittings
    that day by the calendar: with one sitting, the day's one file; with more, the one file whose name has the hour
    the sitting began ("odbor2026120209" for 9.30). Where it is not sure, ""."""
    that_day = sorted({f for _, d, f in files if d == day})
    if len(hours) <= 1:
        return that_day[0] if len(that_day) == 1 else ""
    if not hour or hours.count(hour) > 1:
        return ""
    stamp = day.replace("-", "") + hour[:2]
    named = [f for f in that_day if re.search(rf"{stamp}[a-z]?\.mp4$", f)]
    return named[0] if len(named) == 1 else ""


def feed_videos(xml: str) -> list[tuple[str, str]]:
    """The channel's feed: (title, video id)."""
    return [(htmllib.unescape(t), v) for v, t in
            re.findall(r"<yt:videoId>([\w-]{11})</yt:videoId>.*?<title>([^<]*)</title>", xml, re.S)]


def tie(event: dict, files: list[tuple[str, str, str]], videos: list[tuple[str, str]]) -> dict:
    """The recording and the YouTube video of an event, where exactly one has its title (and, for a file, its day)."""
    n = _norm(event["title"])
    # the archive's line may carry what stands before it on the page: its title ends with the calendar's
    mp4 = [f for d, t, f in files if d == event["day"] and n and (_norm(t) == n or _norm(t).endswith(" " + n))]
    yt = [v for t, v in videos if _norm(t) == n and event["day"].replace("-", "") in _yt_day(t)]
    out = {}
    if len(set(mp4)) == 1:
        out["recording"] = mp4[0]
    if len(set(yt)) == 1:
        out["youtube"] = yt[0]
    return out


def _yt_day(title: str) -> str:
    d = re.search(r"(\d{1,2})\s*\.\s*(\d{1,2})\s*\.\s*(\d{4})", title)
    return f"{d.group(3)}{int(d.group(2)):02d}{int(d.group(1)):02d}" if d else ""


def fetch_generic(address: str, timeout: float = 30) -> bytes:
    """A page of the broadcaster or YouTube, asked as a browser asks; a second after the last such request."""
    import time
    time.sleep(1)
    req = urllib.request.Request(address, headers={"User-Agent": GENERIC_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()
