"""What was said in the Assembly about a law: the arguments for and against, attributed, and verbatim quotes.

The material is the stenographic notes of the law's sitting (transcripts.py): every speech on the law's amendments,
and, from the debate in principle, the whole of it when the law was debated alone, or, when it was debated together
with other items, the paragraphs that name the law or its subject. Each speaker is given with their parliamentary
group as in the roll call nearest in time (ministers and others on no roll call apart). A model writes the summary;
each quote it gives is checked against the notes word for word and dropped if not found.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
from collections import Counter, defaultdict

from zailiprotiv import mps
from zailiprotiv.translit import latin

OUTSIDE = "није на списку гласања (члан Владе или други)"
LIMIT = 30000  # words of material at most, half for each part
FIELDS = ("predlagac", "podrska", "zamerke", "citati")

SYSTEM = """Ти си уредник јавног сајта који приказује законе Народне скупштине Србије. Из стенографских белешки \
расправе пишеш кратак преглед: шта су у расправи о ОВОМ закону рекли предлагач и представници Владе, шта посланици \
који закон подржавају, а шта посланици који му се противе.

Правила, без изузетка:
- Само оно што пише у датим белешкама и што се тиче овог закона. Ако је расправа била заједничка са другим \
тачкама, изоставиш све што се тиче других закона.
- Све приписујеш: свака тачка почиње тиме ко то тврди („Предлагач наводи…“, „Посланици групе X оцењују…“), са \
називом посланичке групе тачно како је дат уз говорника. Ништа не износиш као утврђену чињеницу.
- Не оцењујеш ко је у праву и не додајеш контекст са стране. Преносиш оно што је речено о закону: шта мења, коме \
и зашто то помаже или штети, шта није у реду са поступком. Оно што је речено не ублажаваш и не улепшаваш: имена \
остају како су изговорена, а оштре речи и оцене о личностима, кад су део аргумента о закону, преносиш под \
наводницима као говорникове.
- Обе стране добијају исту пажњу. Ако нека страна у белешкама не износи аргументе о закону, њено поље остаје празно.
- Цитати су ДОСЛОВНИ: реч по реч из белешки, 10 до 40 речи, о закону; не бираш блажи цитат уместо оштријег. Највише један цитат по \
посланичкој групи; бираш цитате са обе стране, и предлагача ако је говорио. Уз цитат је говорник, група и дан, \
тачно како пише у материјалу.
- Српски језик, ћирилица, јасно и кратко, за грађанина.

Одговор је само JSON објекат, без иједне речи пре или после:
{"predlagac": ["до три тачке: шта предлагач и Влада наводе у расправи"],
 "podrska": ["до три тачке: аргументи посланика који подржавају закон, са групом"],
 "zamerke": ["до пет тачака: замерке посланика који се противе, са групом"],
 "citati": [{"govornik": "ИМЕ ПРЕЗИМЕ", "grupa": "група", "dan": 1, "tekst": "дословни цитат"}]}"""

# Words of every bill's name, which say nothing about its subject (Latin, cut to five letters).
STOP = {w[:5] for w in "zakon zakona zakonom predlog predloga predlogu izmenama izmeni dopunama dopuni republike srbije "
        "godine potvrđivanju sporazuma između vlade kojim kojih ovog ovoga narodne skupštine".split()}


def seats(votes: dict) -> dict[str, list[tuple[str, str]]]:
    """Each MP's group at each roll call: key → [(when, group as written)], in time order."""
    out: dict[str, list[tuple[str, str]]] = defaultdict(list)
    for v in sorted(votes.values(), key=lambda v: v["when"]):
        for _, name, _, group in v["rows"]:
            out[mps.key(name)].append((v["when"], group or "без посланичке групе"))
    return out


def group_at(seated: list[tuple[str, str]], when: str, days: int = 60) -> str | None:
    """The group of the roll call nearest in time, if within `days`: a minister who was an MP before is not one now."""
    at = dt.datetime.fromisoformat(when[:19])
    near = [(abs(dt.datetime.fromisoformat(w[:19]) - at), g) for w, g in seated]
    best = min(near, default=None)
    return best[1] if best and best[0].days <= days else None


