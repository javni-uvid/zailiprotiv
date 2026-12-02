"""tools/kanali.py: the logging of the broadcaster's channels and the Assembly's calendar, and its summary."""
import datetime as dt
import importlib.util
from pathlib import Path

TOOL = Path(__file__).resolve().parents[1] / "tools" / "kanali.py"
spec = importlib.util.spec_from_file_location("kanali", TOOL)
kanali = importlib.util.module_from_spec(spec)
spec.loader.exec_module(kanali)
SVI = (Path(__file__).parent / "fixtures" / "pages" / "videonet-nsrsSvi.htm").read_bytes()


def test_the_channels_page_as_it_was_on_30_november():
    ch = kanali.channels(SVI.decode("utf-8"))
    assert len(ch) == 24
    assert ch["Odbori 3"] == "Прва седница Одбора за правосуђе, државну управу и локалну самоуправу 30.11.2026. у 14.00 часова"
    assert ch["Konferencije1"].startswith("конференција за новинаре народне посланице Ане Брнабић")
    assert ch["Zasedanja"] == "" and ch["Odbori 4"] == ""


def test_a_line_only_on_a_change_the_calendar_every_ten_minutes_and_a_summary(tmp_path, monkeypatch):
    import time
    monkeypatch.setattr(time, "sleep", lambda s: None)
    answers = {"nsOdbor3": 404}
    get = lambda url: (200, SVI) if url == kanali.SVI else (answers.get(url.split("file=")[1].split("&")[0], 200), b"")
    events = [{"day": "2026-11-30", "when": "14.00", "kind": "odbor", "title": "седница Одбора за правосуђе, државну управу и локалну самоуправу"},
              {"day": "2026-11-30", "when": "14.00", "kind": "konferencija", "title": "конференција за новинаре народне посланице Ане Брнабић"}]
    asked, started = [], []
    calendar = lambda day: asked.append(day) or list(events)
    feed = lambda evs, now: {"2026-11-30": [{"id": e["title"][:9], "vrsta": e["kind"]} for e in evs]}
    log = lambda at: kanali.log(tmp_path, at, get, calendar, feed, lambda: started.append(at))
    at = dt.datetime(2026, 11, 30, 13, 15, tzinfo=dt.timezone.utc)
    first = log(at)
    assert first == 24 + 2 + 1 and len(asked) == 1  # every channel the first time, the day's two events, the feed
    assert started == []  # the first reading ever starts nothing
    assert log(at + dt.timedelta(minutes=5)) == 0 and len(asked) == 1  # nothing changed; the calendar not asked again
    answers["nsOdbor3"] = 200
    assert log(at + dt.timedelta(minutes=10)) == 1 and len(asked) == 2  # the stream came: one line; the calendar read
    assert started == []  # … and the same
    import json
    state = json.loads((tmp_path / "stanje.json").read_text(encoding="utf-8"))
    assert state["kalendar"]["read"] == "2026-11-30T13:25:00+00:00" and len(state["kalendar"]["dani"]["2026-11-30"]) == 2
    events.append({"day": "2026-11-30", "when": "15.00", "kind": "konferencija",
                   "title": "конференција за новинаре народне посланице Нине Кубуровић"})
    assert log(at + dt.timedelta(minutes=20)) == 1 + 1 and len(started) == 1  # announced in the day: kalendar started
    assert len(json.loads((tmp_path / "stanje.json").read_text(encoding="utf-8"))["kalendar"]["dani"]["2026-11-30"]) == 3
    def broken(day):
        raise OSError("the Assembly did not answer")
    assert kanali.log(tmp_path, at + dt.timedelta(minutes=30), get, broken, feed, lambda: started.append(1)) == 0
    state = json.loads((tmp_path / "stanje.json").read_text(encoding="utf-8"))
    assert state["kalendar"]["read"] == "2026-11-30T13:35:00+00:00"  # the last good reading stays, and ages
    events.pop()
    lines = kanali.summary(tmp_path)
    row = [x for x in lines if "pravosuđe" in x or "правосуђе" in x][0]
    assert "| 0 | 13:15 | 15 | da" in row  # listed that day; shown at 13:15 UTC, 15 min after 14.00 Belgrade; 404 seen
    assert "konferencije na kanalu bez najave u kalendaru: 0" in lines


