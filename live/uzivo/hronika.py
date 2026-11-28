"""What happened in the sitting, as it happens (19 Nov 2026, the maintainer's decision): a line a step.

Two sources, each named beside its line:
- the automatic transcript (prepis.py), the chair's words above all: the chair says every step aloud in set phrases
  ("prelazimo na tačku", "zaključujem pretres", "stavljam na glasanje", "određujem pauzu"), and `find` looks for those
  by rule, the same whoever says them. Whisper errs in names and numbers, so a line from it is a pointer to the moment,
  never a result;
- the sitting's own page on the Assembly's site, which the Assembly fills in during the day: `Watcher` reads it every
  ten minutes and each sentence new since the last reading becomes a line, in the Assembly's words.
Nothing is summed up or judged; a line is the sentence it was found in.
"""
from __future__ import annotations

import html as html_
import logging
import re
import threading
import time
import urllib.parse
import urllib.request

from . import config, mreza
from .names import latin
from .state import Tracker
from .stream import _BROWSER_HEADERS

log = logging.getLogger("hronika")

# (what the line is called, a pattern over the sentence in Latin lower case). The first that fits names the line.
RULES: list[tuple[str, re.Pattern]] = [(label, re.compile(rx)) for label, rx in [
    # A vote's result closes it too ("za je glasalo 136", "dobio je 97 glasova"); "pristupamo glasanju" starts one,
    # "poslanici koji su pristupili glasanju" (in the result) does not (20 Nov 2026, 19 Nov's result read as a start).
    ("Glasanje zaključeno", r"zaključuj\w* glasanj|zaključeno glasanj|za je glasal|glasalo je \d|dobi\w* (je )?\d+ glas"),
    ("Glasanje", r"stavlj\w* na glasanj|prelaz\w* na glasanj|pristupamo glasanj|pristupićemo glasanj|molim\w* da se izjasn|dan za glasanj"),
    ("Tačka dnevnog reda", r"prelaz\w* na \w*\s*\w*\s*tačk|prelaz\w* na dnevn\w* red|tačk\w* dnevnog reda"),
    ("Pretres zaključen", r"zaključuj\w* \w*\s*\w*\s*(pretres|rasprav)"),
    ("Pretres otvoren", r"otvaram\w* \w*\s*\w*\s*(pretres|rasprav)"),  # the chair's own verb, not "do otvaranja pretresa"
    # "Nastavak sednice sutra u 10" ends the day and is no break (24 Nov 2026, 19:29); "nastavak sednice u 15" is one
    ("Kraj rada", r"(nastavlja\w*( (sa )?(rad\w*|sednic\w*))?|nastavak (sednice|rada))( je)?( zakazan\w*)?( za)? sutra"),
    ("Pauza", r"određuj\w* pauz|pravimo pauz|pauz\w* u trajanju|nastavljamo u \d|nastavak sednice"),
    ("Nastavak rada", r"nastavlja\w* (sa )?rad|nastavljamo sednic"),
    ("Mera predsedavajućeg", r"izrič\w* \w*\s*(opomen|mer)|oduzima\w* \w*\s*reč|udaljenj\w* sa sednic"),
    ("Sednica otvorena", r"otvaram\w* \w*\s*\w*\s*sednic"),
    ("Kraj rada", r"zaključuj\w* \w*\s*\w*\s*sednic|završ\w* rad za danas|zaključuj\w* današnj"),
    ("Predsedavajući konstatuje", r"konstatuj\w* da (je|su|nije)"),
]]
_ORDINALS = {"prv": 1, "drug": 2, "treć": 3, "trec": 3, "četvrt": 4, "cetvrt": 4, "pet": 5, "šest": 6, "sest": 6, "sedm": 7,
             "osm": 8, "devet": 9, "deset": 10}
_ITEM = re.compile(r"(?:na|po)\s+(\w+)\s+tačk|tačk\w*\s+(\d{1,2})\b|(\d{1,2})\.?\s+tačk|(\w+)\s+tačk\w*\s+dnevnog\s+reda")


def item_no(sentence: str) -> int:
    """The number of the agenda item a sentence moves to ("prelazimo na drugu tačku", "tačku 3"); 0 when it names none."""
    m = _ITEM.search(latin(sentence).lower())
    if not m:
        return 0
    if m.group(2) or m.group(3):
        return int(m.group(2) or m.group(3))
    word = m.group(1) or m.group(4)  # "na treću tačku", or the chair naming it: "Treća tačka dnevnog reda, izbor…"
    return next((n for stem, n in _ORDINALS.items() if word.startswith(stem)), 0)


