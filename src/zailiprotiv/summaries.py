"""Claude's summary of a bill's memorandum: what the proposer says the law is for, what it changes and what it costs.

The summary restates the proposer's own memorandum, attributed to the proposer, and adds nothing: no judgement, no
facts from elsewhere (docs/decisions/data.md, "Laws"). It is written once in Cyrillic, as all Serbian text on the site; the Latin
pages transliterate it. A summary is kept with the model that wrote it and a hash of the memorandum it read, and is
written again only when the memorandum changes.
"""

from __future__ import annotations

import hashlib

from zailiprotiv import duzina  # the length of sentences: its own part of the prompt, not in the fingerprint
import json
import os
import re

MODEL = os.environ.get("ZAILIPROTIV_MODEL", "claude-haiku-5-5")
# How much of each section the model reads: the reasons and effects matter most; the explanation of each article
# can be very long.
LIMITS = {"reasons": 12000, "explained": 8000, "funds": 3000, "effects": 12000, "urgency": 2000}
FIELDS = ("ukratko", "razlozi", "promene", "sredstva")
# For the laws that get a closer look (the most votes against): the memorandum nearly whole.
DEEP_LIMITS = {key: 60000 for key in LIMITS}

SYSTEM = """Ти си уредник јавног сајта који приказује законе Народне скупштине Србије. Пишеш сажетак образложења \
предлога закона: шта ПРЕДЛАГАЧ наводи као разлоге, шта закон мења и колико средстава је потребно.

Правила, без изузетка:
- Преносиш само оно што пише у датом образложењу. Не додајеш чињенице, бројке ни контекст са стране.
- Све приписујеш предлагачу („предлагач наводи“, „према образложењу“). Ништа не износиш као утврђену чињеницу.
- Не оцењујеш: без придева као што су добар, лош, важан, спорни, контроверзни, хитан (осим ако је реч о хитном \
поступку као процедури), без нагађања о последицама и без политичких оцена.
- Не помињеш странке, посланике ни личности, осим институција које образложење наводи.
- Пишеш српским језиком, ћирилицом, јасно и кратко, за грађанина без правног образовања. Без правничког жаргона \
где постоји обична реч.
- Ако образложење нешто не наводи, то поље остављаш празним (празан низ или празан текст). Не измишљаш.

Одговор је само JSON објекат, без иједне речи пре или после:
{"ukratko": "једна или две реченице: шта закон уређује, према предлагачу",
 "razlozi": ["до четири кратке тачке: разлози које предлагач наводи"],
 "promene": ["до пет кратких тачака: шта закон мења или уводи"],
 "sredstva": "једна реченица: шта предлагач наводи о потребним средствима из буџета"}"""


def material(law: dict, memo: dict, limits: dict | None = None) -> str:
    """What the model reads: the law's title and the memorandum's sections, each cut to its limit."""
    limits = limits or LIMITS
    parts = [f"Наслов закона: {law['title']}"]
    names = {"reasons": "Разлози за доношење", "explained": "Објашњење решења", "funds": "Финансијска средства",
             "effects": "Анализа ефеката", "urgency": "Разлози за хитан поступак"}
    for key, limit in limits.items():
        text = re.sub(r"[ \t]+", " ", memo.get("sections", {}).get(key, "")).strip()
        if text:
            parts.append(f"## {names[key]}\n{text[:limit]}")
    return "\n\n".join(parts)


def fingerprint(text: str) -> str:
    """What a summary was written from: the rules and the material. Not the model: a summary written in a Claude
    session is kept as long as the rules and the memorandum stay the same; its file still names who wrote it."""
    return hashlib.sha256((SYSTEM + "\n" + text).encode("utf-8")).hexdigest()


def record(law: dict, memo: dict, summary: dict, model: str, usage: dict | None = None, deep: bool = False) -> dict:
    """A summary file's content. The fingerprint is always the standard material's, so a deeper summary is kept
    as long as the memorandum and the rules stay the same; "depth" says which material it was written from."""
    return {"model": model, "fingerprint": fingerprint(material(law, memo)), "summary": summary,
            "usage": usage or {}, "law": law["title"], "depth": "deep" if deep else "standard"}