GOVERNMENT = "Влада"
# The chair gives the floor: "Реч има народни посланик Радомир Лазовић.", "Реч има министар Ненад Вујић."
FLOOR = re.compile(r"[Рр]еч\s+има\s+(?:реч\s+)?(народн\w*\s+посланиц?\w*|министар\w*|министарк\w*|председни\w+\s+Владе|"
                   r"премијер\w*|потпредседни\w+\s+Владе|државн\w+\s+секретар\w*)[\s,]+(?:господин\s+|госпођа\s+)?"
                   r"(?:(?:др|проф|мр|доц)\.?\s+)*([А-ЯЂЈЉЊЋЏШЖЧ][а-яђјљњћџ]+(?:[\s-]+[А-ЯЂЈЉЊЋЏШЖЧ][а-яђјљњћџ]+){1,2})")


def roles(notes: dict) -> dict[str, str]:
    """Who the chair says a speaker is when giving the floor: "mp" or "government", by name key."""
    out: dict[str, str] = {}
    for sp in notes["speeches"].values():
        if sp["chair"]:
            for m in FLOOR.finditer(sp["text"]):
                role = "mp" if "посланик" in m.group(1) or "посланиц" in m.group(1) else "government"
                k = mps.key(m.group(2))
                if out.get(k) != "government":
                    out[k] = role
    return out


def loose(key: str) -> str:
    """A name key that ignores hyphens: "марковић-топаловић татјана" and "марковић татјана топаловић" are one."""
    return " ".join(sorted(key.replace("-", " ").split()))


def one_edit(a: str, b: str) -> bool:
    """Whether two different words are one small slip of the hand apart: one letter changed, dropped or added, or two
    letters exchanged ("Брнабић" typed "Брбанић", 29 Nov 2026: н and б change places across a letter)."""
    if a == b:
        return False
    if len(a) == len(b):
        d = [i for i in range(len(a)) if a[i] != b[i]]
        return len(d) == 1 or (len(d) == 2 and a[d[0]] == b[d[1]] and a[d[1]] == b[d[0]])
    short, long_ = sorted((a, b), key=len)
    return len(long_) - len(short) == 1 and any(long_[:i] + long_[i + 1:] == short for i in range(len(long_)))


MISSPELT_SHORTEST = 5  # a surname shorter than this is not mended: one letter makes another name of it too easily


def misspelt(name: str, roster, others=(), real=frozenset()) -> str | None:
    """The MP a name the notes write in brackets stands for, when it matches nobody and is plainly a slip ("(Ана Брбанић:
    …)" for Ana Brnabić, 29 Nov 2026; the maintainer: "Ako ima greška tog tipa u kucanju a stvarno je veoma očigledna
    greška, nema rizika od spajanja"). The same rule for everyone: a first name and a surname, the first name exactly an
    MP's, the surname one slip (`one_edit`) from that MP's, of exactly one MP of `roster` (the loose keys of the
    convocation's MPs on that day), and of nobody else who spoke or called out at the sitting (`others`, names as the
    notes write them: a minister, a guest). Not when the surname as written is itself a real one (`real`: every word of
    every MP's name) or is short. Returns the MP's loose key, or None: a wrong join would put a measure to a person."""
    words = [mps.base_key(w) for w in name.split()]
    if len(words) != 2 or len(words[1]) < MISSPELT_SHORTEST or words[1] in real or loose(mps.key(name)) in roster:
        return None
    first, surname = words

    def fits(key: str) -> bool:
        ws = key.split()
        if len(ws) != 2 or first not in ws or ws.count(first) != 1:
            return False
        other = ws[1] if ws[0] == first else ws[0]
        return one_edit(surname, other)
    found = {k for k in roster if fits(k)}
    for n in others:
        k = loose(mps.key(n))
        if k != loose(mps.key(name)) and k not in found and fits(k):
            return None  # it fits someone else at the sitting too
    return next(iter(found)) if len(found) == 1 else None


