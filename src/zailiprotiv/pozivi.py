"""The agenda of a committee's sitting, word for word from the notice that convenes it (2 Dec 2026, the maintainer of
the live page's rows: "mozda pod time da se rasiri info o sednici cak i pre nego sto pocne mozemo staviti na primer ko
su clanovi, ko je predsednik ako znamo koja je tema itd").

The notice ("САЗИВАМ … За ову седницу одређен је следећи Дневни ред: 1. …; 2. ….") is a PDF, now and then a DOCX,
linked from the Assembly's calendar and from the sitting's page (kalendar.json, odbori.json). Most of the Fifteenth's
first ones are scans. Read once each, on GitHub's runner, into data/<N>/pozivi.json: {address: {"procitan" (when),
"izvor" ("tekst": the file's own text; "ocr": two readings of the scan, at two resolutions, that agree on every
item), "dnevni_red": [the items as written]} or {"procitan", "nije": why not}}. The items are the Assembly's own
words: kept as written, each with its number taken off, never retold. Where the reading is not sure (no "Дневни ред",
numbers not 1, 2, 3 …, an item not ending as an item ends, a character no notice writes, two readings of a scan that
differ), there is no agenda at all."""

from __future__ import annotations

import datetime as dt
import html
import io
import re
import subprocess
import tempfile
import urllib.parse
import zipfile
from pathlib import Path

FILE = "pozivi.json"
_HEAD = re.compile(r"Д\s*н\s*е\s*в\s*н\s*и\s*р\s*е\s*д\s*:?")
_ITEM = re.compile(r"^\s*(\d{1,2})\s*[.)]\s*([^\d\s.].*)$")  # "1. Разматрање …", "1.Разматрање …"; never a date
_DASH = re.compile(r"^\s*[-–—]\s+(\S.*)$")  # "- Усвајање записника 15. седнице Одбора," before the numbered items
_END = re.compile(r"^\s*(Седница\b|Молим|Моле\s+се|Позивају\s+се|Чланови\s+Одбора|ПРЕДСЕДНИК|ЗАМЕНИК\s+ПРЕДСЕДНИКА)",
                  re.I)
_PLACE = re.compile(r"у\s+сали\b|Трг\s+Николе|Дому\s+Народне\s+скупштине", re.I)  # where it sits: no item says it
# The characters an item read by OCR may have: Cyrillic, digits, the Assembly's punctuation; a Latin letter or a stray
# mark there is where the reading went wrong more often than where a notice wrote it. A file's own text is as written.
_CLEAN = re.compile(r"^[А-Яа-яЂЈЉЊЋЏђјљњћџ0-9\s.,;:„“”\"'()\-–—/№%]+$")


def agenda(text: str, ocr: bool = False, wrapped: bool = True) -> list[str] | None:
    """The items after "Дневни ред", their numbers (or a leading dash) taken off; one item with no number where the
    agenda has only it. `wrapped`: an item's text may go on over lines (a PDF's); a DOCX's item is one paragraph, and
    a paragraph that is no item ends the list (an item after it: not sure). None where not sure: no heading, numbers
    not 1, 2, 3 …, words before the first item that are none, an item that says where the sitting is, a wrapped item
    not ending as an item ends, and from OCR a character no notice writes."""
    m = _HEAD.search(text)
    if not m:
        return None
    items: list[str] = []
    numbered = 0
    loose: list[str] = []  # lines with neither number nor dash, before any item
    ended = False
    for line in text[m.end():].splitlines():
        if _END.match(line):
            break
        if not line.strip():
            continue
        it, dash = _ITEM.match(line), _DASH.match(line)
        if (it or dash) and ended:
            return None
        if it:
            if loose or int(it.group(1)) != numbered + 1:
                return None
            numbered += 1
            items.append(it.group(2).strip())
        elif dash and not numbered:
            if loose:
                return None
            items.append(dash.group(1).strip())
        elif items:
            if wrapped:
                items[-1] += " " + line.strip()
            else:
                ended = True
        else:
            loose.append(line.strip())
    if loose:  # an agenda of one item, unnumbered: one paragraph and nothing else
        if items or len(loose) != 1:
            return None
        items = loose
    items = [" ".join(i.split()) for i in items]
    if not items or any(_PLACE.search(i) for i in items):
        return None
    if wrapped and not all(i.endswith((";", ".", ",", ":")) for i in items):
        return None
    if ocr and (not all(_CLEAN.match(i) for i in items) or not items[-1].endswith(".")):
        return None
    return items


