import json

from zailiprotiv import skupstina
from zailiprotiv.translit import latin

BASE = "https://www.parlament.gov.rs"

# The shapes of the Assembly's pages, cut down: a listing of sittings with news in its margin, and a sitting whose
# agenda items link to their roll calls (one item with a sub-vote, one link to the same PDF twice).
LISTING = """<html><body>
<a href="/Седмо_ванредно_заседање_Народне.53524.43.html">Седмо ванредно заседање Народне скупштине</a>
<a href="/Трећа_седница_Првог_редовног.53241.43.html">Трећа седница Првог редовног заседања</a>
<a href="/Брнабић_на_самиту.54089.43.html">Брнабић на самиту Европске политичке заједнице</a>
<a href="/Прва_седница_Одбора_за_уставна.54125.43.html">Прва седница Одбора за уставна питања и законодавство</a>
<a href="/Чланови_српске_делегације_учествовали.54092.43.html">Чланови српске делегације учествовали на заседању Поткомитета за спољне послове Парламентарне скупштине Савета Европе у Њујорку</a>
<a href="/Одржане_консултације_уочи_конститутивне.54095.43.html">Одржане консултације уочи конститутивне седнице Народне скупштине</a>
<a href="/Sedmo_vanredno.53525.941.html">Sedmo vanredno zasedanje</a>
</body></html>"""

SITTING = """<html><body><ul>
<li><a href="https://www.parlament.gov.rs/upload/rezultati_glasanja/2026/1.pdf">Предлог закона о јавном
  тужилаштву, који је поднела Влада;</a></li>
<li><a href="/upload/rezultati_glasanja/2026/29.11.pdf">Предлог да се за члана Већа изабере</a></li>
<li><a href="/upload/rezultati_glasanja/2026/1.pdf">Предлог закона о јавном тужилаштву</a></li>
<li><a href="/upload/archive/files/lat/doc/stenografske_beleske/beleske.docx">Стенографске белешке</a></li>
</ul></body></html>"""


def test_sittings_from_listings_without_news():
    pages = {BASE + "/list": LISTING}
    found = skupstina.sittings(get=lambda u: pages[u].encode(), listings=[BASE + "/list", BASE + "/list"])
    assert [s.url for s in found] == [
        BASE + "/Седмо_ванредно_заседање_Народне.53524.43.html",
        BASE + "/Трећа_седница_Првог_редовног.53241.43.html",
    ]
    assert found[0].title == "Седмо ванредно заседање Народне скупштине"


def test_votes_on_a_sitting():
    found = skupstina.votes(SITTING, BASE + "/Седмо.53524.43.html")
    assert [(v.item, v.pdf) for v in found] == [
        ("Предлог закона о јавном тужилаштву, који је поднела Влада",
         BASE + "/upload/rezultati_glasanja/2026/1.pdf"),
        ("Предлог да се за члана Већа изабере", BASE + "/upload/rezultati_glasanja/2026/29.11.pdf"),
    ]


def test_index_reads_each_sitting():
    pages = {skupstina.LISTINGS[0]: LISTING, skupstina.LISTINGS[1]: "<p></p>",
             BASE + "/Седмо_ванредно_заседање_Народне.53524.43.html": SITTING,
             BASE + "/Трећа_седница_Првог_редовног.53241.43.html": "<p>no votes yet</p>"}
    found, later = skupstina.index(get=lambda u: pages[u].encode())
    assert [len(s.votes) for s in found] == [2, 0] and later == []


