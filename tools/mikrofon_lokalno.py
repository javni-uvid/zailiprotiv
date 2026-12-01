"""A local test of the live page with the committees and the press conferences (1 Dec 2026, the maintainer: "da li
mozemo krenuti da pravimo lokalnu test verziju?"). It draws the live page by the service's own code (live/uzivo: page,
state, odbori) at any day and hour, from what the repository already holds, and serves it on this computer only:

    uv run python tools/mikrofon_lokalno.py [--port 8099]
    http://127.0.0.1:8099/?dan=2026-12-02&sat=13.10          (/cir/?… in Cyrillic)

It touches neither the live service nor its containers nor /data, and sends nothing to the counter: no script on the
page, the mail's form pointing nowhere (`brojac.invalid`), no counting of visits. With `skripta=1` (the bar's box) the
page gets only the player's script and the day's list as its chooser (mikrofon.js's player, odbori.js), still no
polling, counter or analytics: a press plays the hall's broadcast, a committee's stream (the broadcaster's, loaded by
this browser only), or a recording, in the one player; hls.js is served from here (HLS_PATH). A light process: no Whisper, no
pictures read. What it reads:

- the hall: the days the live service kept (data/<N>/uzivo/<day>.json), drawn as the service draws them; within a day's
  turns the page is "on air" with the turn of that moment, otherwise the page between sittings with the last day;
- the day's events: the calendar, the committees' sittings and the bills (zailiprotiv.dan_skupstine);
- "uživo" for the committees, by the switch `uzivo=`: none (default: only "zakazana" and "završena"), `kanali` (the
  broadcaster's channels' titles from the branch `belezenje`, its kanali.csv as last fetched), or `primer` (MADE UP:
  each event on air for a while from its hour, only to look at the states);
- what the page says under a speaker and while waiting: the site's mikrofon-poslanici.json and mikrofon-cekanje.json,
  fetched once from zailiprotiv.rs into a folder of this computer's (--folder) and kept there.

Nothing is asked of the Assembly or the broadcaster."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
import urllib.request
from datetime import datetime, timedelta
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "live"))
sys.path.insert(0, str(ROOT / "src"))

from uzivo import odbori, state  # noqa: E402
from uzivo import page as live_page  # noqa: E402
from zailiprotiv import dan_skupstine  # noqa: E402

TZ = ZoneInfo("Europe/Belgrade")
DATA = ROOT / "data"
SITE = "https://zailiprotiv.rs/"
NOWHERE = "https://brojac.invalid"
HLS_PATH = "/hls-1.7.4.light.min.js"  # as odbori.js asks for it  # the mail's form is drawn, and posts nowhere
EXAMPLES = [  # (what it shows, the query)
    ("dan sale, sala uživo", "dan=2026-11-25&sat=11.10"),
    ("sala uživo + konferencija uživo: gledaj nju, „Nazad na salu“ (primer)", "dan=2026-11-25&sat=11.10&uzivo=primer&skripta=1"),
    ("samo odbori, jedan uživo, ponuđen u plejeru (primer)", "dan=2026-12-02&sat=10.00&uzivo=primer&skripta=1"),
    ("četiri uživo, plejer čeka izbor (primer)", "dan=2026-12-02&sat=12.30&uzivo=primer&skripta=1"),
    ("16 sednica, ništa uživo", "dan=2026-12-02&sat=13.10&skripta=1"),
    ("odbori pre početka", "dan=2026-12-02&sat=8.00"),
    ("završene sednice, „Snimak“ u plejeru", "dan=2026-11-30&sat=16.00&skripta=1"),
    ("dan bez sednica (samo „ostalo“)", "dan=2026-12-01&sat=13.00"),
    ("prazan dan", "dan=2026-12-06&sat=12.00"),
    ("kanali sa grane belezenje", "dan=2026-12-02&sat=13.10&uzivo=kanali"),
]


def fetch_site_files(folder: Path) -> tuple[dict, dict]:
    """mikrofon-poslanici.json and mikrofon-cekanje.json from the site, once; then as kept."""
    out = []
    folder.mkdir(parents=True, exist_ok=True)
    for name in ("mikrofon-poslanici.json", "mikrofon-cekanje.json"):
        path = folder / name
        if not path.exists():
            req = urllib.request.Request(SITE + name, headers={"User-Agent": "zailiprotiv-lokalno"})
            try:
                with urllib.request.urlopen(req, timeout=30) as r:
                    path.write_bytes(r.read())
            except OSError as e:
                print(f"lokalno: {name} not fetched ({e}); the page goes without it")
        try:
            out.append(json.loads(path.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            out.append({})
    return out[0], out[1]


def hall_days() -> dict[str, dict]:
    """The days the live service kept, by day, every convocation's."""
    days = {}
    for path in sorted(DATA.glob("*/uzivo/*.json")):
        try:
            d = json.loads(path.read_text(encoding="utf-8"))
        except ValueError:
            continue
        if isinstance(d.get("govori"), list) and d.get("dan"):
            days[d["dan"]] = d
    return days


