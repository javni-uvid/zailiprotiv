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


def test_a_line_only_on_a_change_the_calendar_once_a_day_and_a_summary(tmp_path, monkeypatch):
    import time
    monkeypatch.setattr(time, "sleep", lambda s: None)
    answers = {"nsOdbor3": 404}
    get = lambda url: (200, SVI) if url == kanali.SVI else (answers.get(url.split("file=")[1].split("&")[0], 200), b"")
    events = [{"day": "2026-11-30", "when": "14.00", "kind": "odbor", "title": "седница Одбора за правосуђе, државну управу и локалну самоуправу"},
              {"day": "2026-11-30", "when": "14.00", "kind": "konferencija", "title": "конференција за новинаре народне посланице Ане Брнабић"}]
    asked = []
    calendar = lambda day: asked.append(day) or events
    at = dt.datetime(2026, 11, 30, 13, 15, tzinfo=dt.timezone.utc)
    first = kanali.log(tmp_path, at, get, calendar)
    assert first == 24 + 2 and len(asked) == 1  # every channel the first time, and the day's two events
    assert kanali.log(tmp_path, at + dt.timedelta(minutes=10), get, calendar) == 0 and len(asked) == 1  # nothing changed
    answers["nsOdbor3"] = 200
    assert kanali.log(tmp_path, at + dt.timedelta(minutes=20), get, calendar) == 1  # the stream came: one line
    lines = kanali.summary(tmp_path)
    row = [x for x in lines if "pravosuđe" in x or "правосуђе" in x][0]
    assert "| 0 | 13:15 | 15 | da" in row  # listed that day; shown at 13:15 UTC, 15 min after 14.00 Belgrade; 404 seen
    assert "konferencije na kanalu bez najave u kalendaru: 0" in lines


def test_nothing_is_logged_after_the_stop_day(tmp_path):
    late = dt.datetime.fromisoformat(kanali.STOP + "T12:00:00+00:00") + dt.timedelta(days=1)
    assert kanali.log(tmp_path, late, get=lambda u: (_ for _ in ()).throw(AssertionError("asked"))) == 0
    assert not (tmp_path / "kanali.csv").exists()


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
    c = Clock(dt.datetime(2026, 12, 2, 6, 8, tzinfo=utc))  # a schedule's firing ten hours late, before the window
    reads, sent = [], []
    again = kanali.loop(Path("."), sent.append, clock=c, sleep=c.sleep, read=lambda now: reads.append(now) or (1 if len(reads) == 3 else 0))
    assert again  # the window goes on past this run's share: the next run is started
    assert reads[0] == dt.datetime(2026, 12, 2, 7, 0, tzinfo=utc)  # waited for 08:00 in Belgrade
    assert all((b - a).total_seconds() == kanali.STEP for a, b in zip(reads, reads[1:]))
    assert c.now - dt.datetime(2026, 12, 2, 6, 8, tzinfo=utc) <= dt.timedelta(seconds=kanali.LONGEST + kanali.STEP)
    gaps = [(dt.datetime.fromisoformat(b[-16:] + "+00:00") - dt.datetime.fromisoformat(a[-16:] + "+00:00")).total_seconds()
            for a, b in zip(sent, sent[1:])]
    assert len(sent) > 2 and all(g <= kanali.SEND_EVERY for g in gaps)  # a quiet stretch still sent every ten minutes
    assert sent[0].endswith("07:00") and sent[1].endswith("07:10")  # the first state, then the third reading's change at once


def test_the_window_overnight_on_a_weekend_and_after_the_stop_day():
    utc = dt.timezone.utc
    assert kanali.opens(dt.datetime(2026, 12, 2, 12, 0, tzinfo=utc)) == dt.datetime(2026, 12, 2, 12, 0, tzinfo=utc)
    assert kanali.opens(dt.datetime(2026, 12, 4, 20, 0, tzinfo=utc)) == dt.datetime(2026, 12, 7, 7, 0, tzinfo=utc)  # Friday → Monday
    c = Clock(dt.datetime(2026, 12, 2, 19, 55, tzinfo=utc))  # closed, the next opening eleven hours away
    assert kanali.loop(Path("."), lambda m: None, clock=c, sleep=c.sleep, read=lambda now: 0) is True
    assert c.slept == kanali.LONGEST  # idle for its share, then the next run waits for the rest
    late = Clock(dt.datetime.fromisoformat(kanali.STOP + "T20:00:00+00:00"))
    assert kanali.loop(Path("."), lambda m: None, clock=late, sleep=late.sleep, read=lambda now: 0) is False and late.slept == 0
