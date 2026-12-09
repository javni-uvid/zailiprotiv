"""The people tied to a law or a bill (9 Dec 2026, the maintainer: "izraziti poslanika predlagača i možda neka lica
još koja su povezana za zakon"; asked which, "svi potpisnici, ko je govorio u raspravi, ministar/ministarstvo").

- Who proposed it: the Assembly's own words, split into MPs, parliamentary groups, the Government or another body
  ("narodni poslanici mr Vladimir Đorđević, Vojislav Mihailović i Ljubinko Đurković"). A passed law's proposer is
  read from its agenda item in the notes ("…, који је поднела Влада Републике Србије").
- Who represents the proposer: the covering letter's "За представника предлагача одређен је народни посланик …" or
  "За представнике Владе … одређени су …, министар …" (the advisers, "повереници", are left out).
- Who spoke in the debate: from the notes, how many times each spoke on the law, the Government's people by the
  chair's words ("Реч има министар …"), the MPs by their vote on the law.
Names are joined to the site's MPs by the same keys as the roll calls; a name that joins nobody stays as written.
"""
from __future__ import annotations

import re

from zailiprotiv.translit import latin

_MP_WORDS = re.compile(r"^(?:narodn\w+ poslani\w+|народн\w+ послани\w+)\s+", re.I)
_TITLES = re.compile(r"\b(?:prof|dr|mr|doc|prim|проф|др|мр|доц|прим)\.?\s+", re.I)
_COUNT = re.compile(r"^(?:grupa od\s+)?\d+\s+narodn", re.I)


def proposers(text: str) -> list[dict]:
    """The proposer as the Assembly writes it, into entries {"kind": "mp" | "group" | "government" | "other", "name"}.
    "10 narodnih poslanika" stays one entry of kind "other": the Assembly does not name them there."""
    raw = re.sub(r"(?<=[a-zšđčćž])[А-Яа-яЂЈЉЊЋЏђјљњћџ]$", "", (text or "").strip())  # a stray Cyrillic letter ("Komlenskiв")
    t = re.sub(r"\s+", " ", latin(raw)).strip().rstrip(".")
    if not t:
        return []
    low = t.lower()
    if low.startswith("vlad"):
        return [{"kind": "government", "name": "Vlada Republike Srbije"}]
    if _COUNT.match(t):
        return [{"kind": "other", "name": t}]
    if low.startswith(("poslanička grupa", "poslaničke grupe", "narodni poslanici pg")):
        body = re.sub(r"^(?:poslaničk\w+ grup\w+|narodni poslanici pg)\s+", "", t, flags=re.I)
        return [{"kind": "group", "name": g.strip()} for g in re.split(r",\s+|\s+i\s+(?=[A-ZŠĐČĆŽ])", body) if g.strip()]
    if _MP_WORDS.match(t):
        body = _MP_WORDS.sub("", t)
        body = re.sub(r"^zajedno\s+", "", body, flags=re.I)
        names = re.split(r",\s+|\s+i\s+", body)
        return [{"kind": "mp", "name": _TITLES.sub("", n).strip()} for n in names if n.strip()]
    return [{"kind": "other", "name": t}]


_FILED = re.compile(r"(?:који|које|коју|кога)\s+(?:је|су)\s+подне\w+\s+(.+)$")


def from_agenda(item: str) -> list[dict]:
    """A passed law's proposer from its agenda item ("Предлог закона о …, који је поднела Влада Републике Србије")."""
    m = _FILED.search(re.sub(r"\s+", " ", item or ""))
    if not m:
        return []
    who = re.split(r"\s+\(|,\s+са\s+|\s+у\s+Народној\s+скупштини", m.group(1))[0]
    return proposers(who)


_REPRESENT = re.compile(r"za (?:predstavni\w+|zastupni\w+) (?:predlagač\w*|vlade)\b(.{0,600}?)(?:\.\s|\.$|$)", re.I)
_POST = re.compile(r"((?:prv\w+ )?ministar\w*|ministark\w*|(?:prv\w+ )?potpredsedni\w+|predsedni\w+|državn\w+ sekretar\w*)\b[^,;]*", re.I)


