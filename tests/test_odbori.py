"""The committees' sittings (odbori.py), from the Assembly's pages as they were on 30 Nov 2026, cut to the parts read."""

from pathlib import Path

from zailiprotiv import odbori

PAGES = Path(__file__).parent / "fixtures" / "pages"
BASE = "https://www.parlament.gov.rs"


def page(name: str) -> str:
    return (PAGES / name).read_text(encoding="utf-8")


def test_a_sitting_with_its_documents_and_recording():
    url = BASE + "/45._седница_Одбора_за_уставна.53918.43.html"
    bills = {"14_saziv_2444-26_lat.json": "Predlog zakona o Pravosudnoj akademiji",
             "14_saziv_2594-26_lat..json": "Predlog zakona o izmeni i dopuni Zakona o javnom dugu",
             "x.json": "Predlog zakona o javnom dugu"}  # a shorter title inside a longer one joins nothing
    s = odbori.read(page("odbor-sednica.53918.43.html"), url, bills)
    assert (s["id"], s["day"], s["number"]) == ("53918", "2026-08-25", "45.")
    assert s["title"] == "45. седница Одбора за уставна питања и законодавство"
    assert [b["name"] for b in s["bodies"]] == ["Одбор за уставна питања и законодавство"]
    assert s["recordings"] == ["https://arhiva.videonet.co.rs/filesnsrs/odbor/odbor2026082518.mp4"]
    assert [d["kind"] for d in s["documents"]] == ["poziv", "izvestaj", "zapisnik"]
    assert s["documents"][2]["url"].endswith("/zapisnik_odbori/14_saziv/ZAPISNIK 45. ODB USTAV.docx")
    joined = {b["bill"]: b["matched"] for b in s["bills"]}
    assert joined == {"14_saziv_2444-26_lat.json": "Predlog zakona o Pravosudnoj akademiji",
                      "14_saziv_2594-26_lat..json": "Predloga zakona o izmeni i dopuni Zakona o javnom dugu"}
    # a named title runs past a comma ("…za 2026. godinu, sa Predlogom odluke …"); the join finds a title inside it
    assert any(n.startswith("Predlog zakona o izmenama i dopuni Zakona o budžetu Republike Srbije za 2026. godinu, sa ")
               for n in s["named"])
    assert all(n.lower().startswith("predlog") and " zakona " in n for n in s["named"])


def test_nothing_of_who_came_is_kept():
    """The maintainer, 30 Nov 2026: "nemoj raditi to sa prisustvom". The page names who chaired and who came; none of it
    is kept, nor is the text."""
    html = page("odbor-sednica.54110.43.html")
    assert "присуствовали" in html and "Југослав Ристић" in html
    s = odbori.read(html, BASE + "/Прва_седница_Одбора_за_административно-буџетска.54110.43.html")
    kept = repr(s)
    assert "Ристић" not in kept and "Ristić" not in kept and "присуств" not in kept
    assert set(s) == {"id", "url", "day", "title", "number", "bodies", "documents", "recordings", "named", "bills", "izabran"}
    # who was elected chair and deputy chair is an office, kept as the notice writes it (2 Dec 2026)
    assert set(s["izabran"]) == {"председник", "заменик председника"} and "Фуштара" in s["izabran"]["председник"]
    assert (s["number"], s["day"]) == ("Прва", "2026-11-26")


def test_several_sittings_on_one_page_without_a_recording():
    s = odbori.read(page("odbor-sednica.53968.43.html"), BASE + "/15,_16._и_17._седница_Одбора_за_контролу.53968.43.html")
    assert s["number"] == "15, 16. и 17." and s["recordings"] == []
    assert [d["kind"] for d in s["documents"]] == ["poziv", "poziv", "poziv"]


def test_the_listing_keeps_committee_sittings_and_stops_at_what_is_known():
    listing = BASE + "/радна-тела.5209.html"
    pages = {
        listing: '<a href="/52._седница_Одбора_за_спољне.54017.43.html">52. седница Одбора за спољне послове</a>'
                 '<a href="/Чланови_Одбора_састали.54016.43.html">Чланови Одбора за спољне послове састали се са амбасадором</a>'
                 '<a href="/Јавно_слушање.54015.43.html">Јавно слушање Одбора за финансије</a>'
                 '<a href="/Прва_седница_Народне.54098.43.html">Прва седница Народне скупштине</a>'
                 '<a href="?offset=1">2</a>',
        listing + "?offset=1": '<a href="/4._седница_Пододбора_за_спорт.53000.43.html">4. седница Пододбора за спорт</a>'
                               '<a href="?offset=2">3</a>',
        listing + "?offset=2": '<a href="/1._седница_Анкетног_одбора.52000.43.html">Прва седница Анкетног одбора</a>',
    }
    get = lambda u: pages[u].encode()
    assert [odbori.page_id(u) for u, _ in odbori.listed(listing, get)] == ["54017", "53000", "52000"]
    assert [odbori.page_id(u) for u, _ in odbori.listed(listing, get, known={"54017"})] == ["54017"]


