from pathlib import Path

import pytest

from zailiprotiv import bills

FIXTURES = Path(__file__).parent / "fixtures"
TREATY = FIXTURES / "bills" / "2560-26_treaty_angola.pdf"


def test_treaty_memorandum():
    m = bills.read(TREATY)
    assert m.articles == [{"article": 99, "paragraph": 1, "points": [4]}]
    assert set(m.sections) >= {"basis", "reasons", "funds", "effects"}
    assert m.sections["funds"].startswith("Ocena potrebnih finansijskih sredstava")
    assert "nisu potrebna finansijska sredstva" in m.sections["funds"]


MEMO = """
                      I. ОСНОВНЕ ОДРЕДБЕ
Члан 1. Овим законом уређује се ...
                          ОБРАЗЛОЖЕЊЕ
                I. УСТАВНИ ОСНОВ ЗА ДОНОШЕЊЕ ЗАКОНА
Уставни основ за доношење овог закона садржан је у члану 97. тачка 6. и 15.
Устава Републике Србије, према коме Република Србија уређује и обезбеђује ...
                II. РАЗЛОЗИ ЗА ДОНОШЕЊЕ ЗАКОНА
Разлог за доношење закона је ...
и наставак реченице у новом реду.
                VI. ПРЕГЛЕД ОДРЕДБИ ЗАКОНА КОЈЕ СЕ МЕЊАЈУ
Члан 5. ...
                VII. РАЗЛОЗИ ЗА ДОНОШЕЊЕ ЗАКОНА ПО ХИТНОМ ПОСТУПКУ
Хитно је јер ...
"""


def test_domestic_memorandum_from_text():
    m = bills.memorandum(MEMO)
    assert m.articles == [{"article": 97, "paragraph": None, "points": [6, 15]}]
    assert m.sections["reasons"].endswith("и наставак реченице у новом реду.")
    assert "Члан 5" not in m.sections["reasons"]  # the overview of changed provisions isn't kept
    assert m.sections["urgency"].startswith("РАЗЛОЗИ ЗА ДОНОШЕЊЕ ЗАКОНА ПО ХИТНОМ ПОСТУПКУ")


def test_no_memorandum():
    assert bills.memorandum("Члан 1. Текст закона.").sections == {}


def test_bills_command(tmp_path, monkeypatch):
    import json
    from zailiprotiv import cli, skupstina
    url = "https://www.parlament.gov.rs/upload/archive/files/lat/pdf/predlozi_zakona/14_saziv/2560-26%20LAT.pdf"
    monkeypatch.setattr(skupstina, "fetch", lambda u: TREATY.read_bytes())
    laws = tmp_path / "laws.json"
    laws.write_text(json.dumps({"laws": {"L": {"title": "Zakon o potvrđivanju Ugovora", "bill_pdf": url}}}))
    assert cli.main(["bills", "--laws", str(laws), "--out", str(tmp_path / "bills")]) == 0
    law = json.loads(laws.read_text())["laws"]["L"]
    assert law["bill_file"] == "14_saziv_2560-26_lat.json"
    assert law["constitution"] == [{"article": 99, "paragraph": 1, "points": [4]}] and law["areas"] == []


@pytest.mark.parametrize("basis,expected", [
    ("Ustavni osnov za donošenje ovog zakona sadržan je u članu 97. Ustava Republike Srbije, kojim je između ostalog, "
     "u tački 2. predviđeno da Republika Srbija uređuje", [{"article": 97, "paragraph": None, "points": [2]}]),
    ("Ustavni osnov sadržan je u članu 97. stav 1. tač. 6, 13. i 17. Ustava Republike Srbije",
     [{"article": 97, "paragraph": 1, "points": [6, 13, 17]}]),
    ("Ustavni osnov sadržan je u odredbama člana 97. tač. 6, 7, 12. i 17. Ustava Republike Srbije",
     [{"article": 97, "paragraph": None, "points": [6, 7, 12, 17]}]),
    ("Ustavni osnov sadržan je u članu 97. stav 10. Ustava Republike Srbije", [{"article": 97, "paragraph": None,
                                                                              "points": [10]}]),
    ("Уставни основ садржан је у члану 99. став 1. тачка 4. Устава", [{"article": 99, "paragraph": 1, "points": [4]}]),
    ("Ustavni osnov sadržan je u članu 100. stav 1. i članu 102. stav 4. Ustava",
     [{"article": 100, "paragraph": 1, "points": []}, {"article": 102, "paragraph": 4, "points": []}]),
])
def test_constitutional_basis_in_its_many_spellings(basis, expected):
    assert bills.articles(basis) == expected


