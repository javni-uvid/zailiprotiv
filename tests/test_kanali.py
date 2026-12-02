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
