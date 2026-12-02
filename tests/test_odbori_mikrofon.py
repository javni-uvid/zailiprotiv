"""The live page's committees and press conferences (live/uzivo/odbori.py, zailiprotiv/dan_skupstine.py; 1 Dec 2026, a
local test only): the day's events joined by one rule, their states, the channels' titles, and where the parts stand."""

import json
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
    assert st(d["2026-11-30-c"], at(12, 0)) == "zakazana" and st(d["2026-11-30-c"], at(13, 30)) == "prosla"  # no recording: no state once past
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
    assert odbori.from_channels(rows, datetime(2026, 11, 30, 13, 10, tzinfo=TZ), evs) == {"2026-11-30-a": "nsOdbor3"}  # the stream 404s
    assert odbori.from_channels(rows, datetime(2026, 11, 30, 13, 50, tzinfo=TZ), evs) == {}  # the title went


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
            "dalje": odbori.next_day(d, "2026-11-30"), "uzivo": uzivo if isinstance(uzivo, dict) else set(uzivo)}


def test_a_hall_day_keeps_its_first_screen_and_says_the_rest_in_one_line():
    html = page(_snap(True), cyr=False, site="https://zailiprotiv.rs/", tz=TZ, skupstina=what())
    jump = html[html.index('class="dsk-jump"'):]
    assert "Još danas: 3 sednice odbora, 1 konferencija za novinare ↓" in jump  # the unlisted sitting too, "ostalo" not
    assert 'class="dsk-top' not in html  # nothing on top of the speaker
    assert "ne pratimo" not in html and "dsk-note" not in html  # no sentence of explanation (the maintainer, 1 Dec 2026)
    assert "dsk-ost" in html and "Ostalo u kalendaru: 1" in html


def test_a_day_without_the_hall_says_what_is_on_air_or_next_on_top():
    one = page(_snap(False), cyr=False, site="https://zailiprotiv.rs/", tz=TZ, skupstina=what({"2026-11-30-c"}))
    # on air: the player on top waits for a choice (no sure channel here), no box of its own above the list
    assert '<div class="dsk-top' not in one and 'class="dsk-wait"' in one and "1 odbor uživo" in one
    assert "ne pratimo" not in one
    two = page(_snap(False), cyr=False, site="https://zailiprotiv.rs/", tz=TZ, skupstina=what({"2026-11-30-c", "2026-11-30-a"}))
    assert "2 odbora uživo" in two
    none = page(_snap(False), cyr=True, site="https://zailiprotiv.rs/", tz=TZ, skupstina=what())
    # what comes next is marked in the list itself, not said again in a box above it (2 Dec 2026)
    assert "Данас следеће" not in none and '<div class="dsk-top' not in none and "сала 2" not in none  # no room
    nx = none[none.index('class="dsk-g dsk-g-nx"'):]
    assert nx.index("14.00") < nx.index("dsk-e dsk-zakazana dsk-nx") < nx.index("</li>")
    later = {**what(), "sada": datetime(2026, 11, 30, 18, 0, tzinfo=TZ).timestamp()}
    html = page(_snap(False), cyr=False, site="https://zailiprotiv.rs/", tz=TZ, skupstina=later)
    assert "Sreda, 2. decembar: 1 sednica odbora, od 9.30" in html


def test_a_row_carries_the_links_without_a_player_and_does_not_open():
    row = odbori.row(days()["2026-11-30"][2], "zavrsena", cyr=False, site="https://zailiprotiv.rs/")
    # 2 Dec 2026, the maintainer: "nema potrebe da mozemo otvorati odbore samo da bi videli ime i salu, skloni tu opciju"
    assert "<details" not in row and "<summary" not in row and "sala 2" not in row and "сала 2" not in row
    assert ('<span aria-hidden="true">Ustav</span><span class="sr">Odbor za ustavna pitanja i zakonodavstvo, Prva '
            'sednica</span>') in row  # the full name for screen readers alone
    assert '<span class="dsk-z"><a href="https://x/odbor2026113013.mp4">snimak ↗</a>' in row  # quiet, under the name
    for href in ("https://x/odbor2026113013.mp4", "https://zailiprotiv.rs/predlog/zakon-o-necemu"):
        assert f'href="{href}"' in row
    # only the links that stand in for our player (2 Dec 2026, the maintainer: "Skloni link ka pozivima"; "trebaju
    # ostati samo linkovi koji zamene plejer kod nas"): no notice, page, minutes or announcement of the Assembly's
    for href in ("https://x/poziv.pdf", "https://x/54125", "https://x/z.pdf"):
        assert href not in row
    assert "poziv" not in row and "zapisnik" not in row and "obaveštenje" not in row
    assert "/prenosi/" not in row and "<video" not in row and "<iframe" not in row  # over: no broadcast
    live = odbori.row(days()["2026-11-30"][1], "uzivo", cyr=False, site="https://zailiprotiv.rs/")
    # no "Gledaj" here: no link to a broadcast elsewhere in its place (2 Dec 2026, the maintainer: "linkovi isto ne
    # rade"; "nema potrebe da stavljamo prenos na sajtu skupstine ako imamo plejer kod nas")
    conf_ = next(e for e in days()["2026-11-30"] if e["vrsta"] == "konferencija")
    for r in (live, odbori.row(conf_, "zakazana", cyr=False, site="/"), odbori.row(days()["2026-11-30"][1], "uzivo", cyr=True, site="/")):
        assert "videonet.co.rs" not in r and "/prenosi/" not in r and "xlcdn" not in r and "↗" not in r
    assert "Videonet" not in "".join(odbori.WORDS.values()) and "open_there" not in odbori.WORDS
    js = (Path(__file__).resolve().parents[1] / "live" / "uzivo" / "static" / "odbori.js").read_text(encoding="utf-8")
    assert "open_there" not in js  # the browser that plays no stream: the short line alone
    conf = next(e for e in days()["2026-11-30"] if e["vrsta"] == "konferencija")
    assert "najava" not in odbori.row(conf, "zakazana", cyr=False, site="/")
    arch = {**days()["2026-11-30"][2], "snimak": odbori.ARCHIVE + "filesnsrs/odbor/o.mp4", "youtube": "abcdefghijk"}
    played = odbori.row(arch, "zavrsena", cyr=False, site="/")
    assert "dsk-rec" in played and "youtube.com" not in played and "snimak ↗" not in played  # our "Snimak" plays it
    yt = odbori.row({**days()["2026-11-30"][2], "snimak": "", "youtube": "abcdefghijk"}, "zavrsena", cyr=False, site="/")
    assert "youtube.com/watch?v=abcdefghijk" in yt
    words = " ".join(odbori.WORDS)
    assert not any(k in odbori.WORDS for k in ("notice", "announce", "page", "minutes", "report", "document")), words


def test_no_part_without_the_calendar():
    html = page(_snap(False), cyr=False, site="https://zailiprotiv.rs/", tz=TZ)
    assert 'class="dsk' not in html and "Danas u Skupštini" not in html