def test_arabic_numbered_headings():
    m = bills.read(FIXTURES / "bills" / "14_saziv_2249-25_-_lat..pdf")
    assert m.articles == [{"article": 97, "paragraph": None, "points": [10]}]
    assert {"basis", "reasons", "funds"} <= set(m.sections)
    assert m.sections["reasons"].startswith("Nakon izvršene evaluacije")  # the heading itself is not kept
    assert "Prioritetni razlog za izradu predmetnog propisa" in m.sections["reasons"]


def test_the_older_reader_still_reads_by_text():
    m = bills.read_text(FIXTURES / "bills" / "14_saziv_2249-25_-_lat..pdf")
    assert m.sections["reasons"].startswith("RAZLOZI ZA DONOŠENjE ZAKONA")


def test_the_older_reader_is_used_when_the_new_one_finds_nothing(monkeypatch):
    from zailiprotiv import citac
    monkeypatch.setattr(citac, "obrazlozenje", lambda pdf, pages: ({}, False, ""))
    m = bills.read(FIXTURES / "bills" / "14_saziv_2249-25_-_lat..pdf")
    assert m.sections["reasons"].startswith("RAZLOZI ZA DONOŠENjE ZAKONA")


def test_a_bill_without_a_memorandum():
    assert bills.read(FIXTURES / "bills" / "14_saziv_1242-24_-_lat..pdf").sections == {}


def test_ocr_headings_are_mended_so_the_reader_finds_the_memorandum():
    from zailiprotiv import bills
    text = ("ОБРАЗЛОЖЕЊЕ\nТУСТАВНИ ОСНОВ ЗА ДОНОШЕЊЕ ЗАКОНА\nУставни основ је члан 97. тачка 6. Устава\n"
            "П. РАЗЛОЗИ ЗА ДОНОШЕЊЕ ЗАКОНА\nразлог\nШ. ОБЈАШЊЕЊЕ ПОЈЕДИНАЧНИХ РЕШЕЊА\nчлан 1.\nТУ. ФИНАНСИЈСКА СРЕДСТВА\nнису потребна\n")
    memo = bills.memorandum(bills.ocr_headings(text))
    assert list(memo.sections) == ["basis", "reasons", "explained", "funds"] and memo.articles[0]["article"] == 97


def test_ocr_numerals_before_an_underscore_and_a_memorandum_without_sections():
    from zailiprotiv import bills
    text = ("ОБРАЗЛОЖЕЊЕ\nIL _ УСТАВНИ ОСНОВ ЗА ДОНОШЕЊЕ ЗАКОНА\nУставни основ је члан 97. тачка 6. Устава\nIL. _ РАЗЛОЗИ ЗА ДОНОШЕЊЕ ЗАКОНА\nразлог\n"
            "II. _ ОБЈАШЊЕЊЕ ПОЈЕДИНАЧНИХ РЕШЕЊА\nчлан 1.\nIV. _ АНАЛИЗА ЕФЕКАТА ЗАКОНА\nефекти\nУ. _ ФИНАНСИЈСКА СРЕДСТВА ПОТРЕБНА\nнису\n")
    assert list(bills.memorandum(bills.ocr_headings(text)).sections) == ["basis", "reasons", "explained", "effects", "funds"]
    plain = "ПРЕДЛОГ ЗАКОНА\nЧлан 1.\nтекст\n\nОБРАЗЛОЖЕЊЕ\n" + "Овим законом се мења казна за напад на запосленог у образовној установи. " * 8 + "\nИЗЈАВА О УСКЛАЂЕНОСТИ ПРОПИСА\nтабела\n"
    memo = bills.memorandum(plain)
    assert list(memo.sections) == ["reasons"] and "табела" not in memo.sections["reasons"] and "Члан 1." not in memo.sections["reasons"]
    assert not bills.memorandum("ПРЕДЛОГ ЗАКОНА\nЧлан 1.\n").sections


