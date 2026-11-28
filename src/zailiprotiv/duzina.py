"""How long a model's sentences and paragraphs are (29 Nov 2026, the maintainer: "2 može", of a rule for every
model-written text on the site: a sentence up to 25 words, a paragraph up to 5 sentences).

The rule goes to the model as its own part of the prompt (`RULE`), apart from the rules a text's fingerprint is made
of, so adding it marks no existing text as stale: nothing is written again for it. When a text is written, `over`
says which sentences and paragraphs are longer; the writer asks once more with that, and keeps the second answer
with a warning in the run's log if it is still long. Never a cut: a verbatim quote is not counted and never
shortened (principle 6)."""
from __future__ import annotations

import re

WORDS, SENTENCES = 25, 5
RULE = ("Dužina: rečenica ima najviše 25 reči, pasus najviše 5 rečenica; dužu rečenicu podeli na dve. "
        "Doslovni navodi se ne skraćuju i ne broje.")
RULE_CYR = ("Дужина: реченица има највише 25 речи, пасус највише 5 реченица; дужу реченицу подели на две. "
            "Дословни наводи се не скраћују и не броје.")

_QUOTE = re.compile(r"„[^“”\"]*[“”\"]|\"[^\"]*\"|«[^»]*»")
# a sentence ends at . ! ? … followed by a space and a capital (Latin or Cyrillic) or a quote; not after a number with a
# dot ("17. novembra") or a one-letter initial
_END = re.compile(r"(?<!\b\d)(?<!\b\d\d)(?<!\b\w)[.!?…]+(?=\s+[„\"«(]?[A-ZČĆŽŠĐА-ЯЂЈЉЊЋЏ])")


def sentences(paragraph: str) -> list[str]:
    text = _QUOTE.sub(" Q ", paragraph)  # a quote counts as one word, whatever its length
    return [s.strip() for s in _END.split(text) if s.strip()]


def words(sentence: str) -> int:
    return len([w for w in re.split(r"\s+", sentence) if re.search(r"\w", w)])


def over(texts: list[str]) -> list[str]:
    """What is longer than the rule, as notes the model can act on (in Latin; Cyrillic texts are quoted as written)."""
    out = []
    for t in texts:
        for para in [p for p in re.split(r"\n\s*\n", t or "") if p.strip()]:
            ss = sentences(para)
            if len(ss) > SENTENCES:
                out.append(f"pasus ima {len(ss)} rečenica (najviše {SENTENCES}): „{para.strip()[:60]}…“")
            for s in ss:
                n = words(s)
                if n > WORDS:
                    out.append(f"rečenica ima {n} reči (najviše {WORDS}): „{s[:60]}…“")
    return out


def fields(obj: dict, keys: tuple[str, ...]) -> list[str]:
    """The texts of a reply's fields: a string, or a list of strings (each its own paragraph)."""
    got = []
    for k in keys:
        v = obj.get(k) if isinstance(obj, dict) else None
        if isinstance(v, str):
            got.append(v)
        elif isinstance(v, list):
            got += [x if isinstance(x, str) else str((x or {}).get("tekst", "")) for x in v]
    return got


def judge(state, kind: str, name: str, texts: list[str]) -> list[str]:
    """For a batch's reply: what to refuse it with, so the next run asks once more with these notes (batch.messages);
    or nothing, with a warning in the log, when it is fine or was already asked once (`state` holds that)."""
    found = over(texts)
    if not found:
        return []
    if state is not None and state.refused(kind, name) is None:
        return ["dužina: " + x for x in found]
    print(f"  {name}: kept, still long: " + "; ".join(found)[:300])
    return []