# A sentence ends at . ! ? and a space, but not after a number before a small letter: "19. novembra", "24. novembra",
# "10.00 časova" (20 Nov 2026: the Assembly's "Trećeg dana rada, 19. novembra …" was cut at the date and dropped).
# A number after an article, paragraph or item ("članom 126.", "stav 2.", "tačke 5.") ends no sentence, though a capital
# follows (the act's name: "Poslovnika Narodne skupštine").
_CITED = re.compile(r"\b(?:[čc]lan(?:a|om|u)?|[čc]l\.|stav(?:a|om|u)?|ta[čc]k(?:a|e|om|i|u))\s+\d+\.$", re.I)
_SENTENCE = re.compile(r"(?<=[.!?])(?<!\d\.)\s+|(?<=\d\.)\s+(?=[A-ZČĆŠŽĐА-ЯЂЈЉЊЋЏ])")
LONGEST_LINE = 220


def find(text: str) -> list[tuple[str, str]]:
    """The steps said in a piece of text: [(what, the sentence it was said in)], in the order said."""
    out = []
    for sentence in _SENTENCE.split(" ".join(latin(text).split())):
        low = sentence.lower()
        for label, rx in RULES:
            if rx.search(low):
                s = sentence.strip()
                out.append((label, s if len(s) <= LONGEST_LINE else s[:LONGEST_LINE].rsplit(" ", 1)[0] + "…"))
                break
    return out


# How the chair gives the floor (20 Nov 2026, the maintainer's request to widen it, from the transcript of 19 Nov):
# "reč ima", which Whisper often writes as one word ("Rečima narodna poslanica …", taken only before a title, as
# "rečima" is also a word), "dajem reč", "pravo na repliku (ima)", and a replica, a point of order, "izvolite" or
# "sledeći (je)" when a title comes right after ("Povreda Poslovnika, narodni poslanik Feđa Dimović"; "Replika
# gospodinu Vučiću" names whom it answers, so a dative is no title). A look ahead: two in one sentence are both found.
_TITLE = r"(?=(?:narodn\w*|poslani\w*|kolega|kolegi\w*|gospodine|gospođo|gospodjo|gospodin|gospođa)\b)"
# "Ima narodni poslanik Zoran Đajić" at a piece's beginning: "reč" was lost at the seam (24 Nov 2026: eleven minutes of
# his stood as nobody's); only at the beginning, as inside a sentence "ima narodni poslanik" is said of anyone
_FLOOR = re.compile(r"(?=\b(?:(?<![^\W_])(?<!\S)(?:^)ima " + _TITLE + r"|reč ima|ima reč|dajem reč|reč dajem|pravo na repliku(?: ima)?|rečima[,:]? " + _TITLE
                    + r"|replik\w*[,:]? (?:ima )?" + _TITLE + r"|povreda poslovnika[,:]? (?:reč ima |ima reč )?" + _TITLE
                    + r"|izvolite[,:]? " + _TITLE + r"|sledeći (?:je |govornik |na listi )*" + _TITLE
                    # the speaker announced with no "reč ima" (24 Nov 2026: "Imamo još jednog govornika za danas, to je gospodin
                    # narodni poslanik Ahmedin Škrijelj"; "Sledeći govornik, odnosno govornica je prof. dr Marija Lesjak")
                    + r"|(?:još jedn\w+|slj?edeć\w+|naredn\w+) govorni(?:k|ka|ca)(?: za danas)?,? (?:odnosno govornica )?(?:to )?je (?:(?:prof|dr|doktor|profesor)\w*\.? )*(?=\w)"
                    + r")\b([^.!?]{0,90}))")


# "Zlatko Kokanović, reč. Izvolite.": the name before the word, only with "izvolite" after it (24 Nov 2026)
_FLOOR_BEFORE = re.compile(r"([^.!?,]{4,40}),? reč[.,!] ?izvolite\b")

# a name right after "povreda/povredu poslovnika" with no title, whole words only ("imamo povredu poslovnika, Vera Radović")
_FLOOR_WHOLE = re.compile(r"\bpovred[au] poslovnika,? ([^.!?]{4,40})")
_FLOOR_FIRST = re.compile(r"\b(?:prvo dajem|dajem prvo)(?: reč)? ([^.!?]{4,40})")

