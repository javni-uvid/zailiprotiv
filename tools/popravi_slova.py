"""Latin letters in the model's Cyrillic texts of every convocation (bill and debate summaries, MP overviews), made
Cyrillic: uv run python tools/popravi_slova.py [--apply] (29 Nov 2026). A Latin letter inside a Cyrillic word, and a
Serbian word written whole in Latin alone among Cyrillic ones (its Cyrillic form found elsewhere in the texts). Kept:
a Roman numeral before a case mark (IУз, IБ), runs of Latin words (names, phrases), acronyms (a Cyrillic look-alike
stuck to one goes Latin: еIDAS), units, anything in quotation marks, and an MP's quote from the notes. GARBLED words
are wrong words, not slips: listed, left."""
import json, re, sys
from collections import Counter
from pathlib import Path
from zailiprotiv import duzina
L2C = dict(zip("abcčćdđefghijklmnoprsštuvzžABCČĆDĐEFGHIJKLMNOPRSŠTUVZŽ",
               "абцчћдђефгхијклмнопрсштувзжАБЦЧЋДЂЕФГХИЈКЛМНОПРСШТУВЗЖ"))
DIG = {"lj": "љ", "nj": "њ", "dž": "џ", "Lj": "Љ", "Nj": "Њ", "Dž": "Џ", "LJ": "Љ", "NJ": "Њ", "DŽ": "Џ"}
C2L = {"е": "e", "а": "a", "о": "o", "с": "c", "р": "p"}  # look-alikes, for a Latin acronym
CYR = re.compile(r"[Ѐ-ӿ]"); LAT = re.compile(r"[A-Za-zČĆŽŠĐčćžšđ]")
WORD = re.compile(r"[\wЀ-ӿČĆŽŠĐčćžšđ]+")
files = sorted(Path("data").glob("*/summaries/*.json")) + sorted(Path("data").glob("*/debates/*.json")) + sorted(Path("data/profiles").glob("**/*.json"))

def cyr(w):
    for a, b in DIG.items():
        w = w.replace(a, b)
    return "".join(L2C.get(ch, ch) for ch in w)

# A model's slip that is no letter mix-up but a wrong word (English, Hungarian, two words run together): left as it is
# and listed, the right word being a guess.
GARBLED = {"наконustupanja", "плуралinternational", "правобранthemu", "уcredited", "намandroidнским", "терország",
           "Бcertain", "вредnorован", "навempty"}
UNITS = {"km", "kg", "m", "ha", "kw", "mw", "kwh", "mwh", "gb", "mb", "cm", "mm", "km2", "eur", "usd"}

def fix_word(w):
    if re.fullmatch(r"[IVX]+[А-ЯЂЈЉЊЋЏ][а-я]*", w): return None  # IУз, IБ: a Roman numeral and a case mark
    if re.search(r"[A-Z]{3,}", w):  # a Latin acronym with a Cyrillic look-alike stuck to it
        return "".join(C2L.get(ch, ch) for ch in w) if all(ch in C2L for ch in CYR.findall(w)) else None
    if re.search(r"[qwxyQWXY]", w) or w in GARBLED: return None
    return cyr(w)

def walk(o):
    if isinstance(o, str): return o
    if isinstance(o, dict): return {k: walk(v) for k, v in o.items()}
    if isinstance(o, list): return [walk(v) for v in o]
    return o

texts = {}
for f in files:
    raw = f.read_text(encoding="utf-8")
    try: texts[f] = (raw, json.loads(raw))
    except Exception: pass
vocab = Counter(w.lower() for raw, _ in texts.values() for w in WORD.findall(raw) if not LAT.search(w))
changed, kept, doubtful, wholes = [], [], [], []
def fix_text(t, f, path):
    if "citat" in path or "quote" in path:  # a quote from the notes stays as the notes have it
        if CYR.search(t) and any(CYR.search(w) and LAT.search(w) for w in WORD.findall(t)): kept.append((f"{f} {path}", "", "a quote"))
        return t
    if path.endswith(("/fingerprint", "/model", "/url")) or len(CYR.findall(t)) < 3 * max(1, len(LAT.findall(t))):
        return t
    quoted = [(m.start(), m.end()) for m in duzina._QUOTE.finditer(t)]
    out, last = [], 0
    for m in WORD.finditer(t):
        w = m.group(0)
        whole = False
        if not CYR.search(w) and LAT.search(w) and len(w) > 1 + w[0].isupper() - 1 and not re.fullmatch(r"[A-Z]", w) and not re.search(r"[A-Z]", w[1:]) and w.lower() not in UNITS:
            before = WORD.findall(t[max(0, m.start()-40):m.start()])[-1:]; after = WORD.findall(t[m.end():m.end()+40])[:1]
            new = cyr(w)
            # alone among Cyrillic words (a run of Latin ones is a name or a phrase in Latin), never in a quote
            near = before + after
            inq = any(a <= m.start() < b for a, b in quoted)
            if near and all(CYR.search(x) for x in near) and not inq and vocab[new.lower()] >= 2:
                whole = True
            else:
                continue
        elif not (CYR.search(w) and LAT.search(w)): continue
        else:
            new = fix_word(w)
        where = f"{f} {path}"
        if any(a <= m.start() < b for a, b in quoted) and "/summary/" not in path:
            kept.append((where, w, "in a quote")); continue
        if new is None:
            (doubtful.append((where, w, t[max(0, m.start()-40):m.end()+40])) if w in GARBLED else kept.append((where, w, "on purpose"))); continue
        if w in GARBLED:
            doubtful.append((where, w, t[max(0, m.start()-40):m.end()+40])); continue
        if whole: wholes.append((where, w, new))
        out.append(t[last:m.start()] + new); last = m.end(); changed.append((where, w, new))
    return "".join(out) + t[last:]
def go(o, f, path=""):
    if isinstance(o, str): return fix_text(o, f, path)
    if isinstance(o, dict): return {k: go(v, f, f"{path}/{k}") for k, v in o.items()}
    if isinstance(o, list): return [go(v, f, f"{path}/{i}") for i, v in enumerate(o)]
    return o
done = 0
for f, (raw, d) in texts.items():
    new = go(d, f)
    if new != d:
        done += 1
        if "--apply" in sys.argv:
            f.write_text(json.dumps(new, ensure_ascii=False, indent=1) + ("\n" if raw.endswith("\n") else ""), encoding="utf-8")
print(len(changed), "words made Cyrillic in", done, "files (of them", len(wholes), "whole Latin words);", len(kept), "kept;", len(doubtful), "garbled, left")
print("whole:", Counter(w for _, w, _ in wholes).most_common(50))
for x in changed[:12]: print("  ", x)
print("kept:", Counter(w for _, w, _ in kept))
for x in doubtful: print("DOUBT", x)