def test_a_channel_is_given_only_where_the_link_is_sure():
    evs = days()["2026-11-30"]
    two = odbori.channel_rows("vreme,kanal,naslov,prenos\n"  # two channels name one sitting: on air, no player
                              "2026-11-30T11:55:00+00:00,Odbori 3,Седница Одбора за уставна питања и законодавство,200\n"
                              "2026-11-30T11:56:00+00:00,Odbori 5,Одбор за уставна питања и законодавство,200\n"
                              "2026-11-30T11:57:00+00:00,JavnaSlusanja1,Конференција за новинаре народне посланице Ане Брнабић,\n")
    got = odbori.from_channels(two, datetime(2026, 11, 30, 13, 10, tzinfo=TZ), evs)
    assert got == {"2026-11-30-a": "", "2026-11-30-b": ""}  # and a channel whose stream is not known gives none either
    assert odbori.stream_url("nsOdbor13") == "" and odbori.stream_url("nsOdbor12").startswith("https://rrr.sz.xlcdn.com/")


def test_the_list_chooses_what_the_one_player_plays():
    d = days()["2026-11-30"]
    live = odbori.row(d[1], "uzivo", cyr=False, site="/", stream="nsOdbor4")
    assert 'data-hls="nsOdbor4"' in live and 'data-naziv="Odbor za administrativno' in live and "▶ Gledaj" in live
    assert "data-hls" not in odbori.row(d[1], "uzivo", cyr=False, site="/")  # no sure channel: only the link
    done = odbori.row(d[2], "zavrsena", cyr=True, site="/")
    assert 'data-file="https://x/odbor2026113013.mp4"' not in done  # not the broadcaster's archive: a link only
    arch = {**d[2], "snimak": "https://arhiva.videonet.co.rs/filesnsrs/odbor/odbor2026113013.mp4"}
    done = odbori.row(arch, "zavrsena", cyr=True, site="/")
    assert 'data-file="https://arhiva.videonet.co.rs/' in done and "▶ Снимак" in done and "снимак ↗" not in done


def test_the_hall_is_first_and_its_row_plays_the_hall():
    hall = {"id": "sala-1", "vrsta": "sala", "sat": "15:00", "naslov": "седница Народне скупштине"}
    w = {**what(), "danas": days()["2026-11-30"] + [hall], "video": "abcdefghijk"}
    html = page(_snap(True), cyr=False, site="https://zailiprotiv.rs/", tz=TZ, skupstina=w)
    lst = html[html.index('id="danas-u-skupstini"'):]
    assert lst.index("Sala") < lst.index("Odbor")  # first, whatever its hour
    assert 'data-yt="abcdefghijk" data-t="0" data-izbor="sala"' in lst
    assert 'id="dsk-w"' in lst and "Nazad na salu" in lst and "<script data-izbor>" in html
    assert "class=\"play dsk-offer" not in html  # the hall's player as it is


def test_a_day_without_the_hall_offers_one_or_waits_for_a_choice():
    one = page(_snap(False), cyr=False, site="/", tz=TZ, skupstina=what({"2026-11-30-c": "nsOdbor2"}))
    screen = one[one.index('id="screen"'):one.index('id="screen"') + 900]
    assert 'class="play dsk-offer"' in screen and 'data-hls="nsOdbor2"' in screen  # offered, still played only on a press
    assert "<video" not in one and "xlcdn" in screen  # the offer is a link to the broadcaster's player without the script
    two = page(_snap(False), cyr=False, site="/", tz=TZ, skupstina=what({"2026-11-30-c": "nsOdbor2", "2026-11-30-a": ""}))
    assert 'class="dsk-wait"' in two and "2 odbora uživo · izaberite u rasporedu" in two
    none = page(_snap(False), cyr=False, site="/", tz=TZ, skupstina=what())
    assert "class=\"play dsk-offer" not in none and "class=\"dsk-wait" not in none


def test_a_past_hour_without_a_recording_shows_no_state():
    d = {e["id"]: e for e in days()["2026-11-30"]}
    at = lambda h, m: datetime(2026, 11, 30, h, m, tzinfo=TZ)
    st = odbori.state_of(d["2026-11-30-c"], day="2026-11-30", now=at(16, 0), tz=TZ, live=set(), hall="zakazana")
    assert st == "prosla"  # 12.15, no recording, nothing on air: not "zakazana" all afternoon
    row = odbori.row(d["2026-11-30-c"], st, cyr=False, site="/")
    assert 'class="dsk-e dsk-prosla"' in row and "zakazana" not in row and 'class="k"><b' not in row  # no word of a state


def test_the_part_carries_the_players_offer_for_the_script():
    html = page(_snap(False), cyr=False, site="/", tz=TZ, skupstina=what({"2026-11-30-c": "nsOdbor2"}))
    deo = html[html.index('<div id="deo"'):]
    tpl = deo[deo.index('<template id="dsk-ponuda">'):]
    assert tpl.index('data-hls="nsOdbor2"') < tpl.index("</template>")
    none = page(_snap(False), cyr=False, site="/", tz=TZ, skupstina=what())
    assert '<template id="dsk-ponuda"></template>' in none


def test_the_service_reads_the_sites_days_and_the_channels_in_memory(monkeypatch):
    import json
    import time as _t

    from uzivo import config, skupstina
    page_ = ('<br>Odbori 3<br><div class="style5">Седница Одбора за заштиту животне средине</div>'
             '<br>Odbori 4<br><div class="style5"></div>')
    evs = [{"id": "a", "vrsta": "odbor", "sat": "09:30", "telo": "Одбор за заштиту животне средине", "naslov": "x"}]
    t = skupstina.Today(fetch_site=lambda: json.dumps({"dani": {"2026-12-02": evs}}), fetch_channels=lambda: page_,
                        check_stream=lambda name: "")
    monkeypatch.setattr(config, "SHOW_ASSEMBLY", True)
    assert t.what({}, now=0) is None  # nothing read yet: the page as it was
    t.read_events()
    at = datetime(2026, 12, 2, 10, 0, tzinfo=TZ)
    monkeypatch.setattr(config, "CHANNELS_URL", "https://www.videonet.co.rs/nsrsSvi.htm")
    t.read_channels(at)
    assert t.titles["Odbori 3"].startswith("Седница") and t.titles["Odbori 4"] == ""
    w = t.what({"stanje": "nema_prenosa"}, "vid", now=at.timestamp())
    assert w["uzivo"] == {"a": "nsOdbor3"} and w["video"] == ""  # the hall's video only while it is on air
    t.read_at = _t.time() - 600  # the broadcaster silent for ten minutes: no "uživo", the list with its links
    assert t.what({}, now=at.timestamp())["uzivo"] == {}
    late = datetime(2026, 12, 2, 23, 0, tzinfo=TZ)
    assert not t.wanted(late) and not t.wanted(datetime(2026, 12, 3, 10, 0, tzinfo=TZ))  # night; a day with nothing
    monkeypatch.setattr(config, "SHOW_ASSEMBLY", False)
    assert t.what({}, now=at.timestamp()) is None  # off: the page as it was