def test_named_bills_end_where_the_title_ends():
    text = ("Odbor je razmotrio Predlog zakona o budžetu Republike Srbije za 2027. godinu, koji je podnela Vlada. "
            "Na Predlog zakona podneto je 14 amandmana. Predloga zakona o slobodnim zonama, koji je podneo poslanik.")
    assert odbori.named(text) == ["Predlog zakona o budžetu Republike Srbije za 2027. godinu",
                                  "Predloga zakona o slobodnim zonama"]
    budget = "Predlog zakona o budžetu Republike Srbije za 2026. godinu, sa Predlogom odluke o davanju saglasnosti"
    assert odbori.named(budget + ", koji je podnela Vlada.") == [budget]
    assert odbori.join_bills(budget, {"b.json": budget}) == [{"bill": "b.json", "matched": budget}]


def test_two_bills_of_one_title_join_neither():
    assert odbori.join_bills("Predlog zakona o potvrđivanju Sporazuma", {"a": "Predlog zakona o potvrđivanju Sporazuma",
                                                                        "b": "Predlog zakona o potvrđivanju Sporazuma"}) == []


def test_the_command_reads_only_what_is_new_and_commits_nothing_when_nothing_is(tmp_path, monkeypatch, capsys):
    import json
    from zailiprotiv import cli, skupstina
    from zailiprotiv.cli import common
    monkeypatch.setattr(common, "ROOT", tmp_path)
    (tmp_path / "14").mkdir()
    url = BASE + "/45._седница_Одбора_за_уставна.53918.43.html"
    monkeypatch.setattr(odbori, "listed", lambda listing, known=frozenset(): [(url, "45. седница Одбора")])
    asked = []
    monkeypatch.setattr(skupstina, "fetch", lambda u: asked.append(u) or page("odbor-sednica.53918.43.html").encode())
    assert cli.main(["--convocation", "14", "odbori", "--recent", "0"]) == 0
    path = tmp_path / "14" / "odbori.json"
    first = path.read_text(encoding="utf-8")
    assert json.loads(first)["sittings"]["53918"]["day"] == "2026-08-25" and asked == [url]
    assert cli.main(["--convocation", "14", "odbori", "--recent", "0"]) == 0
    assert asked == [url] and path.read_text(encoding="utf-8") == first  # nothing asked, nothing changed
    # the Fifteenth's file keeps none of it: a sitting outside a convocation's dates is not its own
    (tmp_path / "15").mkdir()
    assert cli.main(["--convocation", "15", "odbori", "--recent", "0"]) == 0
    assert json.loads((tmp_path / "15" / "odbori.json").read_text(encoding="utf-8"))["sittings"] == {}


def test_a_title_several_bills_share_joins_the_one_in_procedure_that_day():
    bills = {"2024.json": {"title": "Predlog zakona o izmenama Zakona o akcizama", "submitted": "2024-10-01", "passed": "2024-11-27"},
             "2026.json": {"title": "Predlog zakona o izmenama Zakona o akcizama", "submitted": "2026-08-07", "passed": "2026-08-31"}}
    text = "Predlog zakona o izmenama Zakona o akcizama"
    assert odbori.join_bills(text, bills, "2026-08-25") == [{"bill": "2026.json", "matched": text}]
    assert odbori.join_bills(text, bills, "2025-06-01") == []  # neither in procedure: none
    assert odbori.join_bills(text, bills) == []  # no day: none


def test_dashes_and_quotes_compare_as_one_and_an_abbreviation_ends_no_title():
    title = "Predlog zakona o potvrđivanju Sporazuma o imunitetima organizacije – INTERPOL"
    assert odbori.join_bills("Predloga zakona o potvrđivanju Sporazuma o imunitetima organizacije - INTERPOL",
                             {"i.json": title}) == [{"bill": "i.json", "matched":
                                                     "Predloga zakona o potvrđivanju Sporazuma o imunitetima organizacije - INTERPOL"}]
    assert odbori.named("Razmotren je Predlog zakona o potvrđivanju Izmene i dopune br. 2 Sporazuma o zajmu, koji je "
                        "podnela Vlada.") == ["Predlog zakona o potvrđivanju Izmene i dopune br. 2 Sporazuma o zajmu"]