FLOOR_NEAR = 0.74  # how alike a heard word and a name's word must be at the least ("Jova" for Jovo)
GIVEN_SURNAME = 0.6  # a given name heard whole: how alike the surname must then be ("Sanja Fritz" for Sanja Fric)
GIVEN_CLEAR = 0.25  # and how far ahead of the next MP with that given name (or any)
FLOOR_CLEAR = 0.08  # and how far ahead of the next nearest MP the nearest must be
_TITLES = {"poslanik", "poslanica", "poslanice", "kolega", "koleginica", "gospodin", "gospodja", "profesor", "profesorka",
           "doktor", "doktorka", "dr", "prof", "ima", "rec", "narodni", "narodna", "gospodine", "gospodjo",
           "koleginice", "kolegi", "kolegice"}


_NEXT = {"posle", "nakon", "zatim", "potom", "sledeci", "sledeca", "sledece", "pripremi", "priprema"}


def floor(text: str, people: list, now_only: bool = False) -> list:
    """Whom the chair gave the floor to in a piece of text ("Reč ima narodni poslanik Jovo Bakić"): the sitting MPs
    (names.Person) named in the seven words after the phrase. Whisper errs in names, so after that phrase a name is
    also guessed (19 Nov 2026, the maintainer's decision; the line gives the floor, it puts no words in anyone's
    mouth), in this order:
    1. every word of one MP's name, whole but for diacritics;
    2. the nearest MP by every word of the name (a heard word, or two heard words joined: "Krko Babić"), each at
       least FLOOR_NEAR alike, and clearly nearer than the next MP (FLOOR_CLEAR);
    3. a surname alone, whole, that only one sitting MP has, right after a title ("kolega Bakić"), not after a
       given name we do not know (a minister or a guest of the same surname is not that MP).
    Two MPs fitting equally: nobody. `now_only`: not a floor announced for later ("Reč ima X, a posle njega ima reč
    Y": Y is next, not now; 22 Nov 2026, replaying 19 Nov), told by those words among the four before the phrase."""
    from difflib import SequenceMatcher
    from .ispravke import fold
    names = [([fold(w) for w in p.name.split()], p) for p in people if len(p.name.split()) >= 2]
    alike = lambda a, b: 1.0 if a == b else SequenceMatcher(None, a, b).ratio()
    out = []
    low = " ".join(latin(text).split()).lower()
    for m in sorted([*_FLOOR.finditer(low), *_FLOOR_BEFORE.finditer(low), *_FLOOR_FIRST.finditer(low),
                     *_FLOOR_WHOLE.finditer(low)], key=lambda m: m.start()):
        if now_only and _NEXT & {fold(w) for w in re.findall(r"[^\W\d_]+", low[:m.start()])[-4:]}:
            continue
        said = [fold(w) for w in re.findall(r"[^\W\d_]+", m.group(1))[:7]]
        if not said:
            continue
        heard = said + [a + b for a, b in zip(said, said[1:])]
        hits = [p for ws, p in names if set(ws) <= set(said)]
        hit = hits[0] if len(hits) == 1 else None
        if m.re is _FLOOR_WHOLE:
            if hit is not None and set(fold(w) for w in hit.name.split()) <= set(said[:3]) and hit not in out:
                out.append(hit)
            continue
        if hit is None and not hits:
            scored = sorted(((min(max(alike(w, h) for h in heard) for w in ws), p) for ws, p in names), key=lambda x: -x[0])
            if scored and scored[0][0] >= FLOOR_NEAR and (len(scored) == 1 or scored[0][0] - scored[1][0] >= FLOOR_CLEAR):
                hit = scored[0][1]
        if hit is None and not hits:  # the given name whole, the surname near, right after it or before it
            near = []
            for ws, p in names:
                if len(ws) == 2 and ws[1] in said:
                    at = said.index(ws[1])
                    beside = [said[k] for k in (at - 1, at + 1) if 0 <= k < len(said) and said[k] not in _TITLES]
                    near.append((max((alike(ws[0], h) for h in beside), default=0.0), p))
            near.sort(key=lambda x: -x[0])
            if near and near[0][0] >= GIVEN_SURNAME and (len(near) == 1 or near[0][0] - near[1][0] >= GIVEN_CLEAR):
                hit = near[0][1]
        if hit is None and not hits:
            for i, w in enumerate(said):
                mine = [p for ws, p in names if w in ws[:-1] and len(w) >= 5]  # the site writes the surname first
                if len(mine) == 1 and len(mine[0].name.split()) == 2 and (i == 0 or said[i - 1] in _TITLES):
                    hit = mine[0]
                    break
        if hit is not None and hit not in out:
            out.append(hit)
    return out