def test_the_site_publishes_the_days_around_today(tmp_path):
    import datetime as dt
    import json
    (tmp_path / "15").mkdir()
    cal = {"events": {k: v for k, v in CAL.items()}}
    (tmp_path / "15" / "kalendar.json").write_text(json.dumps(cal, ensure_ascii=False), encoding="utf-8")
    got = dan_skupstine.publish(tmp_path, "15", dt.date(2026, 12, 1))
    assert got["saziv"] == "15" and list(got["dani"]) == ["2026-11-30", "2026-12-02"]
    assert dan_skupstine.publish(tmp_path, "15", dt.date(2026, 12, 20))["dani"] == {}



def test_a_sittings_agenda_from_its_notice_and_each_committees_members(tmp_path):
    """2 Dec 2026, the maintainer: "ko su clanovi, ko je predsednik ako znamo koja je tema"."""
    import datetime as dt
    import json
    from zailiprotiv import offices, site
    (tmp_path / "15").mkdir()
    (tmp_path / "15" / "kalendar.json").write_text(json.dumps({"events": CAL}, ensure_ascii=False), encoding="utf-8")
    (tmp_path / "15" / "pozivi.json").write_text(json.dumps({"pozivi": {
        "https://x/saziv.pdf": {"izvor": "ocr", "dnevni_red": ["Избор председника Одбора;", "Разно."]},
        "https://x/najava.doc": {"nije": "nije PDF ni DOCX (.doc)"}}}, ensure_ascii=False), encoding="utf-8")
    body = "Одбор за уставна питања и законодавство"
    rows = [("ШУЊИЋ ЖАРКО", "члан"), ("АНТИЋ ВЕРА", "члан"), ("ЧУПИЋ АНА", "председник"),
            ("ЂУРИЋ ИВА", "члан"), ("ПЕТРОВИЋ ПЕТАР", "заменик члана"), ("МАРКОВИЋ МАРКО", "члан")]
    kept = [{"kind": "committee", "body": body, "name": n, "role": r, "group": "Група"} for n, r in rows]
    kept.append({"kind": "delegation", "body": "Делегација", "name": "АНТИЋ ВЕРА", "role": "члан"})
    (tmp_path / "15" / "offices.json").write_text(json.dumps({"offices": kept}, ensure_ascii=False), encoding="utf-8")
    people = {offices.mp_key("Antić Vera"): {"ime": "Вера Антић", "adresa": "poslanik/antic-vera", "foto": "1.jpg",
                                             "lista": "Studentska lista"},
              offices.mp_key("Čupić Ana"): {"ime": "Ана Чупић", "adresa": "poslanik/cupic-ana"}}
    got = dan_skupstine.publish(tmp_path, "15", dt.date(2026, 12, 1), people=people, order=site.collate)
    first = next(e for e in got["dani"]["2026-11-30"] if e["id"] == "2026-11-30-a")
    assert first["dnevni_red"] == ["Избор председника Одбора;", "Разно."]
    assert all("dnevni_red" not in e for d in got["dani"].values() for e in d if e["id"] != "2026-11-30-a")
    assert got["tela"] == {body: {
        "predsednik": {"ime": "Ана Чупић", "adresa": "poslanik/cupic-ana", "grupa": "Група", "izvor": "sastav"},
        # by surname in the Latin alphabet: Antić, Đurić, Marković, Šunjić; no deputy chair yet, no deputy member
        "clanovi": [{"ime": "Вера Антић", "adresa": "poslanik/antic-vera", "foto": "1.jpg", "lista": "Studentska lista",
                     "grupa": "Група"},
                    {"ime": "Ива Ђурић", "grupa": "Група"}, {"ime": "Марко Марковић", "grupa": "Група"},
                    {"ime": "Жарко Шуњић", "grupa": "Група"}]}}


def test_short_names_are_the_nominative_list():
    import json
    from pathlib import Path
    names = json.loads((Path(__file__).resolve().parents[1] / "data" / "odbori-kratko.json").read_text(encoding="utf-8"))["odbori"]
    assert len(names) == 20 and names["Одбор за културу и информисање"] == "Култура и информисање"
    assert names["Одбор за Косово и Метохију"] == "Косово и Метохија"


def test_the_script_plays_only_streams_it_lists_whole():
    """CodeQL js/xss-through-dom (2 Dec 2026): the name on the page only picks an address written in the script."""
    import re
    from pathlib import Path
    js = (Path(__file__).resolve().parents[1] / "live" / "uzivo" / "static" / "odbori.js").read_text(encoding="utf-8")
    names = re.findall(r'"(ns\w+)"', js[js.index("var NAMES"):js.index("HLS =")])
    assert set(names) == set(odbori.STREAMS.values()) and all(odbori.STREAM_NAME.match(n) for n in names)
    assert "streamOf(name)" in js and '+ name +' not in js


def test_the_local_tool_strips_every_script():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
    import mikrofon_lokalno
    html = '<p>a</p><SCRIPT>x()</SCRIPT ><script data-izbor>y()</script\n><Script src="z.js"></sCrIpT foo><p>b</p>'
    assert mikrofon_lokalno.strip_scripts(html) == "<p>a</p><p>b</p>"


def _last_day():
    """Between sittings, the hall's last day (25 Nov) shown: two who spoke."""
    t = Tracker(None, "Europe/Belgrade")
    at = datetime(2026, 11, 25, 10, 0, tzinfo=TZ).timestamp()
    turns = [{"ime": n, "adresa": a, "grupa": "", "uloga": "", "od": int(at + 600 * i), "do": int(at + 600 * i + 500),
              "okvira": 100, "video": "", "datoteka": "https://arhiva.videonet.co.rs/filesnsrs/sala/s.mp4", "snimak": 600 * i}
             for i, (n, a) in enumerate((("Petrović Jelena", "petrovic-jelena"), ("Nikolić Nina", "nikolic-nina")))]
    t.use_recording({"dan": "2026-11-25", "izvor": "snimak", "govori": turns})
    return t.snapshot(datetime(2026, 11, 30, 13, 10, tzinfo=TZ).timestamp())