def all_events() -> dict[str, list[dict]]:
    days: dict[str, list[dict]] = {}
    for conv in sorted(p.name for p in DATA.iterdir() if (p / "kalendar.json").exists() or (p / "odbori.json").exists()):
        for day, evs in dan_skupstine.load(DATA, conv).items():
            days.setdefault(day, []).extend(evs)
    return days


def channels() -> str:
    """kanali.csv on the branch belezenje, as this clone last fetched it ("" without it)."""
    try:
        return subprocess.run(["git", "show", "origin/belezenje:kanali.csv"], cwd=ROOT, capture_output=True,
                              text=True, encoding="utf-8", timeout=20).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


class World:
    def __init__(self, folder: Path):
        self.facts, self.waiting = fetch_site_files(folder)
        self.hall = hall_days()
        self.events = all_events()

    def snapshot(self, at: datetime) -> tuple[dict, str]:
        """The live page's state at `at`, and the YouTube id the player takes while on air."""
        day = at.date().isoformat()
        ts = at.timestamp()
        rec = self.hall.get(day)
        if rec:
            turns = [g for g in rec["govori"] if g.get("od")]
            if turns and turns[0]["od"] <= ts <= max(g.get("do") or g["od"] for g in turns) + 600:
                t = self._tracker(rec)
                off = t.snapshot((at + timedelta(days=1)).timestamp())
                now_t = [x for x in off.get("danas") or [] if x["od"] <= ts]
                if now_t:
                    snap = {**off, "stanje": "govori", "sada": now_t[-1], "danas": now_t[:-1], "ranije": False,
                            "snimak": False, "provereno": int(ts), "sazetak": None}
                    return snap, str(now_t[-1].get("video") or next((g.get("video") for g in turns if g.get("video")), "")) or "lokalno"
        # between sittings: the last day before, or this one once its turns are over
        shown = [d for d in sorted(self.hall) if d < day
                 or (d == day and any(g.get("od") and g["od"] < ts for g in rec["govori"]))]
        if not shown:
            return self._tracker(None).snapshot(ts), ""
        # as the service lists a day: from the day after it (pages_mikrofon.live_snapshot)
        after = (datetime.fromisoformat(shown[-1]).replace(tzinfo=TZ) + timedelta(days=1)).timestamp()
        return self._tracker(self.hall[shown[-1]]).snapshot(max(ts, after)), ""

    def _tracker(self, rec: dict | None):
        t = state.Tracker(None, "Europe/Belgrade")
        if self.facts:
            t.use_facts(self.facts)
        if self.waiting:
            t.use_waiting(self.waiting)
        if rec:
            t.use_recording(rec)
        return t


def moment(q: dict) -> datetime:
    day = (q.get("dan") or [""])[0]
    hm = (q.get("sat") or [""])[0].replace(":", ".")
    now = datetime.now(TZ)
    try:
        d = datetime.fromisoformat(day).date() if day else now.date()
        h, m = (int(x) for x in hm.split(".", 1)) if hm else (now.hour, now.minute)
        return datetime(d.year, d.month, d.day, h, m, tzinfo=TZ)
    except ValueError:
        return now