def test_no_line_after_the_stop_day_but_the_feed_goes_on(tmp_path, monkeypatch):
    import json
    import time
    monkeypatch.setattr(time, "sleep", lambda s: None)
    late = dt.datetime.fromisoformat(kanali.STOP + "T12:00:00+00:00") + dt.timedelta(days=1)
    events = [{"day": late.date().isoformat(), "when": "12.00", "kind": "konferencija", "title": "конференција за новинаре"}]
    n = kanali.log(tmp_path, late, lambda u: (200, SVI) if u == kanali.SVI else (200, b""), lambda d: events,
                   lambda evs, now: {late.date().isoformat(): [{"id": "a", "vrsta": "konferencija"}]}, lambda: None)
    assert n == 1  # the feed only
    assert not (tmp_path / "kanali.csv").exists() and not (tmp_path / "kalendar.csv").exists()
    state = json.loads((tmp_path / "stanje.json").read_text(encoding="utf-8"))
    assert state["kalendar"]["dani"] and state["channels"]["Konferencije1"]


class Clock:
    """A clock that moves only when slept on."""
    def __init__(self, at):
        self.now = at
        self.slept = 0.0

    def __call__(self):
        return self.now

    def sleep(self, s):
        self.now += dt.timedelta(seconds=s)
        self.slept += s


def test_one_run_reads_every_five_minutes_while_open_and_hands_over_to_the_next():
    utc = dt.timezone.utc
    c = Clock(dt.datetime(2026, 12, 2, 5, 8, tzinfo=utc))  # a schedule's firing ten hours late, before the window
    reads, sent = [], []
    again = kanali.loop(Path("."), sent.append, clock=c, sleep=c.sleep, read=lambda now: reads.append(now) or (1 if len(reads) == 3 else 0))
    assert again  # the window goes on past this run's share: the next run is started
    assert reads[0] == dt.datetime(2026, 12, 2, 6, 0, tzinfo=utc)  # waited for 07:00 in Belgrade
    assert all((b - a).total_seconds() == kanali.STEP for a, b in zip(reads, reads[1:]))
    assert c.now - dt.datetime(2026, 12, 2, 5, 8, tzinfo=utc) <= dt.timedelta(seconds=kanali.LONGEST + kanali.STEP)
    gaps = [(dt.datetime.fromisoformat(b[-16:] + "+00:00") - dt.datetime.fromisoformat(a[-16:] + "+00:00")).total_seconds()
            for a, b in zip(sent, sent[1:])]
    assert len(sent) > 2 and all(g <= kanali.SEND_EVERY for g in gaps)  # a quiet stretch still sent every ten minutes
    assert sent[0].endswith("06:00") and sent[1].endswith("06:10")  # the first state, then the third reading's change at once


def test_the_window_overnight_on_a_weekend_and_past_the_lines_stop_day():
    utc = dt.timezone.utc
    assert kanali.opens(dt.datetime(2026, 12, 2, 12, 0, tzinfo=utc)) == dt.datetime(2026, 12, 2, 12, 0, tzinfo=utc)
    assert kanali.opens(dt.datetime(2026, 12, 4, 20, 0, tzinfo=utc)) == dt.datetime(2026, 12, 7, 6, 0, tzinfo=utc)  # Friday → Monday, 07:00 in Belgrade
    c = Clock(dt.datetime(2026, 12, 2, 19, 55, tzinfo=utc))  # closed, the next opening eleven hours away
    assert kanali.loop(Path("."), lambda m: None, clock=c, sleep=c.sleep, read=lambda now: 0) is True
    assert c.slept == kanali.LONGEST  # idle for its share, then the next run waits for the rest
    late = Clock(dt.datetime.fromisoformat(kanali.STOP + "T12:00:00+00:00") + dt.timedelta(days=3))
    assert kanali.loop(Path("."), lambda m: None, clock=late, sleep=late.sleep, read=lambda now: 0) is True  # no stop day