def test_a_day_with_committees_and_no_hall_puts_the_halls_last_day_aside():
    # 2 Dec 2026, the maintainer: "Kada imamo najavljen odbor za danas možemo skloniti pregled dana bivše sednice"
    snap = _last_day()
    assert snap["ranije"] and snap["dan"] == "2026-11-25" and snap["snimak"]
    before = page(snap, cyr=False, site="https://zailiprotiv.rs/", tz=TZ)  # without the list: as it was
    assert 'class="day-card"' in before and "arhiva.videonet.co.rs" in before
    html = page(snap, cyr=False, site="https://zailiprotiv.rs/", tz=TZ, skupstina=what())
    assert odbori.quiet(snap, what())
    assert 'class="day-card"' not in html and "Svi govori" not in html and "Ko je koliko govorio" not in html
    assert "Pusti snimak dana" not in html and 'data-file="https://arhiva.videonet.co.rs/filesnsrs/sala' not in html
    assert '<section class="player dsk-held" hidden>' in html  # the one player is still there for the list's presses
    assert ('<a href="https://zailiprotiv.rs/govornici/2026-11-25">Sala: poslednji dan sednice, 25. novembar →</a>'
            in html)  # one line to the day's page
    cyr = page(snap, cyr=True, site="https://zailiprotiv.rs/", tz=TZ, skupstina=what())
    assert "https://zailiprotiv.rs/cir/govornici/2026-11-25" in cyr and "Сала: последњи дан седнице, 25. новембар →" in cyr
    # one on air with a sure channel: offered in the player, which goes with it when it goes off air
    on = page(snap, cyr=False, site="/", tz=TZ, skupstina=what({"2026-11-30-c": "nsOdbor2"}))
    assert '<section class="player dsk-held"><div class="stage">' in on and 'class="play dsk-offer"' in on
    # no page of the day on the site yet: the review folded under the same line
    folded = page({**snap, "snimak": False}, cyr=False, site="/", tz=TZ, skupstina=what())
    box = folded[folded.index('<details class="dsk-sala dsk-dan" id="dan-sale"><summary>Sala: poslednji dan sednice, 25. novembar</summary>'):]
    assert box.index("Svi govori") < box.index("</details>") and 'class="day-card"' not in folded
    # a shared speech of that day still plays it
    assert "arhiva.videonet.co.rs/filesnsrs/sala" in page(snap, cyr=False, site="/", tz=TZ, skupstina=what(), speech=int(datetime(2026, 11, 25, 10, 0, tzinfo=TZ).timestamp()))


def test_the_hall_in_the_calendar_or_nothing_today_keeps_the_last_day():
    snap = _last_day()
    hall = {"id": "sala-1", "vrsta": "sala", "sat": "15:00", "naslov": "седница Народне скупштине"}
    for w in ({**what(), "danas": days()["2026-11-30"] + [hall]},  # the hall's day is not changed
              {**what(), "danas": [e for e in days()["2026-11-30"] if e["vrsta"] == "ostalo"]}):  # nothing announced
        assert not odbori.quiet(snap, w)
        html = page(snap, cyr=False, site="/", tz=TZ, skupstina=w)
        assert 'class="day-card"' in html and "Pusti snimak dana" in html and 'id="dan-sale"' not in html


def test_the_list_is_one_card_by_the_hour_and_says_only_what_is_news():
    # 2 Dec 2026, the maintainer: "Ulepšaj kalendar"; "Mislio sam i na karticu, velicinu, dizajn"; of the two looks, "B"
    evs = days()["2026-11-30"]
    a = next(e for e in evs if e["id"] == "2026-11-30-a")
    twin = {**a, "id": "twin", "kratko": "Права детета", "telo": "Одбор за права детета"}  # the same hour as a
    w = {**what({"2026-11-30-c"}), "danas": evs[:evs.index(a) + 1] + [twin] + evs[evs.index(a) + 1:]}
    html = page(_snap(False), cyr=False, site="/", tz=TZ, skupstina=w)
    lst = html[html.index('id="danas-u-skupstini"'):html.index('id="dsk-w"')]
    assert '<p class="dsk-c">4 sednice odbora, 1 konferencija za novinare</p>' in html  # the kind most are of, said once
    assert "Odbor ·" not in lst and "Odbor</span>" not in lst and ">Konferencija</span>" in lst  # the other kind in its row
    assert ">zakazana" not in lst and "zakazana za" not in lst  # an hour to come is enough
    assert lst.count('<span class="h">13.00</span>') == 1  # one hour for two rows
    on = lst[lst.index('class="dsk-g dsk-g-on"'):]
    assert on.index('<b class="dsk-uzivo">uživo</b>') < on.index("</ol>")
    assert lst.index('class="dsk-g dsk-g-on"') < lst.index('class="dsk-g dsk-g-nx"')  # by the hour: 12.15, then 13.00
    one = odbori.row(a, "zakazana", cyr=False, site="/")
    assert "<details" not in one and 'class="dsk-r"' in one  # it does not open


def test_a_committees_day_has_no_line_on_top_that_the_hall_does_not_sit():
    # 2 Dec 2026, the maintainer, of "NE ZASEDA" and the hall's next item on such a day: "Oba nek se sklone"
    snap = _last_day()
    snap = {**snap, "dnevni_red": {"tacke": [{"n": 5, "tekst": "Izbor članova radnih tela", "stanje": "na_redu"}]}}
    html = page(snap, cyr=False, site="/", tz=TZ, skupstina=what())
    assert "Ne zaseda" not in html and "na redu: 5." not in html.lower() and 'class="status"' not in html
    assert 'data-stanje="nema_prenosa"' in html and "<h1>" in html and "Danas u Skupštini" in html
    hall = {"id": "sala-1", "vrsta": "sala", "sat": "15:00", "naslov": "седница Народне скупштине"}
    for w in (None, {**what(), "danas": days()["2026-11-30"] + [hall]}):  # a hall day, or no list: as before
        html = page(snap, cyr=False, site="/", tz=TZ, skupstina=w)
        assert '<span class="pill off">Ne zaseda</span>' in html


def test_a_committees_day_has_no_card_of_the_halls_agenda():
    # 2 Dec 2026, the maintainer, of the hall's agenda on a day of committees: "Dnevni red nema smisla ovde"
    snap = _last_day()
    items = [{"n": 1, "tekst": "Izbor", "stanje": "gotova", "izvor": "sajt"},
             {"n": 2, "tekst": "Predlog zakona o nečemu", "stanje": "na_redu", "izvor": "sajt"}]
    snap = {**snap, "dnevni_red": {"naslov": "Druga sednica", "tacke": items}}
    for cyr, word in ((False, "Dnevni red"), (True, "Дневни ред")):
        html = page(snap, cyr=cyr, site="/", tz=TZ, skupstina=what())
        assert 'id="dnevni-red"' not in html and f"<b>{word}</b>" not in html
        assert 'id="deo"' in html and 'id="danas-u-skupstini"' in html  # the part the page asks for again is there
    hall = {"id": "sala-1", "vrsta": "sala", "sat": "15:00", "naslov": "седница Народне скупштине"}
    for w in (None, {**what(), "danas": days()["2026-11-30"] + [hall]},  # no list, a hall day, nothing announced: as before
              {**what(), "danas": [e for e in days()["2026-11-30"] if e["vrsta"] == "ostalo"]}):
        html = page(snap, cyr=False, site="/", tz=TZ, skupstina=w)
        assert '<details class="agenda" id="dnevni-red"><summary><b>Dnevni red</b> <span>1 od 2 tačaka gotovo</span>' in html


