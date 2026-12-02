"""A committee's agenda from its notice (pozivi.py; 2 Dec 2026): the items as written, or nothing where not sure. The
texts are as the Assembly's notices of the Fourteenth and the Fifteenth gave them (DOCX, a PDF's text, a scan's OCR)."""

import io
import zipfile

from zailiprotiv import pozivi

SCAN = """САЗИВАМ
ПРВУ СЕДНИЦУ ОДБОРА ЗА ФИНАНСИЈЕ, РЕПУБЛИЧКИ БУЏЕТ И КОНТРОЛУ ТРОШЕЊА ЈАВНИХ СРЕДСТАВА
За ову седницу одређен је следећи
Дневни ред:

1. Избор председника Одбора;

2. Избор заменика председника Одбора.

Седница ће се одржати у Дому Народне скупштине, у Београду,
"""


def test_a_scans_items_as_written():
    assert pozivi.agenda(SCAN, ocr=True) == ["Избор председника Одбора;", "Избор заменика председника Одбора."]


def test_a_wrapped_item_is_joined_and_a_dash_item_comes_first():
    text = ("Д н е в н и   р е д:\n- Усвајање записника 15. седнице Одбора,\n"
            "1. Разматрање Предлога закона о нечему, који је поднела Влада\n(број 011-1981/25 од 9. октобра 2025. године), у начелу.\n"
            "Седница ће се одржати")
    assert pozivi.agenda(text) == ["Усвајање записника 15. седнице Одбора,",
                                   "Разматрање Предлога закона о нечему, који је поднела Влада "
                                   "(број 011-1981/25 од 9. октобра 2025. године), у начелу."]


def test_one_unnumbered_item_and_a_number_without_a_space():
    assert pozivi.agenda("Дневни ред\n\nРазматрање Предлога закона о науци, у начелу.\n\nСедница ће") == [
        "Разматрање Предлога закона о науци, у начелу."]
    assert pozivi.agenda("Дневни ред:\n1.Разматрање Извештаја од 01.01.2024. до 31.12.2024. године;\n2.Разно.\n",
                         wrapped=False) == ["Разматрање Извештаја од 01.01.2024. до 31.12.2024. године;", "Разно."]


def test_nothing_where_not_sure():
    assert pozivi.agenda("САЗИВАМ седницу") is None  # no heading
    assert pozivi.agenda("Дневни ред:\n1. Прво;\n3. Треће.") is None  # a number skipped
    assert pozivi.agenda("Дневни ред:\nУвод\nи још\n1. Прво.") is None  # words before the first item
    assert pozivi.agenda("Дневни ред:\n1. Прво\n2. Друго.") is None  # an item not ending as an item ends
    assert pozivi.agenda("Дневни ред:\n1. Избор председника Одбора;\n2. Избор зaменика.", ocr=True) is None  # a Latin "a"
    assert pozivi.agenda("Дневни ред:\n1. Разно, у сали III.") is None  # where it sits is no item
    # a DOCX's groups of items ("1. Иницијативе за посете" and its own 1., 2. …): not sure
    assert pozivi.agenda("Д н е в н и  р е д\n-    Усвајање записника\n1. Иницијативе за посете\n1. Позив;",
                         wrapped=False) is None
    assert pozivi.agenda("Дневни ред\n1. А;\nГрупа\n2. Б.", wrapped=False) is None


def docx(paragraphs):
    body = "".join(
        f'<w:p><w:pPr>{"<w:numPr><w:ilvl w:val=\"0\"/><w:numId w:val=\"3\"/></w:numPr>" if n else ""}</w:pPr>'
        f'<w:r><w:t xml:space="preserve">{t}</w:t></w:r></w:p>' for t, n in paragraphs)
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        z.writestr("word/document.xml", f'<w:document><w:body>{body}</w:body></w:document>')
    return out.getvalue()