def test_a_month_by_its_whole_word_and_a_day_the_calendar_has_not_is_no_day():
    """"јул" was read as "јун" by its first letters (30 Nov 2026): every July's sitting dated June, and 51578's
    "31. јул 2025." no day at all."""
    import datetime
    from zailiprotiv import kalendar
    assert odbori._day("Четвртак, 31. јул 2025.") == "2025-07-31" and odbori._day("Уторак, 30. јун 2025.") == "2025-06-30"
    assert odbori._day("Среда, 3. септембрa 2026.") == "2026-09-03"  # the Assembly's Latin "a" and the genitive
    assert odbori._day("Понедељак, 31. јун 2025.") == ""
    assert kalendar._day("среда, 1. јул", datetime.date(2026, 7, 1)) == "2026-07-01"
    assert kalendar._day("понедељак, 31. јун", datetime.date(2025, 6, 1)) == ""


def test_a_latin_listing_names_each_sitting_by_its_cyrillic_twin():
    """The Eleventh's to the Thirteenth's committees are listed in Latin only (2 Dec 2026): a sitting's Latin page has
    a Cyrillic twin with the next lower number, and the sitting is kept under the twin's."""
    listing = BASE + "/aktivnosti/narodna-skupstina/arhiva-aktivnosti/saziv-od-3-juna-2016/radna-tela.4186.html"
    pages = {listing: '<a href="/Peta_sednica_Odbora_za_dijasporu.30459.941.html">Peta sednica Odbora za dijasporu</a>'
                      '<a href="/Treće_javno_slušanje.30417.941.html">Treće javno slušanje Odbora</a>'}
    got = odbori.listed(listing, lambda u: pages[u].encode())
    assert got == [(BASE + "/sednica.30458.43.html", "Peta sednica Odbora za dijasporu")]
    assert odbori.page_id(BASE + "/Peta_sednica.30459.941.html") == "30458" == odbori.page_id(got[0][0])
    assert odbori.latin_page("30458") == BASE + "/sednica.30459.941.html"
    assert odbori.same_title("Пета седница Одбора за дијаспору ", "Peta  sednica odbora za dijasporu")
    assert not odbori.same_title("Шеста седница Одбора за дијаспору", "Peta sednica Odbora za dijasporu")


def test_a_latin_page_is_read_as_a_cyrillic_one():
    s = odbori.read(page("odbor-sednica.48276.941.html"), BASE + "/sednica.48276.941.html")
    assert (s["id"], s["day"], s["number"]) == ("48275", "2023-10-26", "33.")
    assert [b["name"] for b in s["bodies"]] == ["Odbor za ustavna pitanja i zakonodavstvo"]
    assert s["recordings"] == ["https://arhiva.videonet.co.rs/filesnsrs/odbor/odbor2023102614.mp4"]
    assert [d["kind"] for d in s["documents"]] == ["poziv", "dokument"]


def test_the_twin_is_read_when_its_title_is_the_listed_one_else_the_latin_page(tmp_path, monkeypatch):
    import json
    from zailiprotiv import cli, skupstina
    from zailiprotiv.cli import common
    monkeypatch.setattr(common, "ROOT", tmp_path)
    (tmp_path / "13").mkdir()
    latin_page = page("odbor-sednica.48276.941.html")
    cyrillic = latin_page.replace("33. sednica Odbora za ustavna pitanja i zakonodavstvo", "33. седница Одбора за уставна питања и законодавство")
    other = latin_page.replace("33. sednica Odbora za ustavna pitanja i zakonodavstvo", "Друга вест")
    listed = [(BASE + "/sednica.48275.43.html", "33. sednica Odbora za ustavna pitanja i zakonodavstvo"),
              (BASE + "/sednica.48300.43.html", "33. sednica Odbora za ustavna pitanja i zakonodavstvo")]
    monkeypatch.setattr(odbori, "listed", lambda listing, known=frozenset(): listed)
    served = {BASE + "/sednica.48275.43.html": cyrillic, BASE + "/sednica.48300.43.html": other,
              BASE + "/sednica.48301.941.html": latin_page}
    asked = []
    monkeypatch.setattr(skupstina, "fetch", lambda u: asked.append(u) or served[u].encode())
    assert cli.main(["--convocation", "13", "odbori", "--recent", "0", "--most", "1"]) == 0
    kept = json.loads((tmp_path / "13" / "odbori.json").read_text(encoding="utf-8"))["sittings"]
    assert list(kept) == ["48275"] and kept["48275"]["title"].startswith("33. седница")
    assert cli.main(["--convocation", "13", "odbori", "--recent", "0"]) == 0
    kept = json.loads((tmp_path / "13" / "odbori.json").read_text(encoding="utf-8"))["sittings"]
    assert kept["48300"]["url"] == BASE + "/sednica.48301.941.html" and kept["48300"]["id"] == "48300"
    assert asked == [BASE + "/sednica.48275.43.html", BASE + "/sednica.48300.43.html", BASE + "/sednica.48301.941.html"]