def test_the_channels_from_the_loggings_state_with_each_stream_asked_here(monkeypatch):
    # 2 Dec 2026: from the live service's computer www.videonet.co.rs takes no connection; the runner's logging reads it
    import json
    import time as _t

    from uzivo import config, skupstina
    evs = [{"id": "a", "vrsta": "odbor", "sat": "09:30", "telo": "Одбор за заштиту животне средине", "naslov": "x"},
           {"id": "b", "vrsta": "odbor", "sat": "12:00", "telo": "Одбор за Косово и Метохију", "naslov": "y"}]
    read = [_t.time() - 300]
    state = lambda: json.dumps({"channels": {
        "Odbori 1": ["Прва седница Одбора за заштиту животне средине 02.12.2026. у 09.30 часова", "404"],
        "Odbori 2": ["Седница Одбора за Косово и Метохију", "200"], "Odbori 3": ["", ""]},
        "read": datetime.fromtimestamp(read[0], TZ).isoformat(), "events": []})
    asked, answers = [], {"nsOdbor1": "200", "nsOdbor2": "404"}
    t = skupstina.Today(fetch_site=lambda: json.dumps({"dani": {"2026-12-02": evs}}), fetch_channels=state,
                        check_stream=lambda name: asked.append(name) or answers[name])
    monkeypatch.setattr(config, "SHOW_ASSEMBLY", True)
    assert config.CHANNELS_URL == "https://api.github.com/repos/javni-uvid/zailiprotiv/contents/stanje.json?ref=belezenje"
    t.read_events()
    at = datetime(2026, 12, 2, 12, 10, tzinfo=TZ)
    t.read_channels(at)
    assert sorted(asked) == ["nsOdbor1", "nsOdbor2"]  # only the known channels that show a title
    # our own answers over the logging's: the runner's 404 for a stream that has since started, its 200 for one stopped
    assert t.what({"stanje": "nema_prenosa"}, now=at.timestamp())["uzivo"] == {"a": "nsOdbor1"}
    answers["nsOdbor1"] = ""  # nothing came: the last answer stands, ours until the state is read again
    t.read_channels(at)  # asked again within two minutes: the state is not, the streams are
    assert len(asked) == 4 and t.what({}, now=at.timestamp())["uzivo"] == {"a": "nsOdbor1"}
    t.asked_at = 0
    t.read_channels(at)  # the state read again: the logging's 404 stands
    assert len(asked) == 6 and t.what({}, now=at.timestamp())["uzivo"] == {}
    # a state whose own reading is older than 20 minutes says nothing, and its streams are not asked
    read[0] = _t.time() - 1300
    t.asked_at = 0
    answers["nsOdbor1"] = "200"
    t.read_channels(at)
    assert t.what({}, now=at.timestamp())["uzivo"] == {} and len(asked) == 6
    # the broadcaster's page, where KANALI_URL names it, is told by its form
    got, when = skupstina.parse('<br>Odbori 3<br><div class="style5">Седница</div>')
    assert got == {"Odbori 3": ("Седница", "")} and when is None


def test_a_stream_is_on_by_the_answer_after_its_redirect():
    # 2 Dec 2026, measured: the first answer is 307 whether the stream goes or not; after it, 404 where it does not
    import io
    import urllib.error

    from uzivo import skupstina

    class Answer(io.BytesIO):
        def __init__(self, url):
            super().__init__(b"#EXTM3U")
            self.status, self.url = 200, url

        def geturl(self):
            return self.url

    class Opener:
        def __init__(self, end):
            self.end = end

        def open(self, req, timeout):
            assert req.full_url.startswith("https://rrr.sz.xlcdn.com/") and "file=nsOdbor4" in req.full_url
            if isinstance(self.end, int):
                raise urllib.error.HTTPError(req.full_url, self.end, "", {}, None)
            if self.end is None:
                raise TimeoutError
            return Answer(self.end)
    for end, said in (("https://n1.cdn.jetstre.am/s/live/nsOdbor4/playlist.m3u8", "200"), (404, "404"),
                      ("https://w1.cdn.jetstre.am/s/vod/_definst_/sz/VDO-X-404.mp4/playlist.m3u8", "404"), (None, "")):
        assert skupstina.stream_on("nsOdbor4", opener=Opener(end)) == said
    assert skupstina.stream_on("nsZasedanje1") == ""  # a name not among the known ones is never asked


def test_todays_events_from_the_loggings_fresher_reading_of_the_calendar(monkeypatch):
    # 2 Dec 2026, the maintainer: "moramo praviti redovna citanja da bi uhvatili konferencije"; a conference announced
    # in the morning came to the site's file hours later, the runner reads the calendar every ten minutes
    import json
    import time as _t

    from uzivo import config, skupstina
    site = {"2026-12-02": [{"id": "a", "vrsta": "odbor", "sat": "09:30", "telo": "Одбор за финансије", "naslov": "x",
                            "stranica": "https://www.parlament.gov.rs/s1"},
                           {"id": "odbor-7", "vrsta": "odbor", "naslov": "z", "stranica": "https://www.parlament.gov.rs/s7"},
                           {"id": "gone", "vrsta": "odbor", "sat": "15:00", "naslov": "w"}],
            "2026-12-07": [{"id": "n", "vrsta": "odbor", "sat": "10:00", "naslov": "n"}]}
    read = [_t.time() - 300]
    state = lambda: json.dumps({"channels": {"Konferencije1": ["конференција за новинаре народне посланице Нине Кубуровић", "200"]},
                                "read": datetime.fromtimestamp(_t.time(), TZ).isoformat(),
                                "kalendar": {"read": datetime.fromtimestamp(read[0], TZ).isoformat(), "dani": {
                                    "2026-12-02": [{"id": "a", "vrsta": "odbor", "sat": "09:30", "naslov": "x",
                                                    "snimak": "https://arhiva.videonet.co.rs/filesnsrs/odbor/odbor2026120209.mp4"},
                                                   {"id": "k", "vrsta": "konferencija", "sat": "12:00",
                                                    "naslov": "конференција за новинаре народне посланице Нине Кубуровић"}],
                                    "2026-12-03": []}}})
    t = skupstina.Today(fetch_site=lambda: json.dumps({"dani": site}), fetch_channels=state, check_stream=lambda n: "200")
    monkeypatch.setattr(config, "SHOW_ASSEMBLY", True)
    t.read_events()
    at = datetime(2026, 12, 2, 12, 5, tzinfo=TZ)
    assert t.wanted(datetime(2026, 12, 3, 10, 0, tzinfo=TZ))  # the state is read on a day with nothing too: it brings days
    t.read_channels(at)
    w = t.what({"stanje": "nema_prenosa"}, now=at.timestamp())
    # the site's row where it has the event (its sitting's page), the new conference, the site's sitting the calendar
    # lacks; the event gone from the calendar is gone
    assert [e["id"] for e in w["danas"]] == ["a", "k", "odbor-7"] and w["danas"][0]["stranica"].endswith("/s1")
    assert w["danas"][0]["snimak"].endswith("odbor2026120209.mp4")  # the archive's file the logging found, added
    assert w["uzivo"] == {"k": "nsKonf"}  # its channel joined by the title
    assert w["dalje"][0] == "2026-12-07"  # tomorrow is empty by the fresher word
    read[0] = _t.time() - 1300  # the runner's reading of the calendar older than 20 minutes: the site's file alone
    t.asked_at = 0
    t.read_channels(at)
    assert [e["id"] for e in t.what({}, now=at.timestamp())["danas"]] == ["a", "odbor-7", "gone"]