def sample_streams(today: list[dict], live: set[str]) -> dict[str, str]:
    """For the MADE-UP "uživo" only: a channel for each event on air, the committees on "Odbori 1", "Odbori 2", … by the
    hour, a conference on the conferences' channel, so that the player can be tried. The channel may carry anything
    else then, or nothing (the page then says the stream stopped)."""
    out, n = {}, 0
    for e in today:
        if e["id"] in live:
            if e.get("vrsta") == "odbor" and n < 12:
                n += 1
                out[e["id"]] = f"nsOdbor{n}"
            else:
                out[e["id"]] = "nsKonf" if e.get("vrsta") == "konferencija" else ""
    return out


SIMULATE = ('<button type="button" id="lok-nastavak" style="font:inherit">Simuliraj: sala nastavila posle pauze</button>'
            '<script>document.getElementById("lok-nastavak").onclick = function () { var d = document.getElementById("deo"); '
            'if (!d) return; var was = d.getAttribute("data-stanje"); d.setAttribute("data-stanje", "nema_prenosa"); '
            'document.dispatchEvent(new Event("deo")); d.setAttribute("data-stanje", was === "nema_prenosa" ? "govori" : was); '
            'document.dispatchEvent(new Event("deo")); };</script>')


def player_script() -> str:
    """The shared script's player alone (the first of its parts, mikrofon.js)."""
    shared = live_page._shared("mikrofon.js")
    first = shared[:shared.index("\n(function () {", shared.index("(function () {") + 1)]
    return f"<script>{first}</script>"


def bar(q: dict, at: datetime, mode: str, cyr: bool, said: str, script: bool = False) -> str:
    """The local test's own bar on top: which moment, the switch, the examples. Not part of the page."""
    keep = lambda **kw: urlencode({k: v for k, v in {"dan": at.date().isoformat(), "sat": at.strftime("%H.%M"),
                                                     "uzivo": mode, "skripta": "1" if script else "", **kw}.items() if v})
    ex = " · ".join(f'<a href="{"/cir/" if cyr else "/"}?{escape(qs)}">{escape(name)}</a>' for name, qs in EXAMPLES)
    sel = "".join(f'<option value="{v}"{" selected" if v == mode else ""}>{n}</option>'
                  for v, n in (("", "uživo: ne (samo zakazana / završena)"), ("kanali", "uživo: kanali (grana belezenje)"),
                               ("primer", "uživo: PRIMER (izmišljeno)")))
    warn = ('<p style="margin:.3rem 0 0;color:#fde68a"><b>„Uživo“ je IZMIŠLJEN</b> za ovaj pogled: svaki događaj je '
            '„uživo“ neko vreme od svog sata, samo da se vide stanja.</p>') if mode == "primer" else ""
    return (f'<div style="background:#1f2937;color:#f9fafb;font:13px/1.45 system-ui,sans-serif;padding:.6rem 1rem">'
            f'<form style="display:flex;flex-wrap:wrap;gap:.4rem;align-items:center" action="{"/cir/" if cyr else "/"}">'
            f'<b>LOKALNO, nije živa strana</b> <input type="date" name="dan" value="{at.date().isoformat()}">'
            f'<input name="sat" size="5" value="{at.strftime("%H.%M")}"><select name="uzivo">{sel}</select>'
            f'<label><input type="checkbox" name="skripta" value="1"{" checked" if script else ""}> skripta plejera</label>'
            f'<button>Prikaži</button>{" " + SIMULATE if script else ""} <a style="color:#93c5fd" href="{"/" if cyr else "/cir/"}?{escape(keep())}">{"Latinica" if cyr else "Ćirilica"}</a></form>'
            f'{warn}<p style="margin:.3rem 0 0">{escape(said)}</p><p style="margin:.3rem 0 0;color:#cbd5e1">Primeri: {ex}</p></div>'
            ).replace('<a href', '<a style="color:#93c5fd" href')


def strip_scripts(html: str) -> str:
    """Every <script>…</script>, in any case and with anything before the end tag's ">" (CodeQL py/bad-tag-filter,
    2 Dec 2026)."""
    return re.sub(r"<script\b.*?</script\b[^>]*>", "", html, flags=re.S | re.I)