def parse(reply: str) -> dict:
    """The JSON object in the model's reply, with the expected fields only and of the expected types."""
    m = re.search(r"\{.*\}", reply, flags=re.S)
    if not m:
        raise ValueError("no JSON object in the reply")
    data = json.loads(m.group(0))
    out = {
        "ukratko": str(data.get("ukratko") or "").strip(),
        "razlozi": [str(x).strip() for x in data.get("razlozi") or [] if str(x).strip()][:4],
        "promene": [str(x).strip() for x in data.get("promene") or [] if str(x).strip()][:5],
        "sredstva": str(data.get("sredstva") or "").strip(),
    }
    if not out["ukratko"]:
        raise ValueError("empty summary")
    return out


# The script and dialect of a summary (9 Dec 2026, after a bill scanned twice, in Cyrillic and in Latin ijekavian,
# came back with "Javni tužilac i sud primjenjuju" inside the Cyrillic and "несразмјеран", "мјерила" beside ekavian).
_MIXED = re.compile(r"\w*(?:[а-яђјљњћџ][a-zčćžšđ]|[a-zčćžšđ][а-яђјљњћџ])\w*", re.I)  # one word, two scripts
_LATIN_RUN = re.compile(r"\b[a-zčćžšđ]+\b(?:[\s,;:]+\b[a-zčćžšđ]+\b){1,}", re.I)  # two Latin words in a row
_SMALL = {"i", "u", "na", "za", "se", "je", "od", "do", "sa", "o", "ili", "koji", "koja", "koje", "su", "da"}


def _SERBIAN_LATIN(run: str) -> bool:
    """A Latin run that is our own language, not a foreign name: our letters, our small words, or all lower case."""
    ws = re.findall(r"\w+", run)
    return bool(re.search(r"[čćžšđ]", run, re.I) or any(w in _SMALL for w in ws)
                or any(_ENDING.search(w) for w in ws))


# Serbian endings, which Latin and English terms ("status quo", "price cap", "lex specialis") do not have
_ENDING = re.compile(r"(?:ih|ima|ama|oga|ove|ova|nje|nja|osti|ske|skih|ski|ne|ni)$")
_NUMBERED = re.compile(r"^[IVX]+[а-яђјљњћџ]+$", re.I)


_IJE = re.compile(r"\b\w*(?:мјер|мјест|мјен|мјеш|дјел|дјеј|рјеш|вријем|пријед|ријеч|тијел|лијеп|бјеж|сјећ|"
                  r"обезбјеђ|услјед|умјест|примијен|примјен|примијењ|примјењ|захтјев|несразмјер|свјет)\w*|\b(?:цијен\w*|двије|обје|гдје|овдје|прије)\b",
                  re.I)


def script_errors(summary: dict) -> list[str]:
    """What is not in the site's script and dialect: Latin inside the Cyrillic and ijekavian forms, outside quotes
    (a verbatim quote is never changed). Notes the model can act on."""
    out = []
    for text in duzina.fields(summary, FIELDS):
        bare = duzina._QUOTE.sub(" ", text)
        for m in _MIXED.finditer(bare):
            if _NUMBERED.match(m.group(0)):  # a Roman numeral before Cyrillic: "IУз-95/2013", roads of "IБ" class
                continue
            out.append(f"писмо: реч „{m.group(0)}“ меша ћирилицу и латиницу")
        for m in _LATIN_RUN.finditer(bare):
            if not _SERBIAN_LATIN(m.group(0)):  # a foreign name ("Banca Intesa", "IPA III") stays as written
                continue
            out.append(f"писмо: латиница усред ћирилице: „{m.group(0)[:60]}“")
        for m in _IJE.finditer(bare):
            out.append(f"изговор: „{m.group(0)}“ је ијекавски, пиши екавски")
    return out


def summarize(law: dict, memo: dict, client=None) -> dict:
    """Ask the model for the summary of one bill's memorandum."""
    if client is None:
        import anthropic
        client = anthropic.Anthropic()
    text = material(law, memo)
    reply = client.messages.create(model=MODEL, max_tokens=1500, system=SYSTEM + "\n\n" + duzina.RULE_CYR,
                                   messages=[{"role": "user", "content": text}])
    answer = "".join(b.text for b in reply.content if getattr(b, "type", "") == "text")
    return record(law, memo, parse(answer), MODEL,
                  {"input": reply.usage.input_tokens, "output": reply.usage.output_tokens})
