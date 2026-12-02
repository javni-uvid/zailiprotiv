"""The Assembly's calendar (kalendar.py), from its answer for 16 Nov – 20 Dec 2026 as given on 30 Nov 2026 (cut to some
days), the broadcaster's archive of the Fifteenth's press conferences and the channel's feed of that day (cut)."""

from pathlib import Path

from zailiprotiv import kalendar

PAGES = Path(__file__).parent / "fixtures" / "pages"


def read(name: str) -> str:
    return (PAGES / name).read_text(encoding="utf-8")


def events():
    return kalendar.parse(read("kalendar-2026-11-16.html"), "2026-11-16")


def test_every_event_by_one_rule_in_its_order():
    ev = events()
    assert [e["day"] for e in ev] == sorted(e["day"] for e in ev)
    first = ev[0]
    assert (first["day"], first["hour"], first["kind"]) == ("2026-11-24", "10:00", "sala")
    assert first["title"] == "наставак Прве седнице Народне скупштине Републике Србије у Петнаестом сазиву"
    assert first["place"] == "Дом Народне скупштине, Трг Николе Пашића 13"
    after = ev[1]  # an hour as words: kept as written, with no hour of ours
    assert after["kind"] == "konferencija" and after["hour"] == ""
    assert after["when"] == "30 минута након завршетка Прве седнице Народне скупштине Републике Србије"
    assert after["document"].endswith("/15_saziv/Najava-KZN PG Studentska lista 2411.doc")
    kinds = {e["kind"] for e in ev}
    assert {"sala", "konferencija", "odbor", "ostalo"} <= kinds
    committees = [e for e in ev if e["kind"] == "odbor" and e["day"] == "2026-12-02"]
    assert len(committees) == 15 and committees[0]["hour"] == "09:30"  # convened two days ahead
    visit = [e for e in ev if e["day"] == "2026-12-04"][0]  # no document: the title alone
    assert visit["document"] == "" and visit["kind"] == "ostalo" and visit["hour"] == "12:30"


def test_a_group_is_named_only_word_for_word_and_no_mp_at_all():
    groups = ["Студентска листа", "Александар Вучић - Србија побеђује"]
    by_title = {e["title"]: kalendar.groups_named(e["title"], groups) for e in events() if e["kind"] == "konferencija"}
    assert by_title["конференција за новинаре Посланичке групе „Студентска листа“"] == ["Студентска листа"]
    assert by_title["конференција за новинаре народних посланика Миленка Јованова и Ане Брнабић"] == []
    assert by_title["конференција за новинаре народне посланице Ане Брнабић"] == []


def test_a_conference_is_tied_to_its_file_and_video_by_its_title():
    files = kalendar.archive_files(read("videonet-nsrsArhiva15K.htm"))
    videos = kalendar.feed_videos(read("youtube-feed.xml"))
    assert ("2026-11-25", "https://arhiva.videonet.co.rs/filesnsrs/konferencije/konf2026112512.mp4") in [(d, f) for d, _, f in files]
    ties = {(e["day"], e["title"]): kalendar.tie(e, files, videos) for e in events() if e["kind"] == "konferencija"}
    assert ties[("2026-11-25", "конференција за новинаре Посланичке групе „Студентска листа“")] == {
        "recording": "https://arhiva.videonet.co.rs/filesnsrs/konferencije/konf2026112512.mp4", "youtube": "D665kTDX2d4"}
    assert ties[("2026-11-25", "конференција за новинаре народних посланика Миленка Јованова и Ане Брнабић")] == {
        "recording": "https://arhiva.videonet.co.rs/filesnsrs/konferencije/konf2026112511.mp4", "youtube": "5m5VIrAURKg"}
    assert ties[("2026-11-30", "конференција за новинаре народне посланице Ане Брнабић")] == {}  # not in the archive yet