def test_a_finished_events_archive_file_and_odbori_started_once_an_hour(monkeypatch):
    import time
    monkeypatch.setattr(time, "sleep", lambda s: None)
    pages = Path(__file__).parent / "fixtures" / "pages"
    served = {"https://www.videonet.co.rs/nsrsArhiva15O.htm": "videonet-nsrsArhiva15O.htm",
              "https://www.videonet.co.rs/nsrsArhiva15O-Zivotna.htm": "videonet-nsrsArhiva15O-Zivotna.htm",
              "https://www.videonet.co.rs/nsrsArhiva15K.htm": "videonet-nsrsArhiva15K.htm"}
    asked = []
    get = lambda u: asked.append(u) or ((200, (pages / served[u]).read_bytes()) if u in served else (404, b""))
    rows = [{"id": "2026-12-02-z", "vrsta": "odbor", "sat": "09:30", "telo": "Одбор за заштиту животне средине", "naslov": "z"},
            {"id": "2026-12-02-u", "vrsta": "odbor", "sat": "10:00", "telo": "Одбор за уставна питања и законодавство", "naslov": "u"},
            {"id": "2026-12-02-f", "vrsta": "odbor", "sat": "11:00", "telo": "Одбор за финансије, републички буџет и контролу трошења јавних средстава", "naslov": "f"},
            {"id": "2026-12-02-l", "vrsta": "odbor", "sat": "11:50", "telo": "Одбор за здравље и породицу", "naslov": "l"},
            {"id": "2026-12-02-o", "vrsta": "ostalo", "sat": "09:00", "naslov": "посета"}]
    titles = {"Odbori 5": "Друга седница Одбора за финансије, републички буџет и контролу трошења јавних средстава 02.12.2026."}
    now = dt.datetime(2026, 12, 2, 11, 5, tzinfo=dt.timezone.utc)  # 12:05 in Belgrade
    got = kanali.archive(rows, titles, now, {}, get, conv="15")
    assert got == {"2026-12-02-z": "https://arhiva.videonet.co.rs/filesnsrs/odbor/odbor2026120209.mp4"}
    # the finance committee is still on a channel and the health one began 15 minutes ago: neither asked for; the
    # constitutional one's page is asked and has no file of the day
    assert asked == ["https://www.videonet.co.rs/nsrsArhiva15O.htm", "https://www.videonet.co.rs/nsrsArhiva15O-Zivotna.htm",
                     "https://www.videonet.co.rs/nsrsArhiva15O-Ustavna.htm"]
    asked.clear()
    assert kanali.archive(rows, titles, now, got, get, conv="15") == {} and len(asked) == 2  # found: not asked again
    asked.clear()
    assert kanali.archive(rows, {}, now + dt.timedelta(hours=9), {}, get, conv="15") == {} and asked == []  # too late: none
    # a conference by its title and day (the archive's page of conferences as on 30 Nov)
    conf = [{"id": "2026-11-25-k", "vrsta": "konferencija", "sat": "12:00",
             "naslov": "конференција за новинаре Посланичке групе „Студентска листа“"}]
    at = dt.datetime(2026, 11, 25, 12, 30, tzinfo=dt.timezone.utc)
    assert kanali.archive(conf, {}, at, {}, get, conv="15") == {
        "2026-11-25-k": "https://arhiva.videonet.co.rs/filesnsrs/konferencije/konf2026112512.mp4"}
    # into the feed's rows and the state; odbori started once, the next an hour later
    started = []
    state: dict = {}
    days = {"2026-12-02": [dict(r) for r in rows], "2026-12-03": []}
    kanali._recordings(state, days, titles, now, get, lambda *a: {"2026-12-02-z": "f.mp4"}, lambda: started.append(1))
    assert days["2026-12-02"][0]["snimak"] == "f.mp4" and state["snimci"] == {"2026-12-02-z": "f.mp4"} and started == [1]
    days = {"2026-12-02": [dict(r) for r in rows], "2026-12-03": []}
    kanali._recordings(state, days, titles, now + dt.timedelta(minutes=10), get, lambda *a: {"2026-12-02-u": "u.mp4"},
                       lambda: started.append(2))
    assert days["2026-12-02"][0]["snimak"] == "f.mp4" and days["2026-12-02"][1]["snimak"] == "u.mp4"  # kept
    assert started == [1] and state["odbori_pending"]  # within the hour: waits
    kanali._recordings(state, {"2026-12-02": [], "2026-12-03": []}, titles, now + dt.timedelta(minutes=61), get,
                       lambda *a: {}, lambda: started.append(3))
    assert started == [1, 3] and not state["odbori_pending"]
    kanali._recordings(state, {"2026-12-03": [], "2026-12-04": []}, {}, now + dt.timedelta(days=1), get, lambda *a: {}, lambda: None)
    assert state["snimci"] == {}  # yesterday's let go