def representatives(cover: str) -> list[dict]:
    """Who the covering letter names to represent the proposer, {"name", "post"} ("post" empty for an MP). "Svi
    članovi Vlade" stays as said. The advisers named after ("a za poverenike …") are not representatives."""
    t = re.sub(r"\s+", " ", latin(cover or ""))
    m = _REPRESENT.search(t)
    if not m:
        return []
    body = re.split(r",? a za povereni", m.group(1), flags=re.I)[0]
    body = re.sub(r"^.*?(?:određen\w*(?: je| su)?|određujemo|određuje se|određuju se)\s+", "", body, flags=re.I)
    if re.match(r"svi članovi vlade", body, re.I):
        return [{"name": "svi članovi Vlade", "post": ""}]
    out = []
    if _MP_WORDS.match(body) or re.match(r"narodn\w+ poslanik\w*", body, re.I):
        body = re.sub(r"^narodn\w+ poslanik\w*\s+", "", body, flags=re.I)
        for n in re.split(r",\s+|\s+i\s+", body):
            n = _TITLES.sub("", n).strip(" ,.")
            if 1 < len(n.split()) <= 4:
                out.append({"name": n, "post": ""})
        return out
    for part in re.split(r";\s+|,\s+i\s+|\s+i\s+(?=[A-ZŠĐČĆŽ][a-zšđčćž]+ [A-ZŠĐČĆŽ])", body):
        part = part.strip(" ,.")
        name, _, rest = part.partition(",")
        name = _TITLES.sub("", name).strip()
        post = _POST.search(rest)
        if 1 < len(name.split()) <= 4 and name[:1].isupper():
            out.append({"name": name, "post": post.group(0).strip() if post else ""})
    return out


def _undecline(name: str) -> str:
    """A name in the accusative or genitive as a letter writes it ("Уроша Ђокића") back to its nominative guess."""
    return " ".join(re.sub(r"(?<=[^аеиоу])а$", "", w) for w in name.split())


class People:
    """Names joined to the site's MPs: {"name", "slug", "photo", "group"} for each, or the name as written."""

    def __init__(self, people: dict, photo_of: dict):
        from zailiprotiv import debates, mps
        self._mps, self._debates = mps, debates
        self.people, self.photo_of = people, photo_of
        self.known = {debates.loose(k): k for k in people}

    def key(self, name: str) -> str | None:
        from zailiprotiv.cyrillic import cyr
        for n in (name, _undecline(cyr(name))):
            k = self._debates.resolve(cyr(n), self.known)
            if k:
                return k
        return None

    def card(self, name: str, **extra) -> dict:
        k = self.key(name)
        if not k:
            return {"name": latin(name).strip(), "slug": "", "photo": "", "group": "", **extra}
        mp = self.people[k]
        first_last = " ".join(reversed(mp.name.split(" ", 1))) if " " in mp.name else mp.name
        return {"name": first_last, "slug": mp.slug, "photo": self.photo_of.get(k, ""), "group": mp.group or "", **extra}


def speakers(notes: dict, item: int, rows: list, people: People, most: int = 3) -> dict:
    """Who spoke on the law (its agenda item): the Government's people, and the MPs for and against who spoke most,
    with how many times. `rows` are the final vote's roll call rows ((?, name, vote, …))."""
    from zailiprotiv import debates, mps
    said = [s for s in notes["speeches"].values() if not s["chair"] and item in s["items"]
            and (s["part"] == "general" or s["items"] == [item])]
    count: dict[str, int] = {}
    shown: dict[str, str] = {}
    for s in said:
        k = debates.loose(mps.key(s["speaker"]))
        count[k] = count.get(k, 0) + 1
        shown.setdefault(k, s["speaker"])
    roles = {debates.loose(k): v for k, v in debates.roles(notes).items()}
    vote = {debates.loose(mps.key(r[1])): r[2] for r in rows}
    out = {"vlada": [], "za": [], "protiv": []}
    for k, n in sorted(count.items(), key=lambda kv: -kv[1]):
        side = "vlada" if roles.get(k) == "government" else vote.get(k)
        if side in out and len(out[side]) < most:
            # a minister is shown for the Government, not under the group they once sat in as an MP
            extra = {"group": "", "post": "u ime Vlade"} if side == "vlada" else {}
            out[side].append(people.card(shown[k].title(), times=n, **extra))
    return out