def test_a_span_into_the_next_year():
    page = '<li class="date">четвртак, 31. децембар</li><li class="date">петак, 1. јануар</li><li class="">10.00 - x</li>'
    assert [e["day"] for e in kalendar.parse(page, "2026-12-20")] == ["2027-01-01"]


def test_the_key_is_the_day_and_the_title():
    e = events()[0]
    assert kalendar.key(e).startswith("2026-11-24-") and kalendar.key(e) == kalendar.key(dict(e))


def test_the_hall_is_only_a_plenary_sitting():
    """2 Dec 2026: "sednic" stood in "потпредседнице", so a Deputy Speaker's meeting was a sitting in the hall."""
    hall = [
        "Прва седница Народне скупштине Републике Србије у Петнаестом сазиву",
        "наставак Прве седнице Народне скупштине Републике Србије у Петнаестом сазиву",
        "Девето ванредно заседање Народне скупштине Републике Србије у Четрнаестом сазиву",
        "Четврта посебна седница Народне скупштине у Четрнаестом сазиву",
        "Дан за гласање о тачкама дневног реда Друге седнице Првог редовног заседања Народне скупштине Републике Србије"
        " у 2024. години",
    ]
    not_hall = [
        "састанак потпредседнице Народне скупштине Марије Бјелобрк са амбасадором Италије у Србији",
        "састанак председнице Народне скупштине са амбасадором Јапана у Републици Србији",
        "консултације представника посланичких група о даљем току Прве седнице Народне скупштине Републике Србије"
        " у Петнаестом сазиву",
        "обраћање председнице Народне скупштине на Првој седници неформалне Парламентарне групе",
        "симулација седнице Народне скупштине за студенте Факултета политичких наука",
        "полагање заклетве судија Уставног суда пред председницом Народне скупштине",
    ]
    assert [kalendar.kind(t) for t in hall] == ["sala"] * len(hall)
    assert [kalendar.kind(t) for t in not_hall] == ["ostalo"] * len(not_hall)
    assert kalendar.kind("Двадесета седница Одбора за финансије") == "odbor"


def test_a_committees_file_in_the_archive_only_where_it_is_sure():
    """2 Dec 2026: the broadcaster's archive of the committees (cut from its pages of that day), a page per committee."""
    pages = kalendar.committee_pages(read("videonet-nsrsArhiva15O.htm"))
    assert pages["Одбор за заштиту животне средине"] == "https://www.videonet.co.rs/nsrsArhiva15O-Zivotna.htm"
    assert len(pages) == 3
    asked = []
    fetch = lambda u: asked.append(u) or read("videonet-nsrsArhiva15O-Zivotna.htm")
    files = kalendar.committee_recording(pages, "Одбор за заштиту  животне средине", fetch)  # word for word, any spacing
    mp4 = "https://arhiva.videonet.co.rs/filesnsrs/odbor/odbor2026120209.mp4"
    assert files == [("01", "2026-12-02", mp4)] and asked == [pages["Одбор за заштиту животне средине"]]
    assert kalendar.committee_recording(pages, "Одбор за здравље и породицу", fetch) == [] and len(asked) == 1
    assert kalendar.committee_file(files, "2026-12-02", "09:30", ["09:30"]) == mp4
    assert kalendar.committee_file(files, "2026-12-03", "09:30", ["09:30"]) == ""  # another day
    # two sittings of it that day: only the file with the sitting's hour in its name, the other none
    assert kalendar.committee_file(files, "2026-12-02", "09:30", ["09:30", "14:00"]) == mp4
    assert kalendar.committee_file(files, "2026-12-02", "14:00", ["09:30", "14:00"]) == ""
    two = files + [("02", "2026-12-02", mp4.replace("09.mp4", "09b.mp4"))]
    assert kalendar.committee_file(two, "2026-12-02", "09:30", ["09:30"]) == ""  # one sitting, two files: not sure
    assert kalendar.committee_file(two, "2026-12-02", "09:30", ["09:30", "09:30"]) == ""  # the same hour twice