def docx_text(body: bytes) -> str:
    """A DOCX's paragraphs, one a line; a paragraph of a numbered list gets its number as Word shows it ("3. "),
    counted in its list (one level: an agenda's)."""
    with zipfile.ZipFile(io.BytesIO(body)) as z:
        xml = z.read("word/document.xml").decode("utf-8", "replace")
    counts: dict[str, int] = {}
    lines = []
    for p in re.findall(r"<w:p[ >].*?</w:p>", xml, re.S):
        text = html.unescape("".join(re.findall(r"<w:t(?:\s[^>]*)?>([^<]*)</w:t>", p)))
        num = re.search(r'<w:numPr>.*?<w:numId w:val="(\d+)"', p, re.S)
        if num and num.group(1) != "0" and text.strip():
            counts[num.group(1)] = counts.get(num.group(1), 0) + 1
            text = f"{counts[num.group(1)]}. {text.strip()}"
        lines.append(text)
    return "\n".join(lines)


def _ocr(pdf: Path, dpi: int, psm: str) -> str:
    out = []
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["pdftoppm", "-r", str(dpi), "-gray", "-l", "2", "-png", str(pdf), f"{d}/p"], check=True,
                       capture_output=True)
        for page in sorted(Path(d).glob("p*.png")):
            got = subprocess.run(["tesseract", str(page), "-", "-l", "srp", "--psm", psm], capture_output=True, text=True)
            out.append(got.stdout if got.returncode == 0 else "")
    return "\n".join(out)


def read(body: bytes, name: str, ocr=None) -> dict:
    """A notice's agenda: {"izvor", "dnevni_red"} or {"nije": why}."""
    from zailiprotiv import bills
    if body[:2] == b"PK":
        got = agenda(docx_text(body), wrapped=False)
        return {"izvor": "tekst", "dnevni_red": got} if got else {"nije": "dnevni red nije pročitan čisto"}
    if body[:4] != b"%PDF":
        return {"nije": f"nije PDF ni DOCX ({Path(name).suffix})"}
    with tempfile.TemporaryDirectory() as d:
        pdf = Path(d) / "poziv.pdf"
        pdf.write_bytes(body)
        text = bills.text_of(pdf)
        if len("".join(text.split())) >= 200:
            got = agenda(text)
            return {"izvor": "tekst", "dnevni_red": got} if got else {"nije": "dnevni red nije pročitan čisto"}
        reader = ocr or _ocr
        first, second = agenda(reader(pdf, 300, "6"), ocr=True), agenda(reader(pdf, 400, "4"), ocr=True)
        if not first or not second:
            return {"nije": "sken: dnevni red nije pročitan čisto"}
        if first != second:
            return {"nije": "sken: dva čitanja se ne slažu"}
        return {"izvor": "ocr", "dnevni_red": first}


def wanted(conv_dir: Path) -> list[str]:
    """The notices of a convocation's committee sittings and hearings: the calendar's documents and the sittings'
    "poziv", each once, in a fixed order."""
    import json
    out = set()
    try:
        cal = json.loads((conv_dir / "kalendar.json").read_text(encoding="utf-8")).get("events") or {}
    except (OSError, ValueError):
        cal = {}
    for e in cal.values():
        if e.get("kind") in ("odbor", "slusanje") and e.get("document"):
            out.add(e["document"])
    try:
        sittings = json.loads((conv_dir / "odbori.json").read_text(encoding="utf-8")).get("sittings") or {}
    except (OSError, ValueError):
        sittings = {}
    for s in sittings.values():
        for d in s.get("documents") or []:
            if d.get("kind") == "poziv" and d.get("url"):
                out.add(d["url"])
    return sorted(out)


def address(url: str) -> str:
    """The address as asked: spaces and Cyrillic in the path quoted."""
    p = urllib.parse.urlsplit(url)
    return urllib.parse.urlunsplit(p._replace(path=urllib.parse.quote(urllib.parse.unquote(p.path), safe="/")))


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()
