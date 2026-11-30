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
