"""The live page's committees and press conferences (live/uzivo/odbori.py, zailiprotiv/dan_skupstine.py; 1 Dec 2026, a
local test only): the day's events joined by one rule, their states, the channels' titles, and where the parts stand."""

import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "live"))

from uzivo import odbori  # noqa: E402
from uzivo.page import page  # noqa: E402
from uzivo.state import Tracker  # noqa: E402

from zailiprotiv import dan_skupstine  # noqa: E402

TZ = ZoneInfo("Europe/Belgrade")
CAL = {
    "2026-11-30-a": {"day": "2026-11-30", "hour": "13:00", "kind": "odbor", "when": "13.00",
                     "title": "седница Одбора за уставна питања и законодавство", "document": "https://x/saziv.pdf",
                     "place": "Дом Народне скупштине, Трг Николе Пашића 13, сала 2"},
    "2026-11-30-b": {"day": "2026-11-30", "hour": "14:00", "kind": "konferencija", "when": "14.00",
                     "title": "конференција за новинаре народне посланице Ане Брнабић", "document": "https://x/najava.doc",
                     "place": "Дом Народне скупштине, Трг Николе Пашића 13, централни хол", "recording": "https://x/k.mp4"},
    "2026-11-30-c": {"day": "2026-11-30", "hour": "12:15", "kind": "odbor", "when": "12.15",
                     "title": "седницa Одбора за административно-буџетска и мандатно-имунитетска питања", "document": "",
                     "place": "Дом Народне скупштине, Трг Николе Пашића 13, сала 2"},
    "2026-11-30-d": {"day": "2026-11-30", "hour": "12:00", "kind": "ostalo", "when": "12.00",
                     "title": "састанак председника Народне скупштине са амбасадором", "document": "", "place": "Дом"},
    "2026-12-02-a": {"day": "2026-12-02", "hour": "09:30", "kind": "odbor", "when": "9.30",
                     "title": "седница Одбора за заштиту животне средине", "document": "https://x/z.pdf", "place": "сала 2"},
}
SITTINGS = {
    "54125": {"id": "54125", "day": "2026-11-30", "number": "Прва", "url": "https://x/54125",
              "bodies": [{"name": "Одбор за уставна питања и законодавство"}],
              "documents": [{"kind": "poziv", "url": "https://x/poziv.pdf"}, {"kind": "zapisnik", "url": "https://x/z.pdf"}],
              "recordings": ["https://x/odbor2026113013.mp4"],
              "bills": [{"bill": "b.json", "matched": "Predlogu zakona o nečemu"}, {"bill": "drugi.json", "matched": "x"}]},
    "54140": {"id": "54140", "day": "2026-11-30", "number": "Трећа", "url": "https://x/54140",
              "bodies": [{"name": "Одбор за права детета"}], "documents": [], "recordings": [], "bills": []},
}


def days():
    return dan_skupstine.day_events(CAL, SITTINGS, short={"Одбор за уставна питања и законодавство": "Устав"},
                                    bill_pages={"b.json": "predlog/zakon-o-necemu"})


def test_a_committees_sitting_is_joined_to_its_page_by_the_day_and_the_bodys_name():
    d = days()["2026-11-30"]
    assert [e["vrsta"] for e in d] == ["ostalo", "odbor", "odbor", "konferencija", "odbor"]  # by the hour, unlisted last
    ust = d[2]
    assert ust["telo"] == "Одбор за уставна питања и законодавство" and ust["kratko"] == "Устав"  # the file's short name
    assert ust["sednica"] == "Прва" and ust["poziv"] == "https://x/poziv.pdf"  # the sitting's notice over the calendar's
    assert ust["snimak"].endswith("13.mp4") and ust["zapisnik"] == "https://x/z.pdf" and ust["mesto"] == "сала 2"
    assert ust["predlozi"] == [{"naslov": "Predlogu zakona o nečemu", "adresa": "predlog/zakon-o-necemu"}]  # ours only
    abmi = d[1]  # "седницa" with a Latin "a", and no page yet: the rule's short name, nothing made up
    assert abmi["kratko"] == "Административно-буџетска и мандатно-имунитетска питања" and "sednica" not in abmi
    assert d[4]["id"] == "odbor-54140" and "sat" not in d[4] and d[4]["kratko"] == "Права детета"


def test_short_names_one_rule_for_all():
    assert dan_skupstine.short_rule("Одбор за Косово и Метохију") == "Косово и Метохију"
    assert dan_skupstine.short_rule("Анкетни одбор") == "Анкетни одбор"
    assert dan_skupstine.body_of("седница Одбора за спољне послове") == "Одбор за спољне послове"
    assert dan_skupstine.body_of("састанак председника") == ""