def test_the_player_chooses_among_every_channel_that_goes():
    # 2 Dec 2026, the maintainer: "nema potrebe da stavljamo prenos na sajtu skupstine ako imamo plejer kod nas koji
    # radi kao i switcher izmedju kanala"
    assert odbori.channel_name("Прва седница Одбора за заштиту животне средине 02.12.2026. у 09.30 часова") == \
        "Прва седница Одбора за заштиту животне средине"
    going = [{"kanal": "Odbori 2", "tok": "nsOdbor2", "naslov": "Седница Одбора за уставна питања и законодавство"},
             {"kanal": "Odbori 7", "tok": "nsOdbor7", "naslov": "Друга седница Одбора за здравље 30.11.2026. у 13.00 часова"},
             {"kanal": "Odbori 9", "tok": "evil\"><script>", "naslov": "x"}]
    w = {**what({"2026-11-30-a": "nsOdbor2"}), "kanali": going}
    html = page(_snap(False), cyr=False, site="/", tz=TZ, skupstina=w)
    box = html[html.index('<div class="dsk-kan"'):]
    box = box[:box.index("</div>")]
    assert 'role="group" aria-label="Uživo sada"' in box
    # joined to one row for sure: its row's id and our short name; not joined: the broadcaster's title, without the hour
    assert 'data-hls="nsOdbor2" data-izbor="2026-11-30-a" data-naziv="Ustav" aria-pressed="false">Ustav</button>' in box
    assert 'data-hls="nsOdbor7" data-izbor="nsOdbor7" data-naziv="Druga sednica Odbora za zdravlje"' in box
    assert "13.00" not in box and "evil" not in box and "<script" not in box and box.count("<button") == 2
    assert "Друга седница Одбора за здравље" in page(_snap(False), cyr=True, site="/", tz=TZ, skupstina=w)
    assert all(len(b) for b in box.split("<button")[1:])
    # the hall first while it sits
    hall = page(_snap(True), cyr=False, site="/", tz=TZ, skupstina={**w, "video": "abcdefghijk", "kanali": going[:1]})
    k = hall[hall.index('<div class="dsk-kan"'):]
    assert k.index('data-izbor="sala"') < k.index('data-hls="nsOdbor2"') and 'data-yt="abcdefghijk" data-t="0"' in k
    # one broadcast going, or none: no chooser
    assert 'class="dsk-kan"' not in page(_snap(False), cyr=False, site="/", tz=TZ, skupstina={**w, "kanali": going[:1]})
    assert 'class="dsk-kan"' not in page(_snap(True), cyr=False, site="/", tz=TZ, skupstina={**w, "video": "abcdefghijk", "kanali": []})


def test_the_service_offers_only_the_channels_whose_stream_goes(monkeypatch):
    import json
    import time as _t

    from uzivo import config, skupstina
    state = json.dumps({"channels": {"Odbori 1": ["Седница Одбора за здравље", "404"], "Odbori 2": ["Нешто друго", ""],
                                     "Odbori 3": ["", ""], "Ostalo1": ["Састанак", ""]},
                        "read": datetime.fromtimestamp(_t.time() - 60, TZ).isoformat()})
    asked = []
    t = skupstina.Today(fetch_site=lambda: json.dumps({"dani": {"2026-12-02": []}}), fetch_channels=lambda: state,
                        check_stream=lambda n: asked.append(n) or {"nsOdbor1": "200", "nsOdbor2": "404"}[n])
    monkeypatch.setattr(config, "SHOW_ASSEMBLY", True)
    t.read_events()
    t.days = {"2026-12-02": [{"id": "x", "vrsta": "odbor", "sat": "09:00", "naslov": "y"}]}
    at = datetime(2026, 12, 2, 12, 0, tzinfo=TZ)
    t.read_channels(at)
    assert asked == ["nsOdbor1", "nsOdbor2"]  # every known channel with a title, none without one or not known
    assert t.going() == [{"kanal": "Odbori 1", "tok": "nsOdbor1", "naslov": "Седница Одбора за здравље"}]
    assert t.what({}, now=at.timestamp())["kanali"] == t.going()
    t.read_at = _t.time() - 3600  # nothing fresh: none offered
    assert t.going() == []


def test_a_finished_sittings_summary_stands_under_its_name_with_its_sources():
    # 2 Dec 2026, the maintainer: "moze na stranu - nek stoji / 2 u redu je ovako"
    sz = [{"t": "Odbor je izabrao za predsednika Imrea Krizmanića.", "izvor": "objava"},
          {"t": "Predsedavajući je rekao da su kandidati dogovoreni.", "izvor": "prepis"},
          {"t": "Na kraju je predložio novu sednicu.", "izvor": "prepis"},
          {"t": "Bez izvora.", "izvor": "drugo"}, {"t": "  ", "izvor": "objava"}, "x"]
    ev = {**days()["2026-11-30"][2], "sazetak": sz}
    row = odbori.row(ev, "zavrsena", cyr=False, site="/")
    assert ('<span class="dsk-sz"><span class="dsk-sz-p">Odbor je izabrao za predsednika Imrea Krizmanića. '
            '<span class="dsk-izv">objava Skupštine</span></span>') in row  # the first sentence stands, its source after it
    fold = row[row.index('<details class="dsk-sz-vise" id="sz-2026-11-30-a"><summary>još</summary>'):]
    # the rest under "još", one word of the source after a run of sentences from it
    assert ('Predsedavajući je rekao da su kandidati dogovoreni. Na kraju je predložio novu sednicu. '
            '<span class="dsk-izv">automatski prepis</span>') in fold
    assert "Bez izvora" not in row and "dsk-ima-sz" in row  # no sentence of no known source; the name not muted
    cyr = odbori.row(ev, "zavrsena", cyr=True, site="/")
    assert "Одбор је изабрао за председника Имреа Кризманића." in cyr and "објава Скупштине" in cyr and "аутоматски препис" in cyr
    short = odbori.row({**ev, "sazetak": sz[:1]}, "zavrsena", cyr=False, site="/")
    assert "<details" not in short and "objava Skupštine" in short  # one sentence: nothing to open
    for st in ("uzivo", "zakazana"):  # a sitting not over says none
        assert "dsk-sz" not in odbori.row(ev, st, cyr=False, site="/")
    assert "dsk-sz" not in odbori.row(days()["2026-11-30"][2], "zavrsena", cyr=False, site="/")  # without it, as before
    assert "Imrea Krizmanića" in page(_snap(False), cyr=False, site="/", tz=TZ,
                                      skupstina={**what(), "danas": [ev if e["id"] == ev["id"] else e for e in days()["2026-11-30"]]})