def test_a_docx_numbered_by_word():
    body = docx([("Д н е в н и    р е д", False), ("Разматрање Предлога закона о спорту, у начелу;", True),
                 ("Разно &amp; остало.", True), ("Седница ће се одржати у сали III.", False)])
    assert pozivi.read(body, "saziv.docx") == {"izvor": "tekst", "dnevni_red": [
        "Разматрање Предлога закона о спорту, у начелу;", "Разно & остало."]}


def test_a_scan_read_twice_must_agree(monkeypatch):
    monkeypatch.setattr("zailiprotiv.bills.text_of", lambda pdf: "")
    assert pozivi.read(b"%PDF-1.4", "p.pdf", ocr=lambda pdf, dpi, psm: SCAN) == {
        "izvor": "ocr", "dnevni_red": ["Избор председника Одбора;", "Избор заменика председника Одбора."]}
    other = lambda pdf, dpi, psm: SCAN if dpi == 300 else SCAN.replace("заменика", "заменина")
    assert pozivi.read(b"%PDF-1.4", "p.pdf", ocr=other) == {"nije": "sken: dva čitanja se ne slažu"}
    assert pozivi.read(b"\xd0\xcf\x11", "s.doc") == {"nije": "nije PDF ni DOCX (.doc)"}


def test_the_notices_wanted_and_their_addresses(tmp_path):
    import json
    (tmp_path / "kalendar.json").write_text(json.dumps({"events": {
        "a": {"kind": "odbor", "document": "https://x/15_saziv/Odbor za KIM.PDF"},
        "b": {"kind": "sala", "document": "https://x/sala.pdf"}}}), encoding="utf-8")
    (tmp_path / "odbori.json").write_text(json.dumps({"sittings": {"1": {"documents": [
        {"kind": "poziv", "url": "https://x/15_saziv/Odbor za KIM.PDF"}, {"kind": "zapisnik", "url": "https://x/z.pdf"}]}}}),
        encoding="utf-8")
    assert pozivi.wanted(tmp_path) == ["https://x/15_saziv/Odbor za KIM.PDF"]
    assert pozivi.address("https://x/15_saziv/Odbor za KIM.PDF") == "https://x/15_saziv/Odbor%20za%20KIM.PDF"
    assert pozivi.address("https://x/a%20b.pdf") == "https://x/a%20b.pdf"


def test_the_command_reads_each_notice_once_and_asks_again_what_it_did_not_get(tmp_path, monkeypatch):
    import json
    import urllib.error
    from types import SimpleNamespace

    from zailiprotiv.cli import assembly, common
    (tmp_path / "15").mkdir()
    (tmp_path / "15" / "kalendar.json").write_text(json.dumps({"events": {
        k: {"kind": "odbor", "document": f"https://x/{k}.docx"} for k in ("a", "b", "c")}}), encoding="utf-8")
    asked = []

    def fetch(u):
        asked.append(u)
        if u.endswith("b.docx"):
            raise urllib.error.URLError("down")
        if u.endswith("c.docx"):
            raise urllib.error.HTTPError(u, 404, "", None, None)
        return docx([("Дневни ред:", False), ("Разно.", True)])
    monkeypatch.setattr(common, "ROOT", tmp_path)
    monkeypatch.setattr(common, "CONVOCATION", "15")
    monkeypatch.setattr(assembly.skupstina, "fetch", fetch)
    assert assembly.pozivi_cmd(SimpleNamespace(most=40, todo=False)) == 0
    kept = json.loads((tmp_path / "15" / "pozivi.json").read_text(encoding="utf-8"))["pozivi"]
    assert kept["https://x/a.docx"]["dnevni_red"] == ["Разно."] and kept["https://x/c.docx"]["nije"] == "nije preuzet (404)"
    assert "https://x/b.docx" not in kept
    asked.clear()
    assert assembly.pozivi_cmd(SimpleNamespace(most=40, todo=False)) == 0 and asked == ["https://x/b.docx"]
