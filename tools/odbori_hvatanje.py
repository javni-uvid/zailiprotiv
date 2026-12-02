"""The committees' sittings caught off the broadcaster's live streams, so that a sitting's summary needs no wait for the
archive (2 Dec 2026, the maintainer: "Može"; earlier: "za odbore ne bih radio preko placenog modela konstantu analizu
nego samo na kraju rada odbora bi napravili summary iz whispera"). A trial on 2 Dec measured it; the numbers are in
docs/decisions/recordings.md. Nothing of it runs live until the conductor puts it there.

For every channel of the broadcaster that shows a title (the logging's state on the branch `belezenje`), one ffmpeg
takes the sound only (the picture is neither decoded nor kept) into pieces of two minutes named by the wall clock of
their start. Then:

- each second's loudness says whether someone speaks (LOUD_DB over the quiet of the last ten minutes), at once, with no
  model: a channel is "sednica" from the chair's opening, or after SPEECH_TO_OPEN seconds of speech after a pause, and
  "pauza" from the chair's closing or after PAUSE_AFTER seconds with no speech (a sitting's longest silence on 2 Dec
  was 106 s, the pauses between sittings 569 and 600 s);
- a whole piece goes to the card's Whisper (the live service's own server) only while the hall is not broadcast: the
  hall always has the card first; a piece is sent with the last OVERLAP seconds of the one before, as Whisper can drop
  a piece's first words;
- the transcript, not the channel's title, says where a sitting opens and closes and which body it is
  (odbor_obrada.boundaries): on 2 Dec the foreign affairs committee sat a quarter of an hour under the title of the
  European integration committee, whose sitting was over;
- when a sitting ends (its closing and a minute of quiet, a pause, the next opening, or the stream's end), its sound is
  cut out, odbor_obrada.obradi makes its packet (who speaks, the transcript for the writer), the sound is deleted, and
  the packet is marked ready: `<out>/<name>/SPREMNO` and a line in `<out>/spremno.jsonl`. Who writes the summary is
  the maintainer's to choose; the process stops there and calls no paid service. `--pisac` names a command run with the
  packet's folder, none by default.

What the live page could read instead of the title: `<out>/odbori-uzivo.json`, rewritten every STATE_EVERY seconds:
{"procitano", "kanali": {channel: {"stanje": "sednica" | "pauza", "od" (HH:MM:SS), "telo" (Latin; "nepoznato" when the
transcript's words fit no one body; "" before an opening is heard), "potvrda" ("prepis", "zvuk", ""),
"poslednji_govor_pre" (seconds, or null), "naslov"}}}.

  PYTHONUTF8=1 python tools/odbori_hvatanje.py --izlaz <folder> [--do 22:00] [--glasovi <npz> --model <onnx>]
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import json
import math
import os
import shutil
import subprocess
import sys
import time
import urllib.request
import wave
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "tools"), str(REPO / "live"), str(REPO / "src")]

import odbor_obrada as tool  # noqa: E402

RATE = 16000
SEG = 120  # seconds a piece
OVERLAP = 10  # seconds of the piece before sent with a piece
RETRIES = 3  # after a break: wait RETRY_WAIT, then at most this many tries; none after the chair's closing
RETRY_WAIT = 30
READ_EVERY = 120  # the channels' titles
AGAIN_AFTER = 600  # a channel whose stream stopped or never came, under the same title, is tried again after this
STATE_EVERY = 10
PAUSE_AFTER = 180  # seconds with no speech: a pause
QUIET_AFTER_CLOSE = 60  # after the chair's closing, this much quiet ends the sitting
SPEECH_TO_OPEN = 20  # seconds of speech after a pause open a sitting no opening was heard for
LOUD_DB = 12.0
FLOOR_WINDOW = 600  # seconds of loudness the quiet is measured over
CHANNELS_URL = os.environ.get("ODBORI_KANALI_URL",
                              "https://raw.githubusercontent.com/javni-uvid/zailiprotiv/belezenje/stanje.json")


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def channels(st: dict) -> dict[str, tuple[str, str]]:
    """{channel's name: (stream, title)} of the channels that show a title and have a known stream."""
    from uzivo import odbori
    return {ch: (odbori.STREAMS[ch], v[0]) for ch, v in (st.get("channels") or {}).items()
            if ch in odbori.STREAMS and v and v[0]}


def read_channels() -> dict[str, tuple[str, str]]:
    try:
        req = urllib.request.Request(CHANNELS_URL, headers={"User-Agent": "zailiprotiv.rs odbori-hvatanje"})
        with urllib.request.urlopen(req, timeout=30) as r:
            return channels(json.loads(r.read()))
    except Exception as e:  # noqa: BLE001
        log("kanali nisu pročitani:", e)
        return {}


class Loudness:
    """Whether each second holds speech: half its tenths louder than LOUD_DB over the quiet (the tenth percentile of the
    last FLOOR_WINDOW seconds)."""

    def __init__(self):
        self.tenths: collections.deque[float] = collections.deque(maxlen=FLOOR_WINDOW * 10)
        self.rest = b""

    def feed(self, raw: bytes) -> list[bool]:
        raw = self.rest + raw
        n = len(raw) // (RATE * 2) * RATE * 2
        self.rest = raw[n:]
        out = []
        tenth = RATE // 10
        for s in range(0, n, RATE * 2):
            sec = memoryview(raw)[s:s + RATE * 2].cast("h")
            dbs = []
            for t in range(0, RATE, tenth):
                part = sec[t:t + tenth]
                rms = math.sqrt(sum(x * x for x in part) / len(part)) / 32768
                dbs.append(20 * math.log10(rms + 1e-9))
            self.tenths.extend(dbs)
            floor = sorted(self.tenths)[len(self.tenths) // 10]
            out.append(sum(1 for d in dbs if d > floor + LOUD_DB) >= 5)
        return out


class Sitting:
    """A channel's state, fed by the clock of each second of sound and by the transcript's boundaries."""

    def __init__(self):
        self.state, self.since, self.body, self.proof = "pauza", None, "", ""
        self.last_speech: float | None = None
        self.run: collections.deque[float] = collections.deque()  # the seconds of speech of the last half minute
        self.seen: set[int] = set()  # the boundaries already taken (a line is read again with the next one)
        self.start: float | None = None  # this sitting's first second
        self.closed_at: float | None = None
        self.ended: list[dict] = []  # sittings over, for the packet: {"od", "do", "telo", "potvrda", "cut"}

    def second(self, at: float, speech: bool) -> None:
        while self.run and self.run[0] < at - 30:
            self.run.popleft()
        if speech:
            self.last_speech = at
            self.run.append(at)
            if len(self.run) >= SPEECH_TO_OPEN:  # most of the last half minute is speech
                if self.state == "pauza" and self.closed_at is None:
                    self.open(self.run[0], "", "zvuk")
                elif self.closed_at is not None and self.run[0] > self.closed_at + 5:
                    self.closed_at, self.state = None, "sednica"  # the closing was not the end (a chair handing over)
        if self.state == "sednica" and self.last_speech is not None and at - self.last_speech >= PAUSE_AFTER:
            self.end(self.last_speech, "pauza")
        elif self.closed_at is not None and self.last_speech is not None and at - self.last_speech >= QUIET_AFTER_CLOSE:
            self.end(max(self.closed_at, self.last_speech), "zatvaranje")

    def open(self, at: float, body: str, proof: str) -> None:
        if self.start is not None and proof == "prepis" and self.proof == "prepis":  # the next sitting opens
            self.end(min(self.closed_at or at - 1, at - 1), "otvaranje druge")
        if self.start is None:
            self.start = at
        self.state, self.since, self.closed_at = "sednica", at, None
        if body or proof == "prepis":
            self.body, self.proof = body or "nepoznato", proof
        elif not self.proof:
            self.proof = proof

    def close(self, at: float, body: str = "") -> None:
        if self.start is not None and body and self.body in ("", "nepoznato"):
            self.body = body  # "zaključujem prvu sednicu Odbora za …": the body, when no opening was heard
        if self.start is not None:
            self.closed_at, self.state, self.since = at, "pauza", at

    def end(self, at: float, why: str) -> None:
        if self.start is not None and at > self.start:
            self.ended.append({"od": self.start, "do": at, "telo": self.body, "potvrda": self.proof, "kraj": why})
        self.start, self.closed_at, self.body, self.proof = None, None, "", ""
        self.state, self.since = "pauza", at

    def lines(self, got: list[dict], bodies: list[str]) -> None:
        """The transcript's lines, on the wall clock ("od", "do" in seconds since the epoch), in order."""
        for b in tool.boundaries(got, bodies):
            if round(b["od"]) in self.seen:
                continue
            self.seen.add(round(b["od"]))
            if b["vrsta"] == "otvaranje":
                self.open(b["od"], b["telo"], "prepis")
            else:
                self.close(b["od"], b.get("telo", ""))

    def view(self, now: float, title: str) -> dict:
        clock = time.strftime("%H:%M:%S", time.localtime(self.since)) if self.since else ""
        return {"stanje": self.state, "od": clock, "telo": self.body if self.state == "sednica" else "",
                "potvrda": self.proof if self.state == "sednica" else "",
                "poslednji_govor_pre": max(0, round(now - self.last_speech)) if self.last_speech else None, "naslov": title}


def piece_start(p: Path) -> float:
    return dt.datetime.strptime(p.name[1:15], "%Y%m%d%H%M%S").timestamp()


def piece_bytes(p: Path) -> bytes:
    """A piece's sound, to its end whatever its header says (a piece ffmpeg was stopped in has no true count)."""
    with open(p, "rb") as f:
        f.seek(44)
        return f.read()


class Catch:
    """One channel's stream: its ffmpeg, its pieces, its loudness, its transcript and its sittings."""

    def __init__(self, channel: str, stream: str, title: str, root: Path, ff: str):
        self.channel, self.stream, self.title, self.ff = channel, stream, title, ff
        self.dir = root / f"{stream}-{time.strftime('%Y%m%d%H%M%S')}"
        self.dir.mkdir(parents=True, exist_ok=True)
        self.proc: subprocess.Popen | None = None
        self.tries, self.retry_at, self.breaks = 0, 0.0, []
        self.loud, self.read_to = Loudness(), {}  # piece → bytes read for loudness
        self.heard: dict[str, list[dict]] = {}  # piece → its lines, wall clock
        self.sit = Sitting()
        self.closed_by_chair = False
        self.pending: list[dict] = []  # sittings over whose last piece is not heard yet
        self.clock: dict[str, float] = {}
        self.last: tuple = ()
        self.start()

    def start(self):
        from uzivo import odbori
        self.proc = subprocess.Popen(
            [self.ff, "-hide_banner", "-loglevel", "error", "-user_agent", "Mozilla/5.0 (zailiprotiv.rs)",
             "-i", odbori.stream_url(self.stream), "-vn", "-ac", "1", "-ar", str(RATE), "-f", "segment",
             "-segment_time", str(SEG), "-reset_timestamps", "1", "-strftime", "1",
             str(self.dir / f"p%Y%m%d%H%M%S-{self.tries}.wav")],
            stdout=subprocess.DEVNULL, stderr=open(self.dir / "ffmpeg.txt", "a"))
        log(self.channel, "hvatam:", self.title)

    def pieces(self) -> list[Path]:
        ps = sorted(self.dir.glob("p*.wav"))
        for p in ps:  # each piece's start on the sound's own clock, the first time it is seen
            if p.name in self.clock:
                continue
            run = p.stem.rsplit("-", 1)[1]
            if self.last and self.last[0].stem.rsplit("-", 1)[1] == run and self.last[0].exists():
                self.clock[p.name] = self.clock[self.last[0].name] + len(piece_bytes(self.last[0])) / 2 / RATE
            else:  # a new ffmpeg: its first piece by the wall clock in its name
                self.clock[p.name] = piece_start(p)
            self.last = (p,)
        return ps

    def at(self, p: Path) -> float:
        """A piece's first second. The name's clock is when ffmpeg opened the piece; the stream at first comes faster
        than real time (on 2 Dec the second piece was named 110 s after the first, which held 120 s), so a run's later
        pieces follow on from the sound before them."""
        if p.name not in self.clock:
            self.pieces()
        return self.clock[p.name]

    def whole(self) -> list[Path]:
        """Pieces not yet heard and whole: all but the newest while ffmpeg writes."""
        ps = self.pieces()
        if self.proc and self.proc.poll() is None:
            ps = ps[:-1]
        return [p for p in ps if p.name not in self.heard]

    def listen(self) -> None:
        """New sound's seconds into the sitting's state."""
        for p in self.pieces():
            raw = piece_bytes(p)
            done = self.read_to.get(p.name, 0)
            if len(raw) <= done:
                continue
            t0 = self.at(p) + done / 2 / RATE
            for i, speech in enumerate(self.loud.feed(raw[done:len(raw) // 2 * 2])):
                self.sit.second(t0 + i, speech)
            self.read_to[p.name] = len(raw) // 2 * 2

    def hear(self, p: Path, whisper: str) -> float:
        """A whole piece on the card, with the end of the one before; its lines on the wall clock. Seconds it took."""
        from uzivo import zvuk_dana
        ps = self.pieces()
        before = ps[ps.index(p) - 1] if ps.index(p) else None
        lead = piece_bytes(before)[-OVERLAP * RATE * 2:] if before and abs(
            self.at(p) - self.at(before) - len(piece_bytes(before)) / 2 / RATE) < 3 else b""
        t = time.time()
        got = zvuk_dana.on_card(whisper, lead + piece_bytes(p), 0.0, "")
        shift = self.at(p) - len(lead) / 2 / RATE
        lines = []
        for ln in got:
            if (ln["od"] + ln["do"]) / 2 < len(lead) / 2 / RATE:
                continue  # heard in the piece before
            ln = dict(ln, od=ln["od"] + shift, do=ln["do"] + shift,
                      reci=[[a + shift, b + shift, w] for a, b, w in ln.get("reci", [])])
            lines.append(ln)
        self.heard[p.name] = lines
        return time.time() - t

    def heard_to(self, b: float) -> bool:
        """Whether every piece that holds sound up to `b` is whole and heard."""
        for p in self.pieces():
            if self.at(p) <= b and p.name not in self.heard:
                return False
        return True

    def all_lines(self, a: float, b: float) -> list[dict]:
        return [ln for p in sorted(self.heard) for ln in self.heard[p] if a <= ln["od"] < b]


def cut(c: Catch, s: dict, out: Path) -> tuple[Path, list[str]]:
    """A sitting's sound and lines into its own folder, on its own clock (second 0 = `s["od"]` less 5); what makes it
    incomplete."""
    a, b = s["od"] - 5, s["do"] + 5
    name = f"uzivo-{c.stream}-{time.strftime('%Y%m%d-%H%M%S', time.localtime(s['od']))}"
    folder = out / name
    folder.mkdir(parents=True, exist_ok=True)
    gaps, ps = [], [p for p in c.pieces() if c.at(p) < b]
    have = 0.0
    with wave.open(str(folder / f"{name}.wav"), "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(RATE)
        at = a
        for p in ps:
            raw = piece_bytes(p)
            p0, p1 = c.at(p), c.at(p) + len(raw) / 2 / RATE
            if p1 <= a:
                continue
            lo, hi = max(a, p0), min(b, p1)
            if lo - at > 3:
                gaps.append([round(at - a), round(lo - at)])
                w.writeframes(b"\0\0" * int((lo - at) * RATE))
            elif lo < at:
                lo = at
            w.writeframes(raw[int((lo - p0) * RATE) * 2:int((hi - p0) * RATE) * 2])
            have += hi - lo
            at = hi
    with open(folder / f"{name}.jsonl", "w", encoding="utf-8") as f:
        for ln in c.all_lines(a, b):
            f.write(json.dumps(dict(ln, od=round(ln["od"] - a, 2), do=round(ln["do"] - a, 2),
                                    reci=[[round(x - a, 2), round(y - a, 2), z] for x, y, z in ln.get("reci", [])]),
                               ensure_ascii=False) + "\n")
    (folder / f"{name}.done").write_text("")
    first = min((c.at(p) for p in c.pieces()), default=a)
    why = []
    if s["potvrda"] != "prepis":
        why.append("otvaranje nije čuto")
    if s["telo"] in ("", "nepoznato"):
        why.append("telo nije potvrđeno prepisom")
    if first > s["od"] - 5 and s["potvrda"] != "prepis":
        why.append("hvatanje je počelo posle početka")
    if gaps:
        why.append(f"rupe {gaps}")
    if [x for x in c.breaks if a <= x <= b]:
        why.append("prekid toka")
    meta = {"kanal": c.channel, "naslov": c.title, "od": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(s["od"])),
            "do": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(s["do"])), "telo": s["telo"],
            "potvrda": s["potvrda"], "kraj": s["kraj"], "nepotpuno": why, "sekundi": round(have)}
    (folder / "hvatanje.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return folder, why


def body_cyrillic(latin_name: str, conv: str) -> str:
    offices = json.loads((REPO / "data" / conv / "offices.json").read_text(encoding="utf-8"))["offices"]
    return next((o["body"] for o in offices if o.get("kind") == "committee" and tool.latin(o["body"]) == latin_name), "")


def packet(c: Catch, s: dict, out: Path, a) -> None:
    """A sitting over: its folder, its packet by odbor_obrada, the sound deleted, the packet marked ready."""
    folder, why = cut(c, s, out)
    name = folder.name
    title = s["telo"] if s["telo"] not in ("", "nepoznato") else c.title
    args = [sys.executable, str(REPO / "tools" / "odbor_obrada.py"), "obradi", "--snimak", f"https://uzivo.invalid/{name}.mp4",
            "--naslov", f"Sednica: {title}", "--dan", time.strftime("%Y-%m-%d", time.localtime(s["od"])),
            "--izlaz", str(out), "--saziv", a.saziv]
    body = body_cyrillic(s["telo"], a.saziv) if s["telo"] not in ("", "nepoznato") else ""
    if body:
        args += ["--telo", body]
    if a.glasovi and a.model:
        args += ["--glasovi", a.glasovi, "--model", a.model]
    r = subprocess.run(args, capture_output=True, text=True, cwd=REPO)
    if r.returncode:
        log(name, "obrada nije uspela:", (r.stderr or r.stdout).strip()[-400:])
        return
    (folder / "SPREMNO").write_text("")
    with open(out / "spremno.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps({"paket": str(folder), "kanal": c.channel, "telo": s["telo"], "nepotpuno": why,
                            "spremno": time.strftime("%Y-%m-%d %H:%M:%S")}, ensure_ascii=False) + "\n")
    log("PAKET", folder, f"{(time.time() - s['do']) / 60:.1f} min posle kraja sednice", "| nepotpuno:", why or "ne")
    if a.pisac:
        subprocess.Popen([*a.pisac.split(), str(folder)])


def prune(c: Catch) -> None:
    """Pieces no sitting still needs: before the open or pending sittings' start, or older than a pause and a piece."""
    keep_from = min([s["od"] for s in c.pending] + [c.sit.start if c.sit.start is not None
                                                     else time.time() - PAUSE_AFTER - 2 * SEG])
    for p in c.pieces()[:-2]:
        if c.at(p) + SEG + OVERLAP < keep_from - 5 and p.name in c.heard:
            p.unlink(missing_ok=True)
            c.read_to.pop(p.name, None)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--izlaz", required=True)
    ap.add_argument("--do", default="22:00", help="no new stream after this hour; a stream caught is stopped once it is in a pause")
    ap.add_argument("--saziv", default="15")
    ap.add_argument("--glasovi")
    ap.add_argument("--model")
    ap.add_argument("--pisac", help="a command run with a ready packet's folder (none by default)")
    a = ap.parse_args()
    out = Path(a.izlaz)
    out.mkdir(parents=True, exist_ok=True)
    root = Path(os.environ.get("ODBORI_ZVUK", Path(os.environ.get("TEMP", "/tmp")) / "odbori-hvatanje"))
    root.mkdir(parents=True, exist_ok=True)
    ff, whisper = tool.ffmpeg(), os.environ.get("WHISPER_URL", "http://127.0.0.1:8178").rstrip("/")
    bodies = tool.bodies(a.saziv)
    end = dt.datetime.combine(dt.date.today(), dt.time.fromisoformat(a.do)).timestamp()
    caught: dict[str, Catch] = {}
    titles: dict[str, tuple[str, str]] = {}
    left: dict[str, tuple[str, float]] = {}  # channel → (title, when) its stream stopped or never came
    read_at = state_at = 0.0
    while time.time() < end or caught:
        now = time.time()
        if now - read_at > READ_EVERY and now < end:
            titles, read_at = read_channels(), now
            for ch, (stream, title) in titles.items():
                c = caught.get(ch)
                if c:
                    c.title = title  # a new title does not end a sitting: the transcript and the quiet do
                    continue
                if ch in left and left[ch][0] == title and now - left[ch][1] < AGAIN_AFTER:
                    continue  # no loop of tries at the broadcaster: the same title again only after a while
                free = shutil.disk_usage(root).free // 2**20
                if free < 3000:
                    log("ne hvatam", ch, f"disk {free} MB")
                    continue
                caught[ch] = Catch(ch, stream, title, root, ff)
        for ch, c in list(caught.items()):
            c.listen()
            for s in c.sit.ended:
                c.closed_by_chair = s["kraj"] == "zatvaranje"
            c.pending += c.sit.ended
            c.sit.ended = []
            if time.time() >= end and c.sit.start is None and c.proc.poll() is None:
                c.closed_by_chair = True  # past the hour and in a pause: no more of this stream, and no tries
                c.proc.terminate()
                c.proc.wait(30)
            stopped = c.proc.poll() is not None
            if stopped and c.retry_at and time.time() >= c.retry_at:
                c.tries, c.retry_at = c.tries + 1, 0.0
                c.start()
                stopped = False
            elif stopped and not c.retry_at and c.tries < RETRIES and not c.closed_by_chair and ch in titles:
                c.retry_at = time.time() + RETRY_WAIT
                c.breaks.append(time.time())
                log(ch, "prekid; pokušaj za", RETRY_WAIT, "s")
            elif stopped and not c.retry_at and c.sit.start is not None:
                c.sit.end(c.sit.last_speech or time.time(), "kraj toka")
                c.pending += c.sit.ended
                c.sit.ended = []
            ready = [s for s in c.pending if c.heard_to(s["do"]) and (stopped or not c.whole() or
                                                                       c.at(c.pieces()[-1]) > s["do"])]
            for s in ready:
                c.pending.remove(s)
                packet(c, s, out, a)
            if stopped and not c.retry_at and not c.pending and not c.whole():
                log(ch, "tok je stao")
                left[ch] = (c.title, time.time())
                shutil.rmtree(c.dir, ignore_errors=True)
                del caught[ch]
                continue
            prune(c)
        for c in caught.values():  # the card: one whole piece a turn, only while the hall is not broadcast
            ps = c.whole()
            if ps and tool.hall_free():
                took = c.hear(ps[0], whisper)
                lines = sorted((ln for p in sorted(c.heard) for ln in c.heard[p]), key=lambda x: x["od"])
                new = [i for i, ln in enumerate(lines) if ln["od"] >= c.at(ps[0])]
                if new:  # the new piece's lines and the one before them: a sentence across two pieces
                    c.sit.lines(lines[max(0, new[0] - 1):new[-1] + 1], bodies)
                log(c.channel, ps[0].name, f"prepis {took:.0f} s")
                break
        if time.time() - state_at >= STATE_EVERY:
            state_at = time.time()
            view = {"procitano": time.strftime("%Y-%m-%dT%H:%M:%S"),
                    "kanali": {ch: c.sit.view(state_at, c.title) for ch, c in caught.items()}}
            tmp = out / "odbori-uzivo.json.tmp"
            tmp.write_text(json.dumps(view, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
            tmp.replace(out / "odbori-uzivo.json")
        time.sleep(2)
    log("kraj")


if __name__ == "__main__":
    main()