def test_the_states_by_one_rule():
    d = {e["id"]: e for e in days()["2026-11-30"]}
    at = lambda h, m: datetime(2026, 11, 30, h, m, tzinfo=TZ)
    st = lambda e, now, live=(), hall="zakazana": odbori.state_of(e, day="2026-11-30", now=now, tz=TZ, live=set(live), hall=hall)
    assert st(d["2026-11-30-a"], at(12, 0)) == "zakazana"  # its recording is known now, but it had not begun
    assert st(d["2026-11-30-a"], at(13, 30)) == "zavrsena"
    assert st(d["2026-11-30-c"], at(13, 30)) == "zakazana"  # no recording: "zakazana" with its hour, never guessed over
    assert st(d["2026-11-30-c"], at(13, 30), live={"2026-11-30-c"}) == "uzivo"
    hourless = {"id": "x", "vrsta": "konferencija", "sat": "", "snimak": "https://x/k.mp4"}
    assert st(hourless, at(11, 0), hall="uzivo") == "zakazana" and st(hourless, at(11, 0)) == "zavrsena"


def test_on_air_by_the_channels_titles():
    rows = odbori.channel_rows("vreme,kanal,naslov,prenos\n"
                               "2026-11-30T11:55:00+00:00,Odbori 3,Седница Одбора за уставна питања и законодавство,200\n"
                               "2026-11-30T12:05:00+00:00,Zasedanja,Седница Народне скупштине,200\n"
                               "2026-11-30T12:05:00+00:00,Odbori 4,Одбор за административно-буџетска и мандатно-имунитетска питања,404\n"
                               "2026-11-30T12:40:00+00:00,Odbori 3,,\n")
    evs = days()["2026-11-30"]
    assert odbori.from_channels(rows, datetime(2026, 11, 30, 13, 10, tzinfo=TZ), evs) == {"2026-11-30-a"}  # the stream 404s
    assert odbori.from_channels(rows, datetime(2026, 11, 30, 13, 50, tzinfo=TZ), evs) == set()  # the title went


def _snap(live: bool):
    t = Tracker(None, "Europe/Belgrade")
    snap = t.snapshot(datetime(2026, 11, 30, 13, 10, tzinfo=TZ).timestamp())
    if live:
        cur = {"ime": "Petrović Jelena", "adresa": "petrovic-jelena", "grupa": "", "lista": "", "uloga": "", "od": 1, "do": 2, "sekundi": 1}
        snap = {**snap, "stanje": "govori", "sada": cur, "danas": []}
    return snap


def what(uzivo=()):
    d = days()
    return {"dan": "2026-11-30", "sada": datetime(2026, 11, 30, 13, 10, tzinfo=TZ).timestamp(), "danas": d["2026-11-30"],
            "dalje": odbori.next_day(d, "2026-11-30"), "uzivo": set(uzivo)}


def test_a_hall_day_keeps_its_first_screen_and_says_the_rest_in_one_line():
    html = page(_snap(True), cyr=False, site="https://zailiprotiv.rs/", tz=TZ, skupstina=what())
    jump = html[html.index('class="dsk-jump"'):]
    assert "Još danas: 3 sednice odbora, 1 konferencija za novinare ↓" in jump  # the unlisted sitting too, "ostalo" not
    assert 'class="dsk-top' not in html  # nothing on top of the speaker
    assert html.count("ne pratimo ko") == 1  # said once, under the list
    assert "dsk-ost" in html and "Ostalo u kalendaru: 1" in html


def test_a_day_without_the_hall_says_what_is_on_air_or_next_on_top():
    one = page(_snap(False), cyr=False, site="https://zailiprotiv.rs/", tz=TZ, skupstina=what({"2026-11-30-c"}))
    top = one[one.index('<div class="dsk-top dsk-live">'):]
    assert "Uživo sada" in top and "Odbor za administrativno-budžetska" in top[:top.index("</div>")]
    assert "ne pratimo" not in top[:top.index("</div>")]  # the sentence stands under the list, not in the box
    two = page(_snap(False), cyr=False, site="https://zailiprotiv.rs/", tz=TZ, skupstina=what({"2026-11-30-c", "2026-11-30-a"}))
    assert "2 odbora uživo" in two
    none = page(_snap(False), cyr=True, site="https://zailiprotiv.rs/", tz=TZ, skupstina=what())
    assert "Данас следеће" in none and "сала 2" in none
    later = {**what(), "sada": datetime(2026, 11, 30, 18, 0, tzinfo=TZ).timestamp()}
    html = page(_snap(False), cyr=False, site="https://zailiprotiv.rs/", tz=TZ, skupstina=later)
    assert "Sreda, 2. decembar: 1 sednica odbora, od 9.30" in html


def test_an_open_row_carries_the_full_name_and_the_links_without_a_player():
    row = odbori.row(days()["2026-11-30"][2], "zavrsena", cyr=False, site="https://zailiprotiv.rs/")
    assert "Odbor za ustavna pitanja i zakonodavstvo, Prva sednica" in row and "<details>" in row
    for href in ("https://x/odbor2026113013.mp4", "https://x/54125", "https://x/z.pdf", "https://zailiprotiv.rs/predlog/zakon-o-necemu"):
        assert f'href="{href}"' in row
    assert odbori.BROADCASTS not in row and "<video" not in row and "<iframe" not in row  # over: no broadcast
    live = odbori.row(days()["2026-11-30"][1], "uzivo", cyr=False, site="https://zailiprotiv.rs/")
    assert odbori.BROADCASTS in live


def test_no_part_without_the_calendar():
    html = page(_snap(False), cyr=False, site="https://zailiprotiv.rs/", tz=TZ)
    assert 'class="dsk' not in html and "Danas u Skupštini" not in html