def named(text: str, name: str) -> bool:
    """Whether every word of an MP's name ("Brnabić Ana") is in the text, each near one ("Ana Brnavić")."""
    from difflib import SequenceMatcher
    from .ispravke import fold
    heard = [fold(w) for w in re.findall(r"[^\W\d_]+", latin(text))]
    words = [fold(w) for w in name.split()]
    return all(any(SequenceMatcher(None, w, h).ratio() >= 0.8 for h in heard) for w in words)


_TAGS = re.compile(r"<script.*?</script>|<style.*?</style>|<[^>]+>", re.S)


def page_sentences(page: str) -> list[str]:
    """The sitting's report on its page at the Assembly, a sentence each, in Latin: the text between the page's
    title and its gallery or documents. Sentences of at least six words (menus and captions are shorter)."""
    text = html_.unescape(_TAGS.sub(" ", page))
    text = " ".join(text.split())
    for end in ("Фото галерија", "Повезана документа"):
        cut = text.find(end)
        if cut > 0:
            text = text[:cut]
    start = max(text.rfind("Претрага сајта"), 0)
    pieces: list[str] = []
    for s in _SENTENCE.split(text[start:]):
        s = latin(s.strip())
        if pieces and _CITED.search(pieces[-1]):  # "u skladu sa članom 126." goes on: "Poslovnika …" (28 Nov 2026)
            pieces[-1] += " " + s
        else:
            pieces.append(s)
    return [s for s in pieces if len(s.split()) >= 6 and len(s) < 700]


class Watcher(threading.Thread):
    """Reads the sitting's page(s) the site names (`sednice` in mikrofon-cekanje.json) every ten minutes while a
    broadcast is on, and the site's notices and that list every ten minutes whatever is on."""

    EVERY = 600

    def __init__(self, tracker: Tracker, stop: threading.Event, fetch=None) -> None:
        super().__init__(daemon=True)
        self.tracker, self.halt = tracker, stop
        self.fetch = fetch or self._fetch
        self.seen: dict[str, set[str]] = {}

    @staticmethod
    def _fetch(url: str) -> str:
        # the address may hold Cyrillic letters; the Assembly's server wants them percent-encoded
        safe = urllib.parse.quote(url, safe=":/?&=%#+")
        with urllib.request.urlopen(urllib.request.Request(safe, headers=_BROWSER_HEADERS), timeout=30) as resp:
            return resp.read().decode("utf-8", "replace")

    def look(self, now: float | None = None) -> int:
        """One reading of each page; returns how many new lines it gave."""
        now = time.time() if now is None else now
        added = 0
        waiting = self.tracker.waiting if isinstance(self.tracker.waiting, dict) else {}
        for url in [u for u in waiting.get("sednice") or [] if str(u).startswith("https://www.parlament.gov.rs/")][:3]:
            try:
                sentences = page_sentences(self.fetch(url))
            except Exception as exc:
                log.info("the sitting's page not read (%s)", exc)
                continue
            known = self.seen.get(url)
            if known is None:  # the first reading is where we start from, not news
                kept = self.tracker.page_seen(url)
                self.seen[url] = known = set(kept) if kept else set(sentences)
            new = [s for s in sentences if s not in known]
            for s in new:
                self.tracker.note(now, "Sajt Skupštine", s if len(s) <= 420 else s[:420].rsplit(" ", 1)[0] + "…", "sajt", url)
            known.update(new)
            self.tracker.page_seen(url, sorted(known))
            added += len(new)
        return added

    def run(self) -> None:
        import json
        while not self.halt.is_set():
            try:
                self.tracker.use_waiting(json.loads(mreza.site(config.WAIT_URL)))
            except Exception as exc:
                log.debug("notices not fetched (%s)", exc)
            try:
                if self.tracker.status != "nema_prenosa":
                    n = self.look()
                    if n:
                        log.info("the sitting's page: %d new sentences", n)
            except Exception:
                log.exception("the sitting's page")
            self.halt.wait(self.EVERY)