def test_odbori_started_once_a_day_for_the_committees_members_and_the_notices():
    started = []
    at = dt.datetime(2026, 12, 3, 6, 0, tzinfo=dt.timezone.utc)
    state = {"odbori_dan": "2026-12-02", "odbori_started": "2026-12-02T15:00:00+00:00"}
    days = {"2026-12-03": [], "2026-12-04": []}
    kanali._recordings(state, days, {}, at, None, lambda *a: {}, lambda: started.append(1))
    kanali._recordings(state, days, {}, at + dt.timedelta(hours=2), None, lambda *a: {}, lambda: started.append(2))
    assert started == [1] and state["odbori_dan"] == "2026-12-03"


def test_a_committees_members_read_on_its_day_until_its_chair_and_deputy_are_known(tmp_path):
    """2 Dec 2026, the maintainer: "Proveravaj automatski cesto za odbore kad je dan zakazanih odbora"; "ne samo
    predsednika, nego i potpredsednika treba zabeleziti"."""
    import json
    from zailiprotiv import offices
    from zailiprotiv.config import NEWEST
    pages = Path(__file__).parent / "fixtures" / "pages"
    page = (pages / "odbor-spoljni.176.13.html").read_text(encoding="utf-8")  # names no chair
    members = offices.members(page)
    a, b = [m for m in members if m["role"] == "члан"][:2]
    body, src = "Одбор за спољне послове", "https://www.parlament.gov.rs/x/одбори.176.13.html"
    (tmp_path / str(NEWEST)).mkdir()
    (tmp_path / str(NEWEST) / "offices.json").write_text(json.dumps({"parts_read": "2026-12-02T06:00:00+00:00", "offices": [
        {"kind": "committee", "body": body, "source": src, **m} for m in members]}, ensure_ascii=False), encoding="utf-8")
    def given(n):
        return " ".join(w.capitalize() for w in n.split()[::-1])
    notice = (f"<p>Чланови Одбора су за председника Одбора изабрали {given(a['name'])}а, док је за заменика председника "
              f"Одбора изабран {given(b['name'])}.</p>")
    served = {src: page, "https://x/54200.43.html": notice}
    asked = []
    ask = lambda u: asked.append(u) or served[u]
    row = {"id": "k", "vrsta": "odbor", "sat": "11:00", "telo": body, "stranica": "https://x/54200.43.html"}
    days = {"2026-12-02": [row], "2026-12-03": []}
    state = {}
    at = dt.datetime(2026, 12, 2, 9, 30, tzinfo=dt.timezone.utc)  # 10:30 in Belgrade: not begun
    assert kanali.bodies(state, days, at, data=tmp_path, ask=ask, people={})[body].get("predsednik") is None and asked == []
    at += dt.timedelta(minutes=50)  # 11:20: begun 20 minutes ago
    got = kanali.bodies(state, days, at, data=tmp_path, ask=ask, people={})[body]
    assert asked == [src, "https://x/54200.43.html"]
    assert got["predsednik"]["izvor"] == "obavestenje" and got["zamenik"]["izvor"] == "obavestenje"
    assert got["predsednik"]["dan"] == "2026-12-02" and set(state["izbor"][body]) == {"dan", "председник", "заменик председника"}
    asked.clear()
    kanali.bodies(state, days, at + dt.timedelta(minutes=10), data=tmp_path, ask=ask, people={})
    assert asked == []  # within BODY_EVERY
    kanali.bodies(state, days, at + dt.timedelta(minutes=20), data=tmp_path, ask=ask, people={})
    assert asked == [src]  # the page of the composition again; the notice is known
    # the page names both (as the logging read it): read no more, and it comes first
    state["sastav"] = {body: {"read": "2026-12-02T10:50:00+00:00", "rows": [
        {"kind": "committee", "body": body, "name": m["name"], "group": m.get("group", ""), "since": "2026-12-02",
         "role": {a["name"]: "председник", b["name"]: "заменик председника"}.get(m["name"], m["role"])} for m in members]}}
    asked.clear()
    got = kanali.bodies(state, days, at + dt.timedelta(minutes=60), data=tmp_path, ask=ask, people={})[body]
    assert asked == [] and got["predsednik"]["izvor"] == "sastav" and state["izbor"] == {}
    # tomorrow: nothing asked
    assert kanali.bodies(state, {"2026-12-03": [], "2026-12-04": []}, at + dt.timedelta(days=1), data=tmp_path, ask=ask,
                         people={}) is not None and asked == []