def resolve(name: str, known: dict[str, str]) -> str | None:
    """The roll calls' key for a name the notes write, typos included ("РАДОМИР ЛАЗОВЋ", "МИЛЕКО ЈОВАНОВ"): the same
    words, or the closest name letter by letter if it is very close and has as many words."""
    import difflib
    k = loose(mps.key(name))
    if k in known:
        return known[k]
    def near(a: str, b: str) -> bool:  # every word nearly the same: a typo, not another person
        wa, wb = a.split(), b.split()
        return len(wa) == len(wb) and all(difflib.SequenceMatcher(None, x, y).ratio() >= 0.85 for x, y in zip(wa, wb))
    close = [x for x in difflib.get_close_matches(k, list(known), n=3, cutoff=0.85) if near(k, x)]
    return known[close[0]] if close else None


def speaker_groups(notes: dict, final: dict, seated: dict) -> dict[str, str]:
    """Each speaker's group: as in the law's final roll call; for someone not on it, the Government if the chair
    gave them the floor as a minister, otherwise their group in the convocation's roll call nearest in time (the
    2024–25 roll calls list only the MPs present, so an MP can be missing from many); someone on no roll call of the
    convocation is apart."""
    in_final = {mps.key(r[1]): r[3] or "без посланичке групе" for r in final["rows"]}
    known = {loose(k): k for k in seated} | {loose(k): k for k in in_final}
    said = {loose(k): v for k, v in roles(notes).items()}
    groups = {}
    for sp in notes["speeches"].values():
        k = mps.key(sp["speaker"])
        if k in groups:
            continue
        role = said.get(loose(k))
        exact = known.get(loose(k))
        if exact in in_final:
            groups[k] = in_final[exact]
            continue
        if role == "government" and not exact:
            groups[k] = GOVERNMENT  # before any likeness of names: a minister is not the MP with a similar name
            continue
        real = exact or resolve(sp["speaker"], known)
        if real in in_final:
            groups[k] = in_final[real]
        elif role == "government":
            groups[k] = GOVERNMENT
        else:
            groups[k] = (group_at(seated.get(real, []), final["when"], days=100000) if real else None) or \
                ("посланик" if role == "mp" else OUTSIDE)
    return groups


def stems(text: str) -> set[str]:
    """Words of five letters or more, in Latin, cut to five letters: "Генералштаба", "Generalštab" → "gener"."""
    return {w[:5] for w in re.findall(r"[a-zčćšžđ]{5,}", latin(text).lower()) if w[:5] not in STOP}


def document_frequency(bills: dict) -> tuple[Counter, int]:
    """In how many bills' reasons each stem appears, to tell a law's own subject from words every memorandum uses."""
    df: Counter = Counter()
    for bill in bills.values():
        df.update(stems(bill.get("sections", {}).get("reasons", "")[:5000]))
    return df, max(1, len(bills))