# A scanned MP's bill with the bill twice, in Cyrillic and then in Latin ijekavian (the amnesty bill, 9 Dec 2026), as
# OCR wrote it: "1." and "П." for the numerals, headings in small letters, and "IZJAVA О" with a Cyrillic О.
TWICE = """
ПРЕДЛОГ
Члан 1.
Ослобађају се од кривичног гоњења лица ...
I. ОБРАЗЛОЖЕЊЕ
1. Уставни основ за доношење закона
Уставни основ за доношење овог закона садржан је у члану 97. тачка 2. Устава Републике Србије.
П. Разлози за доношење закона
Предлагач сматра да даље кривично гоњење представља несразмеран одговор државе.
Ш. Објашњење основних правних института и појединачних решења
Чланом 1. одређује се круг лица.
ТУ. Финансијска средства потребна за спровођење закона
Није потребно запошљавање.
ИЗЈАВА О УСКЛАЂЕНОСТИ ПРОПИСА СА ПРОПИСИМА ЕВРОПСКЕ УНИЈЕ
г) Разлози за делимично испуњење: није примењиво.
PRIJEDLOG
Član 1.
I. OBRAZLOŽENJE
1. Ustavni osnov za donošenje zakona
Ustavni osnov za donošenje ovog zakona sadržan je u članu 97. tačka 2. Ustava.
TI. Razlozi za donošenje zakona
Predlagač smatra da je to nesrazmjeran odgovor države.
IZJAVA О USKLAĐENOSTI PROPISA SA PROPISIMA EVROPSKE
"""


def test_a_bill_scanned_twice_is_read_once_in_its_first_script():
    m = bills.memorandum(bills.ocr_headings(TWICE))
    assert set(m.sections) == {"basis", "reasons", "explained", "funds"}
    assert m.articles == [{"article": 97, "paragraph": None, "points": [2]}]
    assert m.sections["reasons"].endswith("несразмеран одговор државе.")  # not the Latin copy, not the title
    assert "запошљавање" in m.sections["funds"] and "ИЗЈАВА" not in m.sections["funds"]


def test_the_memorandum_title_is_not_the_reasons():
    assert bills._kind("OBRAZLOŽENJE") is None and bills._kind("ОБРАЗЛОЖЕЊЕ") is None
    assert bills._kind("Разлози за доношење закона") == "reasons"


def test_a_statement_in_mixed_scripts_ends_the_memorandum_without_sections():
    lines = ["ОБРАЗЛОЖЕЊЕ", "Разлог " * 60, "IZJAVA О USKLAĐENOSTI", "nije primjenjivo " * 30]
    m = bills.whole(lines)
    assert "primjenjivo" not in m.sections["reasons"]


def test_a_cyrillic_i_before_a_section_heading_is_its_numeral():
    text = ("1. Уставни основ за потврђивање споразума\nУставни основ је у члану 99. став 1 тачка 4. Устава.\n"
            "И. Разлози за потврђивање споразума\nСпоразум је потписан у Београду.\n")
    m = bills.memorandum(bills.ocr_headings(text))
    assert m.sections["reasons"].endswith("потписан у Београду.") and "потписан" not in m.sections["basis"]


def test_the_new_reader_keeps_the_first_of_each_part_and_stops_at_a_second_document(monkeypatch):
    from zailiprotiv import citac
    from zailiprotiv.citac import mapa, procitaj
    parts = [("propratni deo", "pismo"), ("ustavni osnov", "član 97. tačka 7."), ("razlozi", "prvi"), ("razlozi", "drugi"),
             ("pregled odredaba", "x"), (citac.DRUGI, "isto, drugim pismom"), ("sredstva", "posle drugog dokumenta")]
    monkeypatch.setattr(procitaj, "procitaj", lambda pdf, n: {"strane": [{"vrsta": "digitalna", "redovi": []}]})
    monkeypatch.setattr(mapa, "mapa", lambda dok, s_tekstom: {"delovi": [{"vrsta": v, "telo": t} for v, t in parts]})
    assert citac.obrazlozenje("x.pdf") == ({"basis": "član 97. tačka 7.", "reasons": "prvi"}, False, "pismo")