def test_a_summary_once_written_goes_with_its_row(tmp_path):
    """data/<N>/odbori-sazeci/: a committee's sitting by the Assembly's id (odbor-<id>), whether the calendar lists it or
    not; its sentences with their sources; a link the row lacks; nothing for a row with none (2 Dec 2026)."""
    folder = tmp_path / "15" / dan_skupstine.SUMMARIES
    folder.mkdir(parents=True)
    say = [{"t": "Odbor je izabrao predsednicu.", "izvor": "objava"}, {"t": "Rasprave nije bilo.", "izvor": "prepis"}]
    for sid, extra in (("odbor-54125", {}), ("odbor-54140", {"linkovi": {"snimak": "https://x/odbor2026113015.mp4"}})):
        (folder / f"{sid}.json").write_text(json.dumps({"id": sid, "dan": "2026-11-30", "automatski": True,
                                                        "recenice": say, **extra}), encoding="utf-8")
    (folder / "prazan.json").write_text("{}", encoding="utf-8")
    summed = dan_skupstine.summaries(tmp_path, "15")
    assert set(summed) == {"odbor-54125", "odbor-54140"}
    d = dan_skupstine.day_events(CAL, SITTINGS, summed=summed)["2026-11-30"]
    by_id = {e["id"]: e for e in d}
    assert by_id["2026-11-30-a"]["sazetak"] == say  # joined to the calendar's row by the sitting
    assert by_id["odbor-54140"]["sazetak"] == say and by_id["odbor-54140"]["snimak"] == "https://x/odbor2026113015.mp4"
    assert all("sazetak" not in e for k, e in by_id.items() if k not in ("2026-11-30-a", "odbor-54140"))
    assert dan_skupstine.summaries(tmp_path, "14") == {}


def test_what_is_known_of_a_sitting_opens_under_its_row_before_it_begins_too(monkeypatch):
    # 2 Dec 2026, the maintainer: "mozda pod time da se rasiri info o sednici cak i pre nego sto pocne mozemo staviti na
    # primer ko su clanovi, ko je predsednik ako znamo koja je tema itd"
    import json

    from uzivo import config, skupstina
    body = "Одбор за уставна питања и законодавство"
    tela = {body: {"predsednik": {"ime": "Сања Савчић", "adresa": "poslanik/sanja-savcic", "grupa": "Студентска листа"},
                   "clanovi": [{"ime": "Ана Бабић", "adresa": "poslanik/ana-babic", "grupa": "СНС"},
                               {"ime": "Нико Нико", "adresa": "http://evil/x"}]}}
    evs = days()["2026-11-30"]
    a = next(e for e in evs if e["id"] == "2026-11-30-a")
    a = {**a, "dnevni_red": ["Избор председника Одбора", "Разно"]}
    w = {**what(), "danas": [a if e["id"] == a["id"] else e for e in evs], "tela": tela}
    html = page(_snap(False), cyr=False, site="https://zailiprotiv.rs/", tz=TZ, skupstina=w)
    r = html[html.index('id="sz-2026-11-30-a"') - 40:]
    r = r[:r.index("</details>")]
    assert "<summary>još</summary>" in r  # before it begins: nothing stands, all under "još"
    assert '<span class="dsk-inf-h">Dnevni red</span><ol><li>Izbor predsednika Odbora</li><li>Razno</li></ol>' in r
    assert ('<span class="dsk-inf-h">Predsednik</span><span class="dsk-inf-p"><a href="https://zailiprotiv.rs/poslanik/'
            'sanja-savcic">Sanja Savčić</a> <span class="g">Studentska lista</span>') in r
    assert "Zamenik predsednika" not in r  # not elected yet: not said
    assert '<li><a href="https://zailiprotiv.rs/poslanik/ana-babic">Ana Babić</a>' in r and "<li>Niko Niko</li>" in r
    assert "evil" not in html and "prisut" not in html.lower()  # membership only, never presence
    cyr = page(_snap(False), cyr=True, site="https://zailiprotiv.rs/", tz=TZ, skupstina=w)
    assert "https://zailiprotiv.rs/cir/poslanik/sanja-savcic\">Сања Савчић</a>" in cyr and "Чланови" in cyr and "Дневни ред" in cyr
    # live and over: the same fold; over, with the summary's first sentence standing above it
    sz = [{"t": "Izabran je predsednik.", "izvor": "objava"}, {"t": "Glasalo se bez rasprave.", "izvor": "prepis"}]
    over = odbori.row({**a, "_telo": tela[body], "sazetak": sz}, "zavrsena", cyr=False, site="/")
    assert over.index("Izabran je predsednik.") < over.index("<summary>još</summary>") < over.index("Glasalo se bez rasprave.")
    assert over.index("Glasalo se bez rasprave.") < over.index("Dnevni red") < over.index("Predsednik") < over.index("Članovi")
    assert "<summary>još</summary>" in odbori.row({**a, "_telo": tela[body]}, "uzivo", cyr=False, site="/")
    # a conference: no members; a row with nothing known: no fold, as before
    conf = next(e for e in evs if e["vrsta"] == "konferencija")
    assert "dsk-inf" not in odbori.row(conf, "zakazana", cyr=False, site="/")
    assert "<details" not in odbori.row(evs[1], "zakazana", cyr=False, site="/")
    # the service takes "tela" from the site's file and keeps the last good copy
    site_ = {"dani": {"2026-12-02": [{"id": "x", "vrsta": "odbor", "sat": "09:00", "naslov": "y"}]}, "tela": tela}
    t = skupstina.Today(fetch_site=lambda: json.dumps(site_), fetch_channels=lambda: "{}", check_stream=lambda n: "")
    t.read_events()
    assert t.tela == tela
    site_.pop("tela")
    t.read_events()
    assert t.tela == tela
    monkeypatch.setattr(config, "SHOW_ASSEMBLY", True)
    assert t.what({}, now=datetime(2026, 12, 2, 10, 0, tzinfo=TZ).timestamp())["tela"] == tela