def draw(world: World, path: str, query: str) -> str:
    q = parse_qs(query)
    cyr = path.startswith("/cir")
    at = moment(q)
    mode = (q.get("uzivo") or [""])[0]
    mode = mode if mode in ("kanali", "primer") else ""
    script = (q.get("skripta") or [""])[0] == "1"
    snap, video = world.snapshot(at)
    day = at.date().isoformat()
    today = world.events.get(day, [])
    if mode == "kanali":
        live = odbori.from_channels(odbori.channel_rows(channels()), at, today)
    elif mode == "primer":
        live = sample_streams(today, odbori.sample_live(today, day=day, now=at, tz=TZ))
    else:
        live = {}
    what = {"dan": day, "sada": at.timestamp(), "danas": today, "dalje": odbori.next_day(world.events, day), "uzivo": live,
            "video": video if snap["stanje"] != "nema_prenosa" and video != "lokalno" else ""}
    html = live_page.page(snap, cyr=cyr, site=SITE, tz=TZ, waiting=world.waiting, live=video, api=NOWHERE,
                          skupstina=what)
    chooser = re.search(r"<script data-izbor>.*?</script\b[^>]*>", html, flags=re.S | re.I)
    html = strip_scripts(html)  # nothing runs: no polling, no counter
    if script and chooser:  # only the player and its chooser
        html = html.replace("</body>", player_script() + chooser.group(0) + "</body>", 1)
    said = (f"Sala: {'uživo' if snap['stanje'] != 'nema_prenosa' else 'ne zaseda'} (stanje servisa: {snap['stanje']}, "
            f"dan na strani: {snap.get('dan') or '–'}). Događaja danas u kalendaru: {len(today)}; uživo po prekidaču: {len(live)}"
            + (f", od toga sa sigurnim kanalom: {sum(1 for v in live.values() if v)}" if live else "") + ".")
    return html.replace('<a class="skip"', bar(q, at, mode, cyr, said, script) + '<a class="skip"', 1)


def serve(world: World, port: int, host: str = "127.0.0.1") -> None:
    fonts = ROOT / "src" / "zailiprotiv" / "static" / "fonts"
    static = ROOT / "live" / "uzivo" / "static"

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802
            u = urlsplit(self.path)
            if u.path in ("/", "/cir/", "/cir"):
                body, kind, code = draw(world, u.path, u.query).encode("utf-8"), "text/html; charset=utf-8", 200
            elif u.path == HLS_PATH:
                body, kind, code = (static / HLS_PATH[1:]).read_bytes(), "text/javascript; charset=utf-8", 200
            elif u.path == "/caslav.webp":
                body, kind, code = (static / "caslav.webp").read_bytes(), "image/webp", 200
            elif u.path.startswith("/fonts/") and (fonts / u.path[7:]).name in {p.name for p in fonts.iterdir()}:
                body, kind, code = (fonts / Path(u.path[7:]).name).read_bytes(), "font/woff2", 200
            else:
                body, kind, code = b"nema", "text/plain; charset=utf-8", 404
            self.send_response(code)
            self.send_header("Content-Type", kind)
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            pass

    server = ThreadingHTTPServer((host, port), Handler)
    print(f"lokalno: http://{host}:{port}/?dan=2026-12-02&sat=13.10  (Ctrl+C gasi)", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--port", type=int, default=8099)
    ap.add_argument("--host", default="127.0.0.1", help="the address to listen on; the computer's own address on the home network lets a phone on the same Wi-Fi open it")
    ap.add_argument("--folder", type=Path, default=Path.home() / ".zailiprotiv-lokalno",
                    help="where the site's two files are kept")
    ap.add_argument("--fetch", action="store_true", help="git fetch origin belezenje first (the channels' log)")
    a = ap.parse_args(argv)
    if a.fetch:
        subprocess.run(["git", "fetch", "-q", "origin", "belezenje"], cwd=ROOT, timeout=60)
    t = time.time()
    world = World(a.folder)
    print(f"lokalno: {len(world.hall)} days of the hall, {sum(len(v) for v in world.events.values())} events, "
          f"{time.time() - t:.1f} s", flush=True)
    serve(world, a.port, a.host)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