def test_the_feed_has_the_members_and_mains_data_is_brought_first(tmp_path, monkeypatch):
    import json
    import time
    monkeypatch.setattr(time, "sleep", lambda s: None)
    get = lambda url: (200, SVI) if url == kanali.SVI else (200, b"")
    events = [{"day": "2026-12-02", "when": "11.00", "kind": "odbor", "title": "седница Одбора"}]
    order = []
    feed = lambda evs, now: order.append("feed") or {"2026-12-02": [{"id": "k", "vrsta": "odbor"}], "2026-12-03": []}
    members = {"О": {"clanovi": []}}
    tela = lambda state, days, now: order.append("tela") or members
    at = dt.datetime(2026, 12, 2, 10, 0, tzinfo=dt.timezone.utc)
    kanali.log(tmp_path, at, get, lambda d: events, feed, lambda: None, lambda *a: {}, lambda: None,
               fresh=lambda: order.append("fresh"), tela=tela)
    assert order == ["fresh", "feed", "tela"]
    state = json.loads((tmp_path / "stanje.json").read_text(encoding="utf-8"))
    assert state["kalendar"]["tela"] == members
    members = {"О": {"clanovi": [], "predsednik": {"ime": "А"}}}  # only the members changed: the feed is sent
    assert kanali.log(tmp_path, at + dt.timedelta(minutes=10), get, lambda d: events, feed, lambda: None, lambda *a: {},
                      lambda: None, fresh=lambda: None, tela=tela) >= 1


def test_every_minute_on_a_busy_day_and_a_stream_asked_every_five_minutes_or_on_a_new_title(tmp_path, monkeypatch):
    """2 Dec 2026: a committee ended at 14.12.30 and the feed had the next title at 14.18; the maintainer: "mozemo sa svim
    tim promenama"."""
    import json
    import time
    monkeypatch.setattr(time, "sleep", lambda s: None)
    utc = dt.timezone.utc
    at = dt.datetime(2026, 12, 2, 12, 0, tzinfo=utc)
    assert not kanali.busy(tmp_path, at)  # no state yet
    (tmp_path / "stanje.json").write_text(json.dumps({"kalendar": {"dani": {"2026-12-02": [{"id": "k"}]}}}), encoding="utf-8")
    assert kanali.busy(tmp_path, at) and not kanali.busy(tmp_path, at + dt.timedelta(days=1))
    (tmp_path / "stanje.json").write_text(json.dumps({"channels": {"Odbori 2": ["x", "200"]}}), encoding="utf-8")
    assert kanali.busy(tmp_path, at)
    (tmp_path / "stanje.json").unlink()

    page = [SVI]
    asked = []

    def get(url):
        if url == kanali.SVI:
            return 200, page[0]
        asked.append(url.split("file=")[1].split("&")[0])
        return 200, b""
    read = lambda when: kanali.log(tmp_path, when, get, lambda d: [], lambda e, n: {}, lambda: None)
    read(at)
    assert sorted(asked) == ["nsKonf", "nsOdbor1", "nsOdbor2", "nsOdbor3"]  # the first reading: every stream with a title
    asked.clear()
    assert read(at + dt.timedelta(minutes=1)) == 0 and asked == []  # a minute on: the page only
    page[0] = SVI.replace("Прва седница Одбора за уставна питања".encode(), "Друга седница Одбора за уставна питања".encode())
    assert read(at + dt.timedelta(minutes=2)) == 1 and asked == ["nsOdbor2"]  # a new title: its stream at once, one line
    state = json.loads((tmp_path / "stanje.json").read_text(encoding="utf-8"))
    assert state["channels"]["Odbori 1"][1] == "200"  # the others keep their answer
    asked.clear()
    read(at + dt.timedelta(minutes=5))
    assert len(asked) == 4  # five minutes on: every stream again


def test_the_pace_of_a_run():
    utc = dt.timezone.utc
    c = Clock(dt.datetime(2026, 12, 2, 12, 0, tzinfo=utc))
    reads = []
    kanali.loop(Path("."), lambda m: None, clock=c, sleep=c.sleep, read=lambda now: reads.append(now) or 0,
                pace=lambda now: kanali.BUSY_STEP if now.hour < 13 else kanali.STEP)
    gaps = [(b - a).total_seconds() for a, b in zip(reads, reads[1:])]
    assert set(gaps[:59]) == {kanali.BUSY_STEP} and set(gaps[61:70]) == {kanali.STEP}