def test_our_bills_stand_right_under_the_agenda_and_an_item_naming_one_is_its_link():
    # 2 Dec 2026, the conductor, of the first look: the bill's line stood under the members
    tela = {"predsednik": {"ime": "Сања Савчић"}, "clanovi": [{"ime": "Ана Бабић"}]}
    bills = [{"naslov": "Predlog zakona o nečemu", "adresa": "predlog/zakon-o-necemu"},
             {"naslov": "Predlog zakona o drugom", "adresa": "predlog/zakon-o-drugom"}]
    ev = {**days()["2026-11-30"][2], "predlozi": bills, "_telo": tela,
          "dnevni_red": ["Разматрање Предлог закона о нечему, у начелу", "Разно"]}
    r = odbori.row(ev, "zakazana", cyr=False, site="/")
    agenda = r[r.index("Dnevni red"):r.index("Predsednik")]
    assert '<li><a href="/predlog/zakon-o-necemu">Razmatranje Predlog zakona o nečemu, u načelu</a></li>' in agenda
    assert ('<span class="dsk-inf-p dsk-zak">Na dnevnom redu: <a href="/predlog/zakon-o-drugom">Predlog zakona o drugom</a>'
            in agenda)  # the one no item names: its line right under the agenda
    assert r.count("zakon-o-necemu") == 1 and 'class="dsk-z"' not in r  # not again under the name
    cyr = odbori.row(ev, "zakazana", cyr=True, site="/")
    assert '<a href="/cir/predlog/zakon-o-necemu">Разматрање Предлог закона о нечему, у начелу</a>' in cyr
    # no agenda: the line first in the fold, before the chair; no fold at all: under the name as before
    no_agenda = odbori.row({**ev, "dnevni_red": []}, "zakazana", cyr=False, site="/")
    assert no_agenda.index("dsk-zak") < no_agenda.index("Predsednik")
    alone = odbori.row({**ev, "dnevni_red": [], "_telo": {}}, "zakazana", cyr=False, site="/")
    assert "<details" not in alone and '<span class="dsk-z">Na dnevnom redu:' in alone


def test_the_members_fold_into_one_line_and_every_fold_closes_at_its_foot_too(monkeypatch):
    # 2 Dec 2026, the maintainer: "Može za te reči, nek stoji sklopljen / Daj opciju da se kartice sklope nazad isto"
    ev = {**days()["2026-11-30"][2], "_telo": {"clanovi": [{"ime": "Ана Бабић"}, {"ime": "Марко Илић"}]}}
    r = odbori.row(ev, "zakazana", cyr=False, site="/")
    foot = '<button type="button" class="dsk-zatvori" hidden tabindex="-1" aria-hidden="true"><i></i></button>'
    assert ('<details class="dsk-inf dsk-cl" id="cl-2026-11-30-a"><summary>Članovi (2)</summary><ul><li>Ana Babić</li>'
            '<li>Marko Ilić</li></ul>' + foot + "</details>") in r
    assert r.endswith(foot + "</details></span></span></div></li>")  # the row's own fold closes at its foot too
    assert "Чланови (2)" in odbori.row(ev, "zakazana", cyr=True, site="/")
    monkeypatch.setattr(odbori, "MEMBERS_FOLDED", False)
    assert '<span class="dsk-inf-h">Članovi</span><ul>' in odbori.row(ev, "zakazana", cyr=False, site="/")
    js = (Path(__file__).resolve().parents[1] / "live" / "uzivo" / "static" / "odbori.js").read_text(encoding="utf-8")
    assert 'closest(".dsk-zatvori")' in js and "scrollBy" in js  # closed from the foot: its line where the foot was
    css = (Path(__file__).resolve().parents[1] / "live" / "uzivo" / "static" / "live.css").read_text(encoding="utf-8")
    assert ".dsk-sz-vise[open] > summary { display: none; }" not in css  # open, the line stays and closes it


def test_a_committee_from_the_loggings_fresh_state_takes_the_sites_place(monkeypatch):
    # 2 Dec 2026, the calendar's worker: a chair newly elected reaches the page within ten minutes
    import json
    import time as _t

    from uzivo import config, skupstina
    site = {"dani": {"2026-12-02": [{"id": "a", "vrsta": "odbor", "sat": "09:30", "naslov": "x", "telo": "A"}]},
            "tela": {"A": {"clanovi": [{"ime": "Стари"}]}, "B": {"clanovi": [{"ime": "Б"}]}}}
    fresh = {"A": {"predsednik": {"ime": "Нови", "izvor": "obavestenje", "dan": "2026-12-02"}, "clanovi": []}}
    read = [_t.time() - 60]
    state = lambda: json.dumps({"channels": {}, "read": datetime.fromtimestamp(_t.time(), TZ).isoformat(),
                                "kalendar": {"read": datetime.fromtimestamp(read[0], TZ).isoformat(),
                                             "dani": {"2026-12-02": site["dani"]["2026-12-02"]}, "tela": fresh}})
    t = skupstina.Today(fetch_site=lambda: json.dumps(site), fetch_channels=state, check_stream=lambda n: "")
    monkeypatch.setattr(config, "SHOW_ASSEMBLY", True)
    t.read_events()
    at = datetime(2026, 12, 2, 10, 0, tzinfo=TZ)
    t.read_channels(at)
    tela = t.what({}, now=at.timestamp())["tela"]
    assert tela["A"] == fresh["A"] and tela["B"] == site["tela"]["B"]  # the fresh entry whole; the others the site's
    read[0] = _t.time() - 1300  # the state's calendar older than 20 minutes: the site's alone
    t.asked_at = 0
    t.read_channels(at)
    assert t.what({}, now=at.timestamp())["tela"] == site["tela"]
    assert skupstina.feed_bodies('<br>Odbori 3<br>') == {} and skupstina.feed_bodies('{"kalendar": {"tela": []}}') == {}


def test_a_chair_from_the_notice_where_the_page_of_the_composition_names_none_yet():
    rows = [{"kind": "committee", "body": "О", "name": n, "role": r, "group": "Г", "since": "2026-11-25"}
            for n, r in (("КРИЗМАНИЋ ИМРЕ", "члан"), ("СТЕФАНОВИЋ ГОРДАНА", "члан"), ("АНТИЋ ВЕРА", "члан"))]
    sittings = {"54134": {"id": "54134", "day": "2026-12-02", "bodies": [{"name": "О"}],
                          "izabran": {"председник": "др Имреа Кризманића", "заменик председника": "др Гордана Стефановић"}}}
    got = dan_skupstine.bodies(rows, chosen=dan_skupstine.chosen(sittings, rows))["О"]
    assert got["predsednik"] == {"ime": "Имре Кризманић", "grupa": "Г", "izvor": "obavestenje", "dan": "2026-12-02"}
    assert got["zamenik"]["izvor"] == "obavestenje" and [p["ime"] for p in got["clanovi"]] == ["Вера Антић"]
    # the page of the composition comes first
    rows[1] = {**rows[1], "role": "заменик председника", "since": "2026-12-03"}
    got = dan_skupstine.bodies(rows, chosen=dan_skupstine.chosen(sittings, rows))["О"]
    assert got["zamenik"] == {"ime": "Гордана Стефановић", "grupa": "Г", "izvor": "sastav", "dan": "2026-12-03"}
    assert got["predsednik"]["izvor"] == "obavestenje"