def keywords(law: dict, bill: dict, others: list[str], df: Counter, n: int, top: int = 25) -> set[str]:
    """Stems that name this law's subject: its title's words not shared with other items on the agenda, and the
    words of its memorandum's reasons that few other memoranda use."""
    common = Counter(s for t in others for s in stems(t))
    title = {s for s in stems(law.get("item") or "") | stems(law["title"]) if common[s] <= 1}
    reasons = bill.get("sections", {}).get("reasons", "")[:5000]
    tf = Counter(w[:5] for w in re.findall(r"[a-zčćšžđ]{5,}", latin(reasons).lower()) if w[:5] not in STOP)
    rare = sorted((s for s in tf if df[s] <= max(2, n // 40) and tf[s] >= 2), key=lambda s: (-tf[s], s))[:top]
    return title | set(rare)


def material(law: dict, bill: dict, notes: dict, final: dict, seated: dict, item: int,
             df: tuple[Counter, int] = (Counter(), 1)) -> str:
    """What the model reads: the law, and the speeches about it, each with speaker, group and day: the debate in
    principle first (where the proposer presents the bill), then the amendments, each part up to half the limit."""
    groups = speaker_groups(notes, final, seated)
    others = [t for n, t in notes["agenda"].items() if int(n) != item]
    keys = keywords({**law, "item": notes["agenda"].get(str(item), "")}, bill, others, *df)
    detail = [s for s in notes["speeches"].values() if s["part"] == "detail" and s["items"] == [item]]
    general = [s for s in notes["speeches"].values() if s["part"] == "general" and item in s["items"]]
    alone = all(s["items"] == [item] for s in general)
    parts = [f"Закон: {law['title']}", f"Тачка дневног реда {item}: {notes['agenda'].get(str(item), '')}"]
    if not alone:
        parts.append(f"Начелна расправа била је заједничка за тачке {min(general[0]['items'])}–"
                     f"{max(general[0]['items'])}; из ње су дати само пасуси који помињу овај закон или његову тему.")
    def add(section: str, speeches: list[dict], whole: bool) -> None:
        words = 0
        parts.append(f"\n## {section}")
        for s in speeches:
            if s["chair"]:
                continue
            paras = s["text"].split("\n")
            if not whole:
                paras = [p for p in paras if stems(p) & keys]
            if not paras or words > LIMIT // 2:
                continue
            text = "\n".join(paras)
            words += len(text.split())
            who = groups.get(mps.key(s["speaker"]), OUTSIDE)
            parts.append(f"[{s['speaker']} | {who} | дан {s['day']}]\n{text}")

    add("Начелна расправа", general, alone)
    add("Расправа о амандманима на овај закон", detail, True)
    return "\n".join(parts)


def fingerprint(text: str) -> str:
    return hashlib.sha256((SYSTEM + "\n" + text).encode("utf-8")).hexdigest()


def norm(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[„“”\"'’]", "", text)).strip().lower()


def parse(reply: str | dict, notes: dict, groups: dict[str, str] | None = None) -> tuple[dict, list[str]]:
    """The model's answer with the expected fields, and the quotes it gave that are not in the notes word for word
    (those are dropped). A quote's group is taken from `groups` (speaker_groups), not from the model."""
    data = reply if isinstance(reply, dict) else json.loads(re.search(r"\{.*\}", reply, flags=re.S).group(0))
    said = {s["day"]: [] for s in notes["speeches"].values()}
    for s in notes["speeches"].values():
        said[s["day"]].append((s["speaker"], norm(s["text"])))
    out = {k: [str(x).strip() for x in data.get(k) or [] if str(x).strip()][:n]
           for k, n in (("predlagac", 3), ("podrska", 3), ("zamerke", 5))}
    quotes, dropped = [], []
    for q in data.get("citati") or []:
        text, who = str(q.get("tekst", "")).strip().strip("„“\""), str(q.get("govornik", "")).strip()
        day = int(q.get("dan") or 0)
        found = next((d for d in ([day] if day in said else []) + sorted(said)
                      for sp, t in said[d] if norm(text) in t and mps.key(sp) == mps.key(who)), None)
        if found is None or not 6 <= len(text.split()) <= 60:
            dropped.append(text)
            continue
        group = (groups or {}).get(mps.key(who)) or str(q.get("grupa", "")).strip()
        quotes.append({"govornik": who, "grupa": group, "dan": found, "tekst": text})
    out["citati"] = quotes  # one per group at most already; a cut here could leave one side out
    return out, dropped


def silent(debate: dict) -> bool:
    """Nothing was said about the law itself (a joint debate on many items that passed it by): kept on record so it
    is not asked again, and not shown."""
    return not (debate["predlagac"] or debate["podrska"] or debate["zamerke"])


def record(law: dict, text: str, debate: dict, model: str, dropped: list[str]) -> dict:
    return {"law": law["title"], "model": model, "fingerprint": fingerprint(text), "debate": debate,
            "dropped_quotes": len(dropped)}


def speaker_name(name: str) -> str:
    """"МИЛЕНКО ЈОВАНОВ" → "Milenko Jovanov"."""
    return " ".join(w if not w.isupper() else "-".join(p.capitalize() for p in w.split("-"))
                    for w in latin(name).split())


def _near(a: str, b: str) -> float:
    """How alike two words are when one may be the other mistyped: 0 when they are not that alike. A letter left out,
    doubled, swapped with its neighbour or replaced is alike; another name is not."""
    import difflib
    if a == b:
        return 1.0
    swapped = len(a) == len(b) and len(a) >= 5 and sorted(a) == sorted(b) and sum(x != y for x, y in zip(a, b)) == 2
    m = difflib.SequenceMatcher(None, a, b)
    if not swapped and m.quick_ratio() < 0.85:  # quick_ratio is never below ratio: the full count is not needed
        return 0.0
    ratio = m.ratio()
    return max(ratio, 0.86) if swapped or ratio >= 0.85 else 0.0


def alike(a: str, b: str) -> float:
    """How alike two names (keys: words in lower case) are, word for word in whichever order fits best; 0 when they
    have another number of words or any word is not alike."""
    import itertools
    wa, wb = a.split(), b.split()
    if len(wa) != len(wb) or len(wa) > 4:
        return 0.0
    best = 0.0
    for order in itertools.permutations(wb):
        scores = [_near(x, y) for x, y in zip(wa, order)]
        if all(scores):
            best = max(best, sum(scores) / len(scores))
    return best


RARE = 15  # a spelling heard fewer times than this in a convocation's notes, and on no roll call, may be a typo


def mend(stores: dict, votes: dict) -> dict[str, str]:
    """The speakers' names the stenographers mistyped, set right in a convocation's notes (in place): {the name as
    written: the name it stands for}. The notes head each speech with its speaker's name, typed by hand, and over
    hundreds of sittings the same person comes out in many spellings ("АЛЕКСАДРА ЈЕРКОВ", "МИЛЕКО ЈОВАНОВ"), each
    counted as another speaker. A spelling is mended only when it is on no roll call of the convocation and rare
    in its notes, and exactly one name that is on a roll call, or is common in the notes (a minister), is very
    like it; where two are as like, it stays as written. What was said is never touched: only whose name heads it."""
    from collections import Counter
    roster = {}
    for v in votes.values():
        for row in v["rows"]:
            roster.setdefault(loose(mps.key(row[1])), row[1])
    heard = Counter(sp["speaker"] for notes in stores.values() for sp in (notes.get("speeches") or {}).values() if not sp.get("chair") and sp["speaker"])
    by_key, spelled = Counter(), {}
    for name, n in heard.most_common():
        k = loose(mps.key(name))
        by_key[k] += n
        spelled.setdefault(k, name)  # the commonest spelling of the key
    # The name a mended spelling takes: as the notes mostly write that person, and failing that as the roll call does.
    good = {k: spelled.get(k, roster[k]) for k in roster} | {k: spelled[k] for k, n in by_key.items() if n >= RARE and k not in roster}
    by_len: dict[int, list[str]] = {}
    for k in good:
        by_len.setdefault(len(k.split()), []).append(k)
    fixed = {}
    for k, n in by_key.items():
        if k in good or len(k.split()) < 2:
            continue
        close = sorted(((alike(k, g), g) for g in by_len.get(len(k.split()), []) if abs(len(g) - len(k)) <= 3), reverse=True)
        close = [c for c in close if c[0]]
        if close and (len(close) == 1 or close[0][0] - close[1][0] >= 0.02):
            fixed[k] = good[close[0][1]]
    out = {}
    for notes in stores.values():
        for sp in (notes.get("speeches") or {}).values():
            to = fixed.get(loose(mps.key(sp["speaker"])))
            if to and sp["speaker"] != to:
                out[sp["speaker"]] = to
                sp["speaker"] = to
    return out


def whole_names(speeches) -> dict[str, str]:
    """The notes sometimes head a speech with a surname alone ("ОБРАДОВИЋ", "НЕДИМОВИЋ"). When exactly one speaker of
    the same sitting carries that word in a full name, it is that person: {the name as written: the full name}.
    A word shared by two speakers of the sitting stays as written."""
    full: dict[str, set] = {}
    alone = set()
    for s in speeches:
        words = s["speaker"].split()
        if s.get("chair") or not words:  # a part the notes give no heading (transcripts.mended) names nobody
            continue
        if len(words) == 1:
            alone.add(s["speaker"])
        else:
            for w in (words[0], words[-1]):
                full.setdefault(w, set()).add(s["speaker"])
    out = {a: next(iter(full[a])) for a in alone if len(full.get(a, ())) == 1}
    # A name typed without its space ("МАРИНИКАТЕПИЋ") is the speaker of the sitting whose name it spells.
    joined = {n.replace(" ", ""): n for names in full.values() for n in names}
    out.update({a: joined[a] for a in alone if a in joined})
    return out
