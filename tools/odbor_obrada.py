"""A committee's sitting, a public hearing or a press conference, read once it is over (2 Dec 2026; the maintainer, 1 Dec:
"potrebna nam je obrada stvari koje ljudi govore i ko govori / voleo bih summary da radimo za sve odbore", and "za
odbore ne bih radio preko placenog modela konstantu analizu nego samo na kraju rada odbora bi napravili summary iz
whispera"). The same steps for every committee and every event, run on the maintainer's computer:

    PYTHONUTF8=1 python tools/odbor_obrada.py obradi <sitting id> --izlaz <folder> [--saziv 15] [--glasovi <npz>]
    PYTHONUTF8=1 python tools/odbor_obrada.py obradi --snimak <mp4 url> --naslov <title> --dan <day> --izlaz <folder>
    PYTHONUTF8=1 python tools/odbor_obrada.py proveri <folder>/<id>
    PYTHONUTF8=1 python tools/odbor_obrada.py upisi <folder>/<id> --id odbor-<id> [--snimak <mp4>]
    PYTHONUTF8=1 python tools/odbor_obrada.py danas <day> --izlaz <folder> [--saziv 15]

`obradi`, for each recording of the sitting (the broadcaster's archive, `odbori.json`):
1. its sound, taken once (ffmpeg reads the file once; the picture is not kept): `<file>.wav`, 16 kHz mono;
2. written down by Whisper on the graphics card, the live service's own server (`zvuk_dana.on_card`, ten minutes at a
   time), only while the hall is not sitting: before every piece the live page's state (`STANJE_URL`) must say
   "nema_prenosa", else it waits; `<file>.jsonl`, as zvuk_dana writes it;
3. the voice's windows (ERes2Net, as `lice_glas.glas`, in pieces of the sound), cut where the voice changes
   (`komadi.pieces`), and each piece given who speaks by three steps (`whom`): a name only when the chair's words
   give the floor to that MP (`hronika.floor`) and the voice says the same; otherwise a role; otherwise nothing;
4. what a model needs to write the summary (`paket.md`: the rule, the Assembly's text, the transcript by pieces with
   their roles) and a list for checking each name by hand (`imena.md`, the second and a link to it).
The voice's windows and the sound are deleted at the end (`--zadrzi` keeps them); nothing is published.

The summary (`sazetak.json`) is written by a model from `paket.md` by the rule in PRAVILO, no paid API; `proveri`
checks it against the rule. `danas` lists the day's events, the hall first, then by the hour, one line each with its
summary and links (`danas.md`)."""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
import urllib.parse
import urllib.request
import wave
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "src"), str(REPO / "live")]
from uzivo import hronika, names  # noqa: E402
from zailiprotiv.translit import latin  # noqa: E402

RATE = 16000
PIECE = 600.0  # seconds of sound written down at a time (zvuk_dana.PIECE)
VOICE_CHUNK = 600.0  # seconds of sound read at a time for the voice's windows
WIN, HOP = 3.0, 1.5  # the voice's window and step (lice_glas)
STANJE_URL = os.environ.get("STANJE_URL", "http://127.0.0.1:8000/stanje.json")
FREE = "nema_prenosa"  # the live page's state while no sitting of the hall is broadcast
LEAST_PIECE = 4.5  # seconds: a piece cut where the floor was given, shorter than this, is too little of a voice
BEFORE, AFTER = 45.0, 12.0  # seconds before a piece and into it in which the chair's words give it its speaker (ko.py)
MEMBER_ROLES = ("član", "zamenik člana", "predsednik", "zamenik predsednika")
CHAIR_ROLES = ("predsednik", "zamenik predsednika")  # never named by voice, as the hall's presiding officers
# The chair's own words: opening, giving the floor, putting to the vote, moving on, closing (hronika.RULES' verbs)
_CHAIR = re.compile(r"otvaram|zaključujem|zaključuj\w* (sednic|rasprav|pretres)|reč ima|ima reč|dajem reč|izvolite|"
                    r"prelazimo na|stavljam na glasanje|konstatujem|dnevni red|dnevnog reda|ko je za|ko je protiv|da li (?:se )?neko (?:želi|javlja)")
# A guest's role as the chair says it when giving the floor (never a name: guests are never named by voice)
_GUEST = [(re.compile(rx), role) for rx, role in (  # the first that fits
    (r"državn\w* sekretar\w*", "državni sekretar"),
    (r"pomoćni\w* ministr\w*", "pomoćnik ministra"),
    (r"predstavni\w* predlagač\w*", "predstavnik predlagača"),
    (r"predstavni\w* (?:ministarstv|vlad)\w*", "predstavnik Vlade"),
    (r"zaštitni\w* građana", "Zaštitnik građana"),
    (r"ministar\w*|ministark\w*|ministr\w*", "ministar"),  # after "pomoćnik ministra", "predstavnik ministarstva"
    (r"poverenik\w*|poverenic\w*", "poverenik"),
    (r"guverner\w*", "guverner"),
    (r"direktor\w*|direktork\w*", "direktor"),
)]
_FLOOR_WORDS = re.compile(r"reč ima|ima reč|dajem reč|reč dajem|izvolite|sledeći je|sledeća je")


# --- the outside -------------------------------------------------------------------------------------------------

def hall_free(url: str = STANJE_URL) -> bool:
    """Whether the hall is not being broadcast now: the live page's own state. Not answering is not free."""
    try:
        with urllib.request.urlopen(url, timeout=5) as r:
            return json.loads(r.read()).get("stanje") == FREE
    except Exception:
        return False


def wait_free(log) -> float:
    """Waits while the hall sits; the seconds waited."""
    t0 = time.time()
    while not hall_free():
        log("sala zaseda ili stanje ne odgovara: čekam 5 min")
        time.sleep(300)
    return time.time() - t0


def ffmpeg() -> str:
    if os.environ.get("FFMPEG"):
        return os.environ["FFMPEG"]
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        return "ffmpeg"


def size(url: str) -> int:
    req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "Mozilla/5.0 (zailiprotiv.rs)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return int(r.headers.get("Content-Length") or 0)


def sound(url: str, wav: Path) -> None:
    """The recording's sound, read once (the picture is not kept)."""
    if wav.exists():
        return
    part = wav.with_suffix(".part.wav")
    subprocess.run([ffmpeg(), "-v", "error", "-y", "-user_agent", "Mozilla/5.0 (zailiprotiv.rs)", "-i", url, "-vn",
                    "-ac", "1", "-ar", str(RATE), str(part)], check=True)
    part.replace(wav)


