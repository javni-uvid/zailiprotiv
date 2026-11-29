"""Run as: uv run python tools/latinica.py [--apply]. The model's texts stored in Latin script, made Cyrillic like every other stored text (29 Nov 2026):
latinica.py [--apply]. Over bill and debate summaries and MP overviews of every convocation.
- A text mostly in Latin letters: word by word with the site's own converter (cyrillic.cyr), but for what is Latin
  on purpose: an all-capital acronym the Cyrillic texts write in Latin more often than in Cyrillic (EURIBOR, ODIHR;
  not RS, EU), a single capital letter (a Roman numeral, a list's mark), a run of capitalised words the Cyrillic
  texts don't know (Air Serbia, Banca Intesa), a word the converter itself keeps (w, q, x, y), and FOREIGN.
- In a Cyrillic text: Latin letters inside a Cyrillic word; and a run of Latin words in which every word is a Serbian
  one known in Cyrillic ("Zamera што…", "Visoki savet sudstva"), with no acronym or FOREIGN word in it; a run with a
  name in it stays whole (UniCredit Bank Srbija a.d. Beograd).
Quotation marks in debates and overviews (the notes' words) are left; an MP's quote from the notes is never touched."""
import json, re, sys
from collections import Counter
from pathlib import Path
from zailiprotiv import cyrillic, duzina
CYR = re.compile(r"[Ѐ-ӿ]"); LAT = re.compile(r"[A-Za-zČĆŽŠĐčćžšđ]")
WORD = re.compile(r"[\wЀ-ӿČĆŽŠĐčćžšđ]+")
SKIP = ("/fingerprint", "/model", "/url", "/law", "/depth", "/izvor", "/source", "/file")
FOREIGN = {"Banca", "Sinosure", "Deutsche", "Societe", "China", "Doing", "business", "Euratom", "Raiffeisen", "Malta",
           "EU4Health", "Alstom", "Ecurie", "Med", "Pan", "Euro", "of", "according", "stand", "by", "and", "the", "for",
           "Export", "Import", "Bank", "Intesa", "Global", "Transport", "Generale", "Ziraat", "Ltd", "Air", "Serbia"}
files = sorted(Path("data").glob("*/summaries/*.json")) + sorted(Path("data").glob("*/debates/*.json")) + sorted(Path("data/profiles").glob("**/*.json"))
raws = {f: f.read_text(encoding="utf-8") for f in files}
cyr_words, lat_in_cyr = Counter(), Counter()
for r in raws.values():
    for w in WORD.findall(r):
        if CYR.search(w) and not LAT.search(w): cyr_words[w.lower()] += 1
        elif LAT.search(w) and not CYR.search(w) and w.isupper(): lat_in_cyr[w] += 1
def known(w): return cyr_words[cyrillic.cyr(w).lower()] > 0
def acronym_latin(w): return lat_in_cyr[w] >= cyr_words[cyrillic.cyr(w).lower()]
kept, log, n_texts = Counter(), Counter(), 0
def conv(t, notes):
    mostly_latin = len(LAT.findall(t)) > len(CYR.findall(t))
    spans = [(m.start(), m.end()) for m in duzina._QUOTE.finditer(t)]
    ws = list(WORD.finditer(t)); out, last = [], 0
    def latin_at(i):
        return 0 <= i < len(ws) and LAT.search(ws[i].group(0)) and not CYR.search(ws[i].group(0))
    def cap_unknown(i):
        return latin_at(i) and ws[i].group(0)[0].isupper() and not known(ws[i].group(0))
    for i, m in enumerate(ws):
        w = m.group(0)
        if not LAT.search(w): continue
        inq = any(a <= m.start() < b for a, b in spans)
        if CYR.search(w):
            if re.fullmatch(r"[IVX]+[А-ЯЂЈЉЊЋЏ][а-я]*", w) or re.search(r"[qwxyQWXY]", w): kept[w] += 1; continue
            new = cyrillic.cyr(w.replace("дž", "џ").replace("Дž", "Џ"))
        else:
            # a single capital stays (a Roman numeral, a list's or an annex's mark) but for a word that opens a
            # sentence in Latin ("U skladu…", "S obzirom…")
            nxt = ws[i + 1].group(0) if i + 1 < len(ws) else ""
            single = len(w) == 1 and w.isupper() and not (w in "UOSKAI" and re.fullmatch(r"[a-zčćžšđ]+", nxt) and w != "I")
            acro = w.isupper() and len(w) > 1
            if w in FOREIGN or single or (inq and notes) or re.search(r"[a-zčćžšđ][A-Z]", w): kept[w] += 1; continue
            if mostly_latin:
                if (acro and acronym_latin(w)) or (w[0].isupper() and not acro and not known(w) and (cap_unknown(i-1) or cap_unknown(i+1))):
                    kept[w] += 1; continue
            else:
                # the run of Latin words this one is in: made Cyrillic whole when every word of it is Serbian
                # (known in Cyrillic, no acronym, nothing FOREIGN), else kept whole (a name: UniCredit Bank Srbija)
                a = i
                while latin_at(a - 1): a -= 1
                b = i
                while latin_at(b + 1): b += 1
                run = [ws[j].group(0) for j in range(a, b + 1)]
                serbian = all(x not in FOREIGN and not (x.isupper() and len(x) > 1) and not re.search(r"[qwxyQWXY]|[a-z][A-Z]", x)
                              and (known(x) or len(x) == 1) for x in run) and not all(len(x) == 1 for x in run)
                if acro or inq or not serbian: kept[w] += 1; continue
            new = cyrillic.cyr(w)
            if w == "h": new = "ч" if re.search(r"\d\s?$", t[:m.start()]) else w
        if new == w: continue
        log[(w, new)] += 1
        out.append(t[last:m.start()] + new); last = m.end()
    return "".join(out) + t[last:]
def go(o, p, notes):
    global n_texts
    if isinstance(o, str):
        if p.endswith(SKIP) or "citat" in p or not LAT.search(o): return o
        new = conv(o, notes); n_texts += new != o; return new
    if isinstance(o, dict): return {k: go(v, f"{p}/{k}", notes) for k, v in o.items()}
    if isinstance(o, list): return [go(v, f"{p}/{i}", notes) for i, v in enumerate(o)]
    return o
nf = 0
for f, raw in raws.items():
    d = json.loads(raw); new = go(d, "", "summaries" not in str(f))
    if new != d:
        nf += 1
        if "--apply" in sys.argv:
            f.write_text(json.dumps(new, ensure_ascii=False, indent=1) + ("\n" if raw.endswith("\n") else ""), encoding="utf-8")
print(n_texts, "texts in", nf, "files;", sum(log.values()), "words made Cyrillic; kept Latin:", sum(kept.values()))
print("KEPT:", kept.most_common(70))
print("CAPS CONVERTED:", [(a, b, n) for (a, b), n in log.most_common() if a[0].isupper()][:90])