def test_requests_to_the_assembly_wait_their_turn(monkeypatch):
    """At least DELAY between two requests to one host, counted from the end of the last; another host waits not."""
    import io
    clock, slept = [100.0], []
    monkeypatch.setattr(skupstina, "_asked", {})
    monkeypatch.setattr(skupstina.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(skupstina.time, "sleep", lambda s: slept.append(round(s, 3)))
    monkeypatch.setattr(skupstina.urllib.request, "urlopen", lambda req, timeout: io.BytesIO(b"x"))
    skupstina.fetch(BASE + "/a.html")
    clock[0] += 0.25
    skupstina.fetch(BASE + "/b.html")
    skupstina.fetch("https://example.org/c")
    assert slept == [round(skupstina.DELAY - 0.25, 3)]


def test_vote_pdfs():
    assert skupstina.is_vote_pdf(BASE + "/upload/rezultati_glasanja/2026/20.pdf")
    assert skupstina.is_vote_pdf(BASE + "/upload/rezultati_glasanja/2026/osma_sednica/3.PDF")
    assert not skupstina.is_vote_pdf(BASE + "/upload/archive/files/lat/doc/x.docx")
    assert skupstina.is_vote_pdf(BASE + "/upload/archive/files/cir/doc/Listinzi/2024/2024.09.30%201.pdf")
    assert not skupstina.is_vote_pdf(BASE + "/upload/archive/files/cir/doc/stenografske_beleske/x.pdf")


def test_cyrillic_paths_are_encoded_once():
    url = BASE + "/народна-скупштина/седнице.html?x=1"
    assert skupstina.ascii_url(url) == \
        BASE + "/%D0%BD%D0%B0%D1%80%D0%BE%D0%B4%D0%BD%D0%B0-" \
        "%D1%81%D0%BA%D1%83%D0%BF%D1%88%D1%82%D0%B8%D0%BD%D0%B0/%D1%81%D0%B5%D0%B4%D0%BD%D0%B8%D1%86%D0%B5.html?x=1"
    assert skupstina.ascii_url(skupstina.ascii_url(url)) == skupstina.ascii_url(url)
    assert skupstina.ascii_url(BASE + "/upload/a%20b.pdf") == BASE + "/upload/a%20b.pdf"


def test_translit():
    assert latin("Гласали за") == "Glasali za"


def test_file_names_are_plain():
    from zailiprotiv.cli import file_name
    assert file_name(BASE + "/upload/rezultati_glasanja/2025/16.%20MUEDIH%20FIJULJANIN.PDF") == "2025_16._muedih_fijuljanin.pdf"
    assert file_name(BASE + "/upload/rezultati_glasanja/2026/osma_sednica/1.pdf") == "2026_osma_sednica_1.pdf"
    assert file_name(BASE + "/upload/archive/files/cir/doc/Listinzi/2024/2024.09.30%201.pdf") == "2024_2024.09.30_1.pdf"


def test_archive_sittings_follow_pages_and_cyrillic_twin():
    from zailiprotiv import skupstina
    listing = "https://www.parlament.gov.rs/aktivnosti/narodna-skupstina/arhiva-aktivnosti/saziv-od-1-avgusta-2022/zasedanja.4921.html"
    pages = {
        listing: '<a href="/aktivnosti/x/prva-sednica.53525.941.html">Prva sednica Prvog redovnog zasedanja</a>'
                 '<a href="?offset=20">2</a>',
        listing + "?offset=20": '<a href="/aktivnosti/x/druga-sednica.53601.941.html">Druga sednica Drugog '
                                'vanrednog zasedanja</a><a href="?offset=0">1</a><a href="/o-nama.12.941.html">O nama</a>'
                                '<a href="/clanovi.54093.941.html">Članovi srpske delegacije učestvovali na zasedanju '
                                'Potkomiteta za spoljne poslove</a>',
    }
    found = skupstina.archive_sittings(listing, lambda u: pages.get(u, pages[listing]).encode())
    assert [s.url for s in found] == ["https://www.parlament.gov.rs/sednica.53524.43.html",
                                      "https://www.parlament.gov.rs/sednica.53600.43.html"]


def test_other_convocation():
    from zailiprotiv import skupstina
    assert skupstina.other_convocation("Прва седница Првог редовног заседања у Четрнаестом сазиву", "trinaest")
    assert not skupstina.other_convocation("Прва седница Првог редовног заседања у Тринаестом сазиву", "trinaest")
    assert not skupstina.other_convocation("Друга седница Другог ванредног заседања", "trinaest")


def test_a_sitting_belongs_to_its_convocation_by_its_dates_and_title():
    from zailiprotiv import skupstina
    from zailiprotiv.config import CONVOCATIONS
    assert skupstina.within("2026-08-24T10:00", CONVOCATIONS["14"]) and not skupstina.within("2026-11-17", CONVOCATIONS["14"])
    assert skupstina.within("2026-11-17", CONVOCATIONS["15"]) and not skupstina.within("2026-08-24", CONVOCATIONS["15"])
    assert skupstina.within("", CONVOCATIONS["14"])  # no date: left to the title
    assert skupstina.later_convocation("Прва седница Народне скупштине Републике Србије у Петнаестом сазиву", "četrnaest")
    assert not skupstina.later_convocation("Друга седница у Четрнаестом сазиву", "četrnaest")


def test_the_index_command_keeps_the_sittings_and_names_a_later_convocations(tmp_path, monkeypatch, capsys):
    from zailiprotiv import cli
    sitting = skupstina.Sitting(BASE + "/s.43.html", "Прва седница")
    sitting.votes, sitting.agenda, sitting.starts = [skupstina.Vote("1. Предлог", BASE + "/1.pdf")], ["Предлог"], "2026-07-10"
    monkeypatch.setattr(skupstina, "index", lambda convocation: ([sitting], ["Прва седница у Петнаестом сазиву"]))
    out = tmp_path / "index.json"
    assert cli.main(["index", "--out", str(out)]) == 0
    kept = json.loads(out.read_text(encoding="utf-8"))["sittings"]
    assert kept[sitting.url]["votes"] == [["1. Предлог", BASE + "/1.pdf"]] and kept[sitting.url]["starts"] == "2026-07-10"
    assert "::notice::A later convocation's sitting is listed: Прва седница у Петнаестом сазиву" in capsys.readouterr().out


def test_only_plenary_sittings_are_sittings():
    """A title naming another body, or news about one, is no plenary sitting (30 Nov 2026: a committee's sitting and a
    delegation's news had come into the index from the listings' margins); every sitting kept in data/ is one."""
    from pathlib import Path
    for title in ("Прва седница Одбора за уставна питања и законодавство",
                  "Заједничка седница Одбора за финансије и Одбора за привреду",
                  "Седница Пододбора за спорт", "Прва седница Анкетног одбора", "Седница Комисије за етику",
                  "Чланови српске делегације учествовали на заседању Поткомитета за спољне послове",
                  "Članovi srpske delegacije učestvovali na zasedanju Potkomiteta za spoljne poslove",
                  "Одржане консултације уочи конститутивне седнице Народне скупштине",
                  "Седница Колегијума Народне скупштине", "Јавно слушање на седници"):
        assert not skupstina.plenary(title), title
    for title in ("Прва седница Народне скупштине Републике Србије у Петнаестом сазиву",
                  "Десето ванредно заседање Народне скупштине Републике Србије у Четрнаестом сазиву",
                  "Трећа посебна седница Народне скупштине", "Прво ванредно заседање сазвано на захтев посланика",
                  "Peta sednica Drugog redovnog zasedanja Narodne skupštine Republike Srbije u Trinaestom sazivu"):
        assert skupstina.plenary(title), title
    data = Path(__file__).resolve().parents[1] / "data"
    for path in data.glob("*/index.json"):
        for url, s in json.loads(path.read_text(encoding="utf-8")).get("sittings", {}).items():
            assert skupstina.plenary(s.get("title", "")), (path.parent.name, url)