def transcript(wav: Path, lines: Path, prompt: str, log) -> float:
    """zvuk_dana's loop, a piece at a time on the card, each only while the hall is not sitting; seconds waited."""
    from uzivo import zvuk_dana
    url = os.environ.get("WHISPER_URL", "http://127.0.0.1:8178").rstrip("/")
    done = lines.with_suffix(".done")
    if done.exists():
        return 0.0
    waited, last = 0.0, 0.0
    lines.write_text("", encoding="utf-8")
    with wave.open(str(wav)) as w:
        total = w.getnframes() / RATE
        while last < total:
            waited += wait_free(log)
            w.setpos(int(last * RATE))
            got = zvuk_dana.on_card(url, w.readframes(int(PIECE * RATE)), last, prompt)
            with open(lines, "a", encoding="utf-8") as f:
                for line in got:
                    f.write(json.dumps(line, ensure_ascii=False) + "\n")
            last += PIECE
    done.write_text("")
    return waited


def windows(wav: Path, dest: Path, model: str) -> int:
    """The voice's windows, as lice_glas.glas makes them, the sound read in pieces: a window with some voice in it (half
    its tenths of a second over four times the quietest fifth of the whole) gives its 512 numbers."""
    import numpy as np
    import sherpa_onnx
    if dest.exists():
        return int(len(np.load(dest)["t"]))
    ex = sherpa_onnx.SpeakerEmbeddingExtractor(sherpa_onnx.SpeakerEmbeddingExtractorConfig(model=model, num_threads=2))
    tenth = RATE // 10
    with wave.open(str(wav)) as w:
        n = w.getnframes()
        loud = []
        while True:  # the loudness of each tenth of a second, the whole file, a piece at a time
            raw = w.readframes(int(VOICE_CHUNK * RATE))
            if not raw:
                break
            x = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
            x = x[: len(x) // tenth * tenth].reshape(-1, tenth)
            loud.append(np.sqrt((x ** 2).mean(1)))
        loud = np.concatenate(loud) if loud else np.zeros(0)
        floor = float(np.percentile(loud, 20)) if len(loud) else 0.0
        ts, feats = [], []
        for start in np.arange(0, n / RATE - WIN, HOP):
            a = int(start * 10)
            if (loud[a:a + int(WIN * 10)] > 4 * floor).mean() < 0.5:  # mostly silence or the room's noise
                continue
            w.setpos(int(start * RATE))
            x = np.frombuffer(w.readframes(int(WIN * RATE)), np.int16).astype(np.float32) / 32768
            s = ex.create_stream()
            s.accept_waveform(RATE, x)
            s.input_finished()
            e = np.array(ex.compute(s), np.float32)
            ts.append(start)
            feats.append(e / (np.linalg.norm(e) + 1e-9))
    np.savez_compressed(dest, t=np.array(ts, np.float32), feat=np.array(feats, np.float32).reshape(-1, 512))
    return len(ts)


# --- who is who --------------------------------------------------------------------------------------------------

def site_slug(text: str) -> str:
    """An MP's address on the site (site.slug, without the site's packages)."""
    import unicodedata
    t = unicodedata.normalize("NFKD", latin(text).lower().replace("đ", "dj"))
    return "-".join(re.findall(r"[a-z0-9]+", "".join(c for c in t if not unicodedata.combining(c))))[:80] or "x"


def site_name(name: str) -> str:
    """"АБРАМОВИЋ НЕНАД" → "Abramović Nenad", as the site writes an MP in lists."""
    return " ".join(w[:1].upper() + w[1:].lower() for w in latin(name).split())


def roster(conv: str) -> list:
    """The convocation's MPs as hronika.floor takes them, their address on the site as the voices are kept."""
    members = json.loads((REPO / "data" / conv / "members.json").read_text(encoding="utf-8"))["members"]
    out = []
    for m in members:
        n = site_name(m["name"])
        out.append(names.Person(names.person_key(n), n, site_slug(n)))
    return out


def committee(conv: str, bodies: list[str]) -> dict[str, str]:
    """The committee's members (members, deputies, its chair and deputy chair): address → role, Latin."""
    offices = json.loads((REPO / "data" / conv / "offices.json").read_text(encoding="utf-8"))["offices"]
    want = {latin(b) for b in bodies}
    return {site_slug(site_name(o["name"])): latin(o["role"]).lower() for o in offices
            if o.get("kind") == "committee" and latin(o["body"]) in want}


# Where a sitting opens and closes in a transcript, and which body it is (2 Dec 2026, the conductor: the transcript
# gives the boundary and the body, the channel's title and the calendar only confirm; the title named the foreign
# affairs committee not once while it sat). Whole words, with the variants Whisper writes; a body only when it fits
# exactly one of the list, else "nepoznato", never a guess.
# "otvaram", "otvoram", "otvarам" (Whisper), then within a few words "sednicu" / "sjednicu" / "srednicu"
_OPEN = re.compile(r"\b(?:ot\s?v[ao]r\s?a\s?m|otvorim|otvorio\s+sam)\b(?:\W+\w+){0,4}?\W+(?:s[rj]?ednic[ua]|sjednic[ua]|sedmic[ua])\b", re.I)
_CLOSE = re.compile(r"\b(?:zaključ\s?uj\s?em[o]?|zatvar\s?am|završav\s?am)\b(?:\W+\w+){0,5}?\W+(?:s[rj]?ednic[ua]|sjednic[ua]|sedmic[ua])\b",
                    re.I)
_BODY_AFTER = re.compile(r"\b(?:odbora?|pododbora?|komisij[ae])\s+za\s+((?:\w+[\s,\-]*){1,14})", re.I)


def _body_words(s: str) -> list[str]:
    return [w for w in re.findall(r"[^\W\d_]+", s.lower()) if len(w) > 2]


def _body_stem(w: str) -> str:
    return w[:max(4, len(w) - 2)]


def body_named(said: str, bodies: list[str]) -> str:
    """The one body of `bodies` (Latin names, "Odbor za ...") whose words after "za" the phrase names; "" for none or
    for more than one. Words compared by stem (Whisper: "infrastrukturu", "telekomunikaciju")."""
    m = _BODY_AFTER.search(said)
    if not m:
        return ""
    heard = re.sub(r"[\W\d_]+", "", m.group(1).lower())  # Whisper splits a word ("zd ravlje"): read it joined
    fits = []
    for b in bodies:
        own = _body_words(b.split(" za ", 1)[-1])
        if not own:
            continue
        hit = sum(1 for w in own if _body_stem(w) in heard)  # a stem inside the joined words
        if hit == len(own) or (hit >= 2 and hit >= 0.75 * len(own)):  # every word, or nearly with long names
            fits.append((hit / len(own), b))
    if not fits:
        return ""
    fits.sort(reverse=True)
    if len(fits) > 1 and fits[0][0] == fits[1][0]:
        return ""
    return fits[0][1]


def boundaries(lines: list[dict], bodies: list[str]) -> list[dict]:
    """[{"od", "vrsta": "otvaranje" | "zatvaranje", "telo"}] in order: an opening's body or "nepoznato", a closing's body
    or "" (a closing names it only to help where no opening was heard). A line and
    the next are read together, as Whisper cuts a sentence across lines."""
    out = []
    for i, ln in enumerate(lines):
        text = ln["tekst"] + " " + (lines[i + 1]["tekst"] if i + 1 < len(lines) else "")
        own = ln["tekst"]
        if (m := _OPEN.search(own)) or (m := _OPEN.search(text)):
            if m.start() < len(own):
                wide = text + " " + (lines[i + 2]["tekst"] if i + 2 < len(lines) else "")  # a long name runs on
                body = body_named(wide[m.start():], bodies) or "nepoznato"
                if not out or out[-1]["vrsta"] != "otvaranje" or out[-1]["telo"] != body:
                    out.append({"od": ln["od"], "vrsta": "otvaranje", "telo": body})
                continue
        if (m := _CLOSE.search(text)) and m.start() < len(own):
            out.append({"od": ln["od"], "vrsta": "zatvaranje", "telo": body_named(text[m.start():], bodies)})
    return out


def bodies(conv: str) -> list[str]:
    """The convocation's committees, Latin, as offices.json names them."""
    offices = json.loads((REPO / "data" / conv / "offices.json").read_text(encoding="utf-8"))["offices"]
    return sorted({latin(o["body"]) for o in offices if o.get("kind") == "committee" and o.get("body")})


def text_between(lines: list[dict], a: float, b: float) -> str:
    return " ".join(x["tekst"] for x in lines if x["do"] > a and x["od"] < b)


def guest_role(text: str) -> str:
    """The guest's role the chair names after giving the floor ("reč ima državni sekretar …"), or ""."""
    low = " ".join(latin(text).lower().split())
    for m in _FLOOR_WORDS.finditer(low):
        after = low[m.end(): m.end() + 80]
        for rx, role in _GUEST:
            if rx.search(after):
                return role
    return ""


def chair_voice(found: list[dict], lines: list[dict]):
    """The chair's voice: the first piece in the chair's words (the chair opens every sitting), and every piece alike
    it, as one mean. None when no piece has the chair's words."""
    import numpy as np
    from uzivo.komadi import LIKE, unit
    seed = next((p for p in found if len(_CHAIR.findall(latin(text_between(lines, p["od"], p["do"])).lower())) >= 2), None)
    if seed is None:
        return None
    v = seed["v"]
    same = [p["v"] for p in found if float(p["v"] @ v) >= LIKE]
    return unit(np.mean(same, axis=0)) if same else v


def whom(piece: dict, said_before: str, own: str, people: list, refs: dict, members: dict[str, str], chair) -> dict:
    """Who speaks in a piece, by three steps, the same for every speaker:
    1. a name, only when the chair's words just before it give the floor to an MP (hronika.floor, the last given now)
       and the piece's voice is that MP's known voice, among the committee's members and that MP (komadi.whose),
       never the committee's chair or deputy chair (as the hall's presiding officers are never named by voice);
    2. a role: "predsedavajući" for the chair's voice, or for a piece no one was given the floor to that is in the
       chair's words (twice: opening, giving the floor, the vote, moving on; on a first sitting the chair changes); the guest's role the chair said giving the floor; "član odbora"
       for a member the chair gave the floor to, or whose voice it is, "narodni poslanik" for another MP so given it;
    3. nothing.
    Returns {"ime": address} or {"uloga": role} or {}, with "po": what said it."""
    from uzivo.komadi import LIKE, alike, whose
    v = piece["v"]
    given = hronika.floor(said_before, people, now_only=True)
    x = given[-1].slug if given else ""
    if x and x in refs and members.get(x) not in CHAIR_ROLES:
        cands = {k: r for k, r in refs.items() if k in members or k == x}
        if whose(alike(v, cands)) == x:
            return {"ime": x, "po": "najava i glas"}
    if chair is not None and float(v @ chair) >= LIKE:
        return {"uloga": "predsedavajući", "po": "glas predsedavajućeg"}
    if not piece.get("cut") and len(_CHAIR.findall(latin(own).lower())) >= 2:
        return {"uloga": "predsedavajući", "po": "reči predsedavajućeg"}
    role = guest_role(said_before)
    if role:
        return {"uloga": role, "po": "najava"}
    if x:
        return {"uloga": "član odbora" if x in members else "narodni poslanik", "po": "najava"}
    mine = whose(alike(v, {k: r for k, r in refs.items() if k in members}))
    if mine:
        return {"uloga": "član odbora", "po": "glas"}
    return {}


def floor_cuts(lines: list[dict]) -> list[float]:
    """Where a speaker begins because the chair gave the floor: after "izvolite" within twelve words of the phrase
    ("Reč ima narodni poslanik X. Izvolite."), else after the first word ending a sentence within eight, else four words
    on. The voice's pieces (komadi.pieces, set for the hall's long speeches) are cut there too: on a committee a turn
    is often shorter than the twenty seconds the voice compares on each side."""
    words = [w for x in lines for w in x.get("reci") or []]
    low = [latin(w[2]).lower() for w in words]
    out = []
    for i in range(len(words)):
        two = " ".join(low[i:i + 2])
        if not _FLOOR_WORDS.match(two) and not _FLOOR_WORDS.match(low[i]):
            continue
        if low[i].startswith("izvolite"):  # "X, reč. Izvolite." or the start of a turn already cut at its phrase
            if out and words[i][0] - out[-1] < 15:
                continue
            out.append(float(words[i][1]))
            continue
        ahead = range(i + 2, min(i + 14, len(words)))
        k = next((k for k in ahead if low[k].startswith("izvolite")), None)
        if k is None:
            k = next((k for k in ahead if k <= i + 9 and low[k][-1:] in ".!?"), min(i + 5, len(words) - 1))
        if not out or words[k][1] - out[-1] > 3:
            out.append(float(words[k][1]))
    return out


def speakers(lines: list[dict], t, f, people, refs, members) -> list[dict]:
    """The pieces of one file with who speaks: [{"od", "do", "ko": whom(...)}], in order. The pieces are the voice's
    (komadi.pieces), cut again where the chair gave the floor (floor_cuts); a piece from such a cut takes its speaker
    from the chair's words just before it, any other from the 45 s before it and its first 12 (ko.py)."""
    from uzivo.komadi import SHORT, pieces, voice
    cuts = floor_cuts(lines)
    found = []
    for a, b in pieces(t, f):
        edges = [a] + [c for c in cuts if a + LEAST_PIECE <= c <= b - LEAST_PIECE] + [b]
        for x, y in zip(edges, edges[1:]):
            v = voice(t, f, x, y)
            cut = x != a
            if v is not None and (y - x >= SHORT or (cut or x in cuts) and y - x >= LEAST_PIECE):
                found.append({"od": float(x), "do": float(y), "v": v, "cut": cut or any(abs(x - c) < 3 for c in cuts)})
    chair = chair_voice(found, lines)
    out = []
    for p in found:
        before = text_between(lines, p["od"] - 20, p["od"] + 1) if p["cut"] else text_between(lines, p["od"] - BEFORE, p["od"] + AFTER)
        own = text_between(lines, p["od"], p["do"])
        who = whom(p, before, own, people, refs, members, chair)
        out.append({"od": round(p["od"], 1), "do": round(p["do"], 1), "ko": who})
    return out


def holders(title: str, people: list) -> list:
    """The MPs a press conference's announcement names ("конференција за новинаре народне посланице Ане Брнабић"): the
    surname whole and the given name but its last letter (the title has them in the genitive)."""
    from uzivo.ispravke import fold
    said = [fold(w) for w in re.findall(r"[^\W\d_]+", latin(title))]
    out = []
    for p in people:
        *surname, given = [fold(w) for w in p.name.split()]
        stem = given[:max(2, len(given) - 1)]  # "Ana" in "Ane", "Nina" in "Nine"
        if surname and all(w in said for w in surname) and any(w.startswith(stem) for w in said):
            out.append(p)
    return out


def held_by(title: str) -> str:
    """The role of who holds it, as the announcement says: "poslanica", "poslanik", or "" (a group, the Speaker)."""
    low = latin(title).lower()
    return "poslanica" if "poslanice" in low else "poslanik" if "poslanika" in low else ""


def conference_speakers(t, f, refs: dict, named: list, role: str) -> list[dict]:
    """Who speaks at a press conference. The one who holds it is in the Assembly's announcement: with one MP named
    there, the voice of the longest piece and every piece alike it (komadi.LIKE) is theirs, the name as the Assembly
    writes it ("po": "najava"; "najava i glas" when their known voice agrees). Not taken when their known voice says
    the longest piece is someone else's (komadi.against): then "govornik", and nobody named (a voice alone names no
    one; 30 Nov 2026: the conference announced as Ana Brnabić's was spoken in another MP's voice). With more MPs named, a piece is one of them
    only where the voice says so among them (as on a committee); the others' (journalists') voices are never named."""
    import numpy as np
    from uzivo.komadi import LIKE, SHORT, against, alike, pieces, unit, voice, whose
    found = []
    for a, b in pieces(t, f):
        v = voice(t, f, a, b)
        if v is not None and b - a >= SHORT:
            found.append({"od": float(a), "do": float(b), "v": v})
    out = [{"od": round(p["od"], 1), "do": round(p["do"], 1), "ko": {}} for p in found]
    if not found:
        return out
    if len(named) == 1:
        who = named[0].slug
        seed = max(found, key=lambda p: p["do"] - p["od"])
        own = unit(np.mean([p["v"] for p in found if float(p["v"] @ seed["v"]) >= LIKE], axis=0))
        sims = alike(own, refs)
        heard = whose(sims) == who
        theirs = [p for p in found if float(p["v"] @ own) >= LIKE]
        ok = not against(who, sims, sum(p["do"] - p["od"] for p in theirs))
        for p, o in zip(found, out):
            if float(p["v"] @ own) >= LIKE:
                o["ko"] = ({"ime": who, "po": "najava i glas" if heard else "najava"} if ok
                           else {"uloga": "govornik", "po": "glas nije najavljenog"})
        return out
    mine = {p.slug: refs[p.slug] for p in named if p.slug in refs}
    for p, o in zip(found, out):
        who = whose(alike(p["v"], mine)) if mine else ""
        if who:
            o["ko"] = {"ime": who, "po": "najava i glas"}
    return out


def load_refs(path: Path | None) -> dict:
    """The MPs' known voices (the live service's /data/glasovi.npz, a copy): those known from glas.LEAST windows."""
    if not path or not path.exists():
        return {}
    import numpy as np
    from uzivo.komadi import unit
    z = np.load(path)
    least = 20  # glas.LEAST
    return {str(s): unit(v.astype(np.float64)) for s, v, n in zip(z["slugs"], z["vecs"], z["counts"]) if n >= least}


def tally(spoken: list[dict]) -> dict:
    """How many pieces, and seconds, got a name, a role, nothing."""
    out = {k: {"govora": 0, "sekundi": 0} for k in ("ime", "uloga", "nista")}
    for p in spoken:
        k = "ime" if "ime" in p["ko"] else "uloga" if "uloga" in p["ko"] else "nista"
        out[k]["govora"] += 1
        out[k]["sekundi"] += round(p["do"] - p["od"])
    return out


# --- the material for the summary --------------------------------------------------------------------------------

PRAVILO = """Pišeš sažetak jedne završene sednice odbora Narodne skupštine Srbije (ili javnog slušanja, ili konferencije).
Isto pravilo za svaki odbor, svaku grupu i svakog poslanika.

Izvori, samo ova dva, ništa iz sopstvenog znanja:
- OBJAVA: ono što je Skupština objavila (poziv sa dnevnim redom, tekst službe na strani sednice, zapisnik). Odluke,
  izbori, glasanja i ishodi pišu se SAMO iz objave. Imena u rečenici iz objave pišu se kako ih objava piše.
- PREPIS: automatski prepis snimka (Whisper), sa ulogom svakog govora. Iz prepisa se pišu samo TEME rasprave: o čemu
  se govorilo, šta je traženo ili predlagano, u opštim rečima. Prepis greši u rečima i imenima: nikad ga ne navodiš.

Pravila:
1. Dve do četiri rečenice, ukupno do 500 znakova. Prva kaže šta je sednica uradila (iz objave, ili iz dnevnog reda
   kad tekst službe još nema). Ako je bilo rasprave, jedna ili dve rečenice o temama, iz prepisa.
2. Bez navodnika i bez citata: automatski prepis nije citat. Bez reči koje ocenjuju (burno, oštro, važno, sporno,
   konačno, uspešno...), bez pridevskih ocena i bez nagađanja o namerama.
3. Imena: iz objave kako ih objava piše; iz prepisa samo govornik kome je u prepisu dato ime (stepen 1: najava
   predsedavajućeg i glas se slažu). Inače uloga: predsedavajući, član odbora, narodni poslanik, predstavnik Vlade,
   ministar... Gosta nikad po imenu iz prepisa. Ko je bio prisutan ne pišeš (bez prisustva). Govornik bez imena ne
   nosi ni grupu, listu, stranku ili stranu (vlast, opozicija), osim kao svoje reči: "jedan poslanik je rekao da dolazi
   sa druge izborne liste" (2. 12. 2026, dirigent: identitet bez stepena 1 ne nosi ni ime ni pripadnost).
4. Broj, datum ili naziv zakona samo ako stoji u objavi ili u prepisu.
5. Ishod glasanja i broj glasova samo iz objave (2. 12. 2026, dirigent: Whisper pogrešno čuje baš brojeve i
   imena). Iz prepisa nikad broj glasova (za, protiv, uzdržan) ni "jednoglasno"; sme "bez rasprave", "predlagači su
   naveli ...", "izabrani predsednik je rekao ...".
6. Ako sednica nije imala raspravu (samo predsedavajući, glasanje bez reči), to se kaže kratko, bez rečenice iz prepisa.
7. Jezik: srpski, latinica, ijekavica nikad; vreme prošlo ("Odbor je izabrao ..."), bez prvog lica.

Odgovor je JSON, ništa drugo:
{"recenice": [{"tekst": "...", "izvor": "objava"}, {"tekst": "...", "izvor": "prepis"}]}
"""

PRAVILO_KONF = """Pišeš sažetak jedne konferencije za novinare u Narodnoj skupštini Srbije. Isto pravilo za svaku grupu i svakog
poslanika, bez obzira ko drži konferenciju.

Izvori, samo ova dva, ništa iz sopstvenog znanja:
- OBJAVA: najava Skupštine (ko drži konferenciju, kada). Odatle samo ko i kada; ime kako ga Skupština piše.
- PREPIS: automatski prepis snimka (Whisper), sa onim ko govori. Iz prepisa se piše o čemu je govoreno.

Pravila:
1. Dve do četiri rečenice, ukupno do 500 znakova. Prva kaže ko je održao konferenciju (iz objave); ostale o čemu je
   govoreno (iz prepisa): teme, šta je tvrđeno, traženo ili najavljeno, pripisano govorniku (X je rekla da ...).
2. Bez navodnika i bez citata: automatski prepis nije citat. Teške reči govornika se ne ublažavaju, ali se ni ne
   stavljaju pod navodnike: prenose se pripisane govorniku. Bez sopstvenih ocena (burno, oštro, važno...), bez
   nagađanja o namerama; o tome da li je tvrdnja tačna ne pišeš ništa.
3. Imena: govornik po imenu samo kako ga Skupština piše u najavi; iz prepisa ime samo govornika kome je dato ime.
   Novinare i druge ne imenuješ. Imena koja govornik izgovori (koga kritikuje, koga pominje) ostaju, ako su u prepisu.
4. Broj ili datum samo ako stoji u prepisu ili u najavi.
5. Jezik: srpski, latinica, ijekavica nikad; vreme prošlo, bez prvog lica.
6. Ako u prepisu glavni govornik ima ulogu „govornik“ (glas nije onoga koga najava imenuje), ne pišeš da je
   konferenciju održao poslanik iz najave: prva rečenica kaže samo da je konferencija bila najavljena kao njegova, a
   ko je govorio samo onako kako se u prepisu predstavlja (poslanička grupa, uloga), bez imena.

Odgovor je JSON, ništa drugo:
{"recenice": [{"tekst": "...", "izvor": "objava"}, {"tekst": "...", "izvor": "prepis"}]}
"""

_QUOTES = re.compile(r"[\"„“”«»‚‘’']")
_JUDGE = re.compile(r"\b(burn\w*|oštr\w*|žustr\w*|važn\w*|spor\w*|uspešn\w*|neuspešn\w*|skandal\w*|konačno|"
                    r"istorijsk\w*|kontroverzn\w*|žestok\w*|napet\w*)\b", re.I)


def check(summary: dict, objava: str, transcript_text: str, named: set[str]) -> list[str]:
    """What a summary breaks of PRAVILO, in words; [] when it keeps it. A capitalised word not opening a sentence (a
    name, a body) must stand in the source its sentence names, or be one of the names given by step 1; so must every
    figure."""
    out = []
    sents = summary.get("recenice") or []
    if not 2 <= len(sents) <= 4:
        out.append(f"{len(sents)} rečenica (treba 2-4)")
    whole = " ".join(s.get("tekst", "") for s in sents)
    if len(whole) > 500:
        out.append(f"{len(whole)} znakova (do 500)")
    src = {"objava": latin(objava), "prepis": latin(transcript_text)}
    for i, s in enumerate(sents, 1):
        t, where = s.get("tekst", ""), s.get("izvor")
        if where not in src:
            out.append(f"{i}: izvor mora biti objava ili prepis")
            continue
        if _QUOTES.search(t):
            out.append(f"{i}: navodnici")
        if (m := _JUDGE.search(t)) and not (where == "prepis" and m.group(0).lower()[:5] in src["prepis"].lower()):
            out.append(f"{i}: ocena „{m.group(0)}“")  # unless the speaker said it (their words stand, attributed)
        base = (src[where] + " " + src["objava"]).lower() + " " + " ".join(named).lower()  # names as the Assembly writes them
        for k, w in enumerate(re.findall(r"[^\W\d_]+", t)):
            if k and w[:1].isupper() and w.lower()[:max(3, min(5, len(w) - 1))] not in base:  # the stem: names decline
                out.append(f"{i}: „{w}“ nije u izvoru ({where})")
        if where == "prepis" and (m := _AFFILIATION.search(t)) and not _OWN_WORDS.search(t[:m.start()]):
            out.append(f"{i}: pripadnost govornika („{m.group(0)}“) iz prepisa samo kao njegove reči")
        if where == "prepis" and (m := _TALLY.search(t)):
            out.append(f"{i}: ishod ili broj glasova iz prepisa („{m.group(0)}“): samo iz objave")
        for d in re.findall(r"\d+", t):
            if d not in src[where]:
                out.append(f"{i}: broj {d} nije u izvoru ({where})")
    return out


# a vote's outcome or count told from the transcript (PRAVILO 5): "jednoglasno", "bez glasova …", or a figure by "glas",
# "protiv", "uzdržan" (a bare "za" only after digits: "predložio za predsednika" is no count)
_NUMBER = (r"(?:\d+|jedan|jedna|dva|dve|tri|četiri|pet|šest|sedam|osam|devet|deset|jedanaest|dvanaest|trinaest|"
           r"četrnaest|petnaest|šesnaest|sedamnaest|osamnaest|devetnaest|dvadeset|svi|sva|nijedan|nijedna)")
# a speaker named by no step carries no group, list, party or side, but as his own words ("rekao je da dolazi sa …")
_AFFILIATION = re.compile(r"\b(?:poslaničk\w*\s+grup\w*|izborn\w*\s+list\w*|sa\s+(?:\w+\s+)?list\w*|iz\s+(?:\w+\s+)?list\w*|"
                          r"strank\w*|stranc\w*|opozicij\w*|opozicion\w*|vladajuć\w*)\b", re.I)
_OWN_WORDS = re.compile(r"\b(?:rek(?:ao|la)|nave(?:o|la)|istak(?:ao|la)|predstavi(?:o|la))\s+(?:je\s+)?(?:se\s+)?"
                        r"(?:da|kao)\b", re.I)
_TALLY = re.compile(r"jednoglasn|bez\s+glasova|\b" + _NUMBER + r"\s+(?:\w+\s+){0,2}?(?:glas|protiv|uzdrž)|\b\d+\s+za\b|"
                    r"\b(?:glasal\w*|protiv|uzdrž\w*)\s+(?:je\s+)?(?:bilo\s+)?" + _NUMBER + r"\b", re.I)

_PRESENT = re.compile(r"prisustvova|odsustvova|nisu prisustv", re.I)


def published(objava: str) -> str:
    """The Assembly's text in Latin, without the sentences on who came or not (the maintainer: "nemoj raditi to sa
    prisustvom")."""
    out = []
    for line in latin(objava).splitlines():
        if not _PRESENT.search(line):  # a line, not a sentence: "prof. dr" splits a sentence of names in two
            out.append(line)
    return "\n".join(out).strip()


def packet(meta: dict, objava: str, files: list[dict]) -> str:
    """paket.md: what the model reads, and nothing else."""
    objava = published(objava)
    out = [PRAVILO_KONF if meta.get("vrsta") == "konferencija" else PRAVILO, "\n---\n", f"Sednica: {meta['naslov']}", f"Dan: {meta['dan']}", "", "OBJAVA:", objava.strip() or "(nema)",
           "", "PREPIS (automatski; uloga govora u zagradi):"]
    for x in files:
        for p in x["govori"]:
            who = p["ko"].get("ime") and f"ime: {p['ko']['ime']}" or p["ko"].get("uloga") or "?"
            out.append(f"[{clock(p['od'])}-{clock(p['do'])} | {who}] {text_between(x['prepis'], p['od'], p['do'])}")
    return "\n".join(out) + "\n"


def clock(s: float) -> str:
    s = int(s)
    return f"{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}"


# --- the commands ------------------------------------------------------------------------------------------------

def sitting(conv: str, sid: str) -> dict:
    d = json.loads((REPO / "data" / conv / "odbori.json").read_text(encoding="utf-8"))["sittings"][sid]
    return {"id": sid, "naslov": latin(d["title"]), "dan": d["day"], "snimci": d["recordings"], "url": d["url"],
            "tela": [b["name"] for b in d["bodies"]], "strane": [b["page"] for b in d["bodies"] if b.get("page")],
            "dokumenta": d["documents"], "zakoni": d.get("bills", [])}


def event(conv: str, eid: str) -> dict:
    """A press conference (or another event) as the Assembly's calendar lists it, with its recording if tied."""
    e = json.loads((REPO / "data" / conv / "kalendar.json").read_text(encoding="utf-8"))["events"][eid]
    title = latin(e["title"])
    return {"id": eid, "vrsta": e.get("kind", ""), "naslov": title[:1].upper() + title[1:], "dan": e["day"],
            "sat": e.get("when", ""), "snimci": [e["recording"]] if e.get("recording") else [], "url": "", "tela": [],
            "strane": [], "dokumenta": [{"kind": "najava", "url": e["document"]}] if e.get("document") else [],
            "zakoni": [], "youtube": e.get("youtube", ""), "mesto": latin(e.get("place", ""))}


def obradi(args) -> None:
    if args.dogadjaj:
        meta = event(args.saziv, args.dogadjaj)
        if args.snimak:
            meta["snimci"] = [args.snimak]
        if not meta["snimci"]:
            sys.exit(f"{args.dogadjaj}: kalendar nema snimak; --snimak <mp4>")
    elif args.id:
        meta = sitting(args.saziv, args.id)
    else:
        meta = {"id": Path(urllib.parse.urlsplit(args.snimak).path).stem, "naslov": args.naslov, "dan": args.dan,
                "snimci": [args.snimak], "url": "", "tela": args.telo or [], "strane": [], "dokumenta": [], "zakoni": []}
    out = Path(args.izlaz) / meta["id"]
    out.mkdir(parents=True, exist_ok=True)
    logf = open(out / "dnevnik.txt", "a", encoding="utf-8")

    def log(*a):
        line = time.strftime("%H:%M:%S ") + " ".join(str(x) for x in a)
        print(line, flush=True)
        logf.write(line + "\n")
        logf.flush()

    people = roster(args.saziv)
    members = committee(args.saziv, meta["tela"])
    named = holders(meta["naslov"], people) if meta.get("vrsta") == "konferencija" else []
    if named:
        members = {p.slug: "nosilac" for p in named}  # the names Whisper is told
    refs = load_refs(Path(args.glasovi) if args.glasovi else None)
    prompt_names = [" ".join(p.name.split()[-1:] + p.name.split()[:-1]) for p in people if p.slug in members]
    from uzivo import zvuk_dana
    prompt = (zvuk_dana.hint(out) + (" Govore: " + ", ".join(prompt_names) + "." if prompt_names else ""))[:900]
    log("sednica", meta["id"], meta["naslov"], "| članova odbora:", len(members), "| sa uzorkom glasa:",
        sum(1 for k in members if k in refs))
    times, files, got_bytes = {"zvuk": 0.0, "prepis": 0.0, "cekanje": 0.0, "glas": 0.0, "ko": 0.0}, [], 0
    for url in meta["snimci"]:
        name = url.rsplit("/", 1)[1].removesuffix(".mp4")
        wav, lines, npz = out / f"{name}.wav", out / f"{name}.jsonl", out / f"{name}.glas.npz"
        t0 = time.time()
        if not wav.exists():
            got_bytes += size(url)
        sound(url, wav)
        times["zvuk"] += time.time() - t0
        with wave.open(str(wav)) as w:
            seconds = w.getnframes() / RATE
        log(name, f"zvuk {seconds / 60:.1f} min")
        t0 = time.time()
        times["cekanje"] += transcript(wav, lines, prompt, log)
        times["prepis"] += time.time() - t0
        said = [json.loads(x) for x in lines.read_text(encoding="utf-8").splitlines() if x.strip()]
        log(name, "prepis:", len(said), "redova")
        t0 = time.time()
        n = windows(wav, npz, args.model)
        times["glas"] += time.time() - t0
        log(name, "prozora glasa:", n)
        t0 = time.time()
        import numpy as np
        with np.load(npz) as z:
            z = {k: z[k] for k in z.files}  # read whole, so the file is closed and can be deleted
        if meta.get("vrsta") == "konferencija":
            spoken = conference_speakers(z["t"].astype(np.float64), z["feat"], refs, named, held_by(meta["naslov"]))
        else:
            spoken = speakers(said, z["t"].astype(np.float64), z["feat"], people, refs, members)
        times["ko"] += time.time() - t0
        files.append({"url": url, "sekundi": round(seconds), "prepis": said, "govori": spoken})
    times["prepis"] -= times["cekanje"]
    result = {"sednica": meta, "automatski": True, "snimci": [{"url": x["url"], "sekundi": x["sekundi"], "govori": x["govori"]}
                                                                for x in files],
              "zbir": tally([p for x in files for p in x["govori"]]),
              "vreme_s": {k: round(v) for k, v in times.items()}, "preuzeto_bajtova": got_bytes,
              "glasovi": {"clanova": len(members), "sa_uzorkom": sum(1 for k in members if k in refs)}}
    (out / "ko.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    objava = (out / "objava.txt").read_text(encoding="utf-8") if (out / "objava.txt").exists() else ""
    if meta.get("vrsta") == "konferencija" and not objava:  # the announcement: who and when
        objava = f"Najava Skupštine: {meta['naslov']}, {meta['dan']} u {meta['sat']}, {meta['mesto']}."
        if named:
            objava += " Narodni poslanik u najavi: " + ", ".join(
                " ".join(p.name.split()[-1:] + p.name.split()[:-1]) for p in named) + "."
        (out / "objava.txt").write_text(objava, encoding="utf-8")
    (out / "paket.md").write_text(packet(meta, objava, files), encoding="utf-8")
    rows = ["| Sekund | Snimak | Ime | Šta je predsedavajući rekao pre | Presuda |", "|---|---|---|---|---|"]
    for x in files:
        for p in x["govori"]:
            if "ime" in p["ko"]:
                before = " ".join(text_between(x["prepis"], p["od"] - BEFORE, p["od"] + AFTER).split()[-30:])
                rows.append(f"| {clock(p['od'])} | [snimak]({x['url']}#t={int(p['od'])}) | {p['ko']['ime']} | {before} |  |")
    (out / "imena.md").write_text(f"# Imena za ručnu proveru: {meta['naslov']}\n\n" + "\n".join(rows) + "\n", encoding="utf-8")
    log("zbir", json.dumps(result["zbir"], ensure_ascii=False), "| vreme", result["vreme_s"], "| preuzeto",
        f"{got_bytes / 1e9:.2f} GB")
    if not args.zadrzi:
        for x in files:
            name = x["url"].rsplit("/", 1)[1].removesuffix(".mp4")
            for suffix in (".wav", ".glas.npz"):
                (out / f"{name}{suffix}").unlink(missing_ok=True)
        log("obrisani zvuk i prozori glasa")


def faults_of(folder: Path) -> list[str]:
    """What the summary in a sitting's folder breaks of its rule (`check`), its sources read from the folder."""
    ko = json.loads((folder / "ko.json").read_text(encoding="utf-8"))
    summary = json.loads((folder / "sazetak.json").read_text(encoding="utf-8"))
    objava = (folder / "objava.txt").read_text(encoding="utf-8") if (folder / "objava.txt").exists() else ""
    said = ""
    for f in sorted(folder.glob("*.jsonl")):
        said += " ".join(json.loads(x)["tekst"] for x in f.read_text(encoding="utf-8").splitlines() if x.strip())
    named = {p["ko"]["ime"] for x in ko["snimci"] for p in x["govori"] if "ime" in p["ko"]}
    named_words = {w for s in named for w in s.split("-")}
    return check(summary, published(objava) + " " + ko["sednica"]["naslov"], said, named_words)


def proveri(args) -> None:
    faults = faults_of(Path(args.folder))
    print("\n".join(faults) if faults else "u redu")
    sys.exit(1 if faults else 0)


def kept(folder: Path, sid: str, snimak: str = "", today: str = "") -> dict:
    """A summary as the site keeps it (data/<N>/odbori-sazeci/<id>.json; dan_skupstine reads it): the sentences and their
    sources only, never the transcript, who spoke or who came. `snimak`: the recording, when the sitting's page does
    not list it yet."""
    ko = json.loads((folder / "ko.json").read_text(encoding="utf-8"))
    summary = json.loads((folder / "sazetak.json").read_text(encoding="utf-8"))
    out = {"id": sid, "dan": ko["sednica"]["dan"], "napisano": today or time.strftime("%Y-%m-%d"), "automatski": True,
           "recenice": [{"t": x["tekst"], "izvor": x["izvor"]} for x in summary["recenice"]]}
    if snimak:
        out["linkovi"] = {"snimak": snimak}
    return out


def upisi(args) -> None:
    """A checked summary into the site's data: odbor-<the Assembly's sitting id> for a committee's sitting."""
    folder = Path(args.folder)
    faults = faults_of(folder)
    if faults:
        sys.exit("ne upisujem, sažetak krši pravilo:\n" + "\n".join(faults))
    dest = REPO / "data" / args.saziv / "odbori-sazeci" / f"{args.id}.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(kept(folder, args.id, args.snimak or ""), ensure_ascii=False, indent=1) + "\n",
                    encoding="utf-8")
    print(dest)


def hour_of(s: dict, kal: dict) -> str:
    """When a sitting began: the Assembly's calendar's hour for that day and body ("12.40"), else the hour in the
    recording's name (odbor2026113013), else ""."""
    bodies = [latin(b["name"]).lower().split(" ", 1)[-1] for b in s["bodies"]]  # "za ..." (the calendar says "Odbora za")
    for e in kal.values():
        if e["day"] == s["day"] and e.get("kind") == "odbor" and any(b in latin(e["title"]).lower() for b in bodies):
            return e.get("when") or ""
    m = next((m for u in s["recordings"] if (m := re.search(r"\d{8}(\d{2})", u))), None)
    return f"{m.group(1)}.00" if m else ""


def danas(args) -> None:
    """The day's list: the hall's day summary first, then each event by the hour, one line each."""
    conv, day = args.saziv, args.dan
    base = Path(args.izlaz)
    odbori = json.loads((REPO / "data" / conv / "odbori.json").read_text(encoding="utf-8"))["sittings"]
    kal = json.loads((REPO / "data" / conv / "kalendar.json").read_text(encoding="utf-8"))["events"]
    lines = [f"# Danas u Skupštini, {day}", ""]
    hall = REPO / "data" / conv / "sazetak" / f"{day}.json"
    if hall.exists():
        d = json.loads(hall.read_text(encoding="utf-8"))
        lines += [f"- **Sala.** {d.get('kratko', '')} [dan na sajtu](https://zailiprotiv.rs/govornici/{day})", ""]
    items = []
    for sid, s in odbori.items():
        if s["day"] != day:
            continue
        items.append((hour_of(s, kal), sid, s))
    for eid, e in kal.items():  # press conferences: from the calendar, a line like any other, by the hour
        if e["day"] == day and e.get("kind") == "konferencija":
            docs = [{"kind": "najava", "url": e["document"]}] if e.get("document") else []
            yt = [f"https://www.youtube.com/watch?v={e['youtube']}"] if e.get("youtube") else []
            items.append((e.get("when") or "", eid, {"title": e["title"], "recordings": [e["recording"]] if e.get("recording") else [],
                                                     "url": "", "bodies": [], "documents": docs, "youtube": yt}))
    for hour, sid, s in sorted(items, key=lambda x: (tuple(int(n) for n in x[0].split(".")) if x[0] else (99,), x[1])):
        folder = base / sid if sid else None
        text = ""
        if folder and (folder / "sazetak.json").exists():
            text = " ".join(x["tekst"] for x in json.loads((folder / "sazetak.json").read_text(encoding="utf-8"))["recenice"])
        links = [f"[snimak]({u})" for u in s["recordings"]]
        if s["url"]:
            links.append(f"[obaveštenje]({s['url']})")
        links += [f"[strana odbora]({b['page']})" for b in s["bodies"] if b.get("page")]
        links += [f"[{x['kind']}]({urllib.parse.quote(x['url'], safe=':/')})" for x in s["documents"] if x["kind"] in ("poziv", "najava")]
        links += [f"[YouTube]({u})" for u in s.get("youtube", [])]
        links += [f"[zakon](https://zailiprotiv.rs/{b['page']})" for b in s.get("bills", []) if isinstance(b, dict) and b.get("page")]
        title = latin(s["title"])
        lines.append(f"- **{hour or '—'}** {title[:1].upper() + title[1:]}. {text or '_(sažetak nije napisan)_'} " + " · ".join(links))
    lines += ["", "_Sažeci su automatski: o čemu se govorilo iz automatskog prepisa, odluke i ko i kada iz objava Skupštine._"]
    (base / "danas.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(base / "danas.md")


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    o = sub.add_parser("obradi")
    o.add_argument("id", nargs="?")
    o.add_argument("--snimak")
    o.add_argument("--dogadjaj", help="a calendar event's id (kalendar.json): a press conference")
    o.add_argument("--naslov", default="")
    o.add_argument("--telo", action="append", help="the body as the Assembly names it, for its members (before odbori.json has the sitting)")
    o.add_argument("--dan", default="")
    o.add_argument("--izlaz", required=True)
    o.add_argument("--saziv", default="15")
    o.add_argument("--glasovi")
    o.add_argument("--model", default=os.environ.get("GLAS_MODEL", "/srv/modeli/glas.onnx"))
    o.add_argument("--zadrzi", action="store_true")
    p = sub.add_parser("proveri")
    p.add_argument("folder")
    u = sub.add_parser("upisi")
    u.add_argument("folder")
    u.add_argument("--id", required=True, help="odbor-<the Assembly's sitting id>")
    u.add_argument("--saziv", default="15")
    u.add_argument("--snimak", help="the recording, when the sitting's page does not list it yet")
    d = sub.add_parser("danas")
    d.add_argument("dan")
    d.add_argument("--izlaz", required=True)
    d.add_argument("--saziv", default="15")
    args = ap.parse_args()
    {"obradi": obradi, "proveri": proveri, "upisi": upisi, "danas": danas}[args.cmd](args)


if __name__ == "__main__":
    main()
