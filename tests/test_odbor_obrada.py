"""tools/odbor_obrada.py: a committee's sitting read once it is over: who speaks by three steps, the summary's rule
checked, and the day's list (2 Dec 2026)."""
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "tools")]

import odbor_obrada as tool  # noqa: E402


def words(*segments):
    """Transcript lines from (start, text): each word half a second."""
    out = []
    for at, text in segments:
        ws = [[at + i * 0.5, at + i * 0.5 + 0.4, w] for i, w in enumerate(text.split())]
        out.append({"od": at, "do": ws[-1][1], "tekst": text, "reci": ws})
    return out


def test_the_address_is_the_sites():
    from zailiprotiv.site import slug
    for name in ("ЂОРЂЕВИЋ ХАМИДОВИЋ ТАЊА", "ЕЛ САРАГ САРАХ", "Čupić Aleksandar"):
        n = tool.site_name(name)
        assert tool.site_slug(n) == slug(n)
    assert tool.site_name("АБРАМОВИЋ НЕНАД") == "Abramović Nenad"


def test_a_guest_has_a_role_never_a_name():
    assert tool.guest_role("Reč ima državni sekretar Marko Marković.") == "državni sekretar"
    assert tool.guest_role("Izvolite, predstavnik predlagača.") == "predstavnik predlagača"
    assert tool.guest_role("Reč ima pomoćnica ministra.") == "pomoćnik ministra"
    assert tool.guest_role("Reč ima narodni poslanik Petar Mitov.") == ""
    assert tool.guest_role("Ministarstvo je poslalo predlog.") == ""  # no floor given


def test_the_floor_cuts_where_the_speaker_begins():
    lines = words((10.0, "Reč ima narodni poslanik Petar Mitov. Izvolite. Hvala predsedavajuća."),
                  (40.0, "Da li se još neko javlja za reč? Dajem reč koleginici Ani. Ja predlažem"))
    cuts = tool.floor_cuts(lines)
    assert cuts[0] == pytest.approx(10.0 + 6 * 0.5 + 0.4)  # after "Izvolite."
    assert len(cuts) == 2 and 40.0 < cuts[1] < 48.0  # after the sentence that names whom


def test_who_came_is_never_taken():
    text = ("Članovi Odbora izabrali su za predsednicu Sanju Savčić.\n"
            "Sednici su prisustvovali sledeći članovi: prof. dr Ana Anić, dr Marko Marić.\n"
            "Sednici nisu prisustvovali: Jovan Jović.")
    assert tool.published(text) == "Članovi Odbora izabrali su za predsednicu Sanju Savčić."


def test_the_summarys_rule_is_checked():
    objava = "Članovi Odbora izabrali su za predsednicu Odbora Sanju Savčić. Dnevni red: 1. Izbor predsednika Odbora."
    said = "Reč ima Sara. Predlažem Sanju Savčić. Za je glasalo deset, jednoglasno."
    good = {"recenice": [{"tekst": "Odbor je izabrao za predsednicu Sanju Savčić.", "izvor": "objava"},
                         {"tekst": "Rasprave nije bilo, a drugih predloga nije bilo.", "izvor": "prepis"}]}
    assert tool.check(good, objava, said, set()) == []
    bad = {"recenice": [{"tekst": "Burna sednica: „ne“ je rekao Jovan Jović, 77 puta.", "izvor": "prepis"},
                        {"tekst": "Odbor je usvojio zakon.", "izvor": "dnevnik"}]}
    got = "\n".join(tool.check(bad, objava, said, set()))
    for fault in ("navodnici", "ocena „Burna“", "„Jovan“", "broj 77", "izvor mora"):
        assert fault in got
    # a name heard in the transcript only by step 1 (the chair's words and the voice agree)
    named = {"recenice": [{"tekst": "Odbor je izabrao predsednicu.", "izvor": "objava"},
                          {"tekst": "Petar Mitov je predložio zamenika.", "izvor": "prepis"}]}
    assert tool.check(named, objava, said, set())
    assert tool.check(named, objava, said, {"mitov", "petar"}) == []


def test_a_speaker_named_by_no_step_carries_no_group_but_as_his_own_words():
    """PRAVILO 3 (2 Dec 2026, the conductor): who a speaker is without step 1 carries neither name nor affiliation."""
    objava = "Članovi Odbora izabrali su za predsednika Odbora Adema Mavrića."
    said = "kao neko ko je izabran sa neke druge izborne liste mimo studentske, glasaću za kandidata"
    for bad in ("Jedan poslanik sa druge izborne liste rekao je da će glasati za kandidata.",
                "Jedan poslanik opozicije je pitao za budžet.", "Član iz vladajuće većine je predložio sednicu."):
        got = tool.check({"recenice": [{"tekst": "Odbor je izabrao predsednika.", "izvor": "objava"},
                                       {"tekst": bad, "izvor": "prepis"}]}, objava, said + " opozicije vladajuće", set())
        assert any("pripadnost" in g for g in got), bad
    good = "Jedan poslanik je rekao da je izabran sa druge izborne liste i da će glasati za kandidata."
    assert tool.check({"recenice": [{"tekst": "Odbor je izabrao predsednika.", "izvor": "objava"},
                                    {"tekst": good, "izvor": "prepis"}]}, objava, said, set()) == []


def test_a_votes_outcome_never_from_the_transcript():
    """PRAVILO 5 (2 Dec 2026): Whisper mishears figures and names; a count or "jednoglasno" only from the Assembly's text."""
    objava = "Članovi Odbora izabrali su jednoglasno za predsednicu Odbora Sanju Savčić."
    said = "Za je glasalo deset, protiv niko, jednoglasno."
    for bad in ("O oba predloga Odbor je glasao jednoglasno.", "Odbor je glasao sa deset glasova za.",
                "Za je glasalo 9 članova.", "Bilo je 9 za i 0 protiv.", "Svi su glasali za.",
                "Predlog je usvojen bez glasova protiv."):
        got = tool.check({"recenice": [{"tekst": "Odbor je izabrao predsednicu.", "izvor": "objava"},
                                       {"tekst": bad, "izvor": "prepis"}]}, objava, said + " 9 0", set())
        assert any("glasova iz prepisa" in g for g in got), bad
    for good in ("O oba predloga Odbor je glasao bez rasprave.", "Jedan član je predložio dva kandidata za zamenika.",
                 "Izabrani predsednik je rekao da želi rotaciju."):
        assert not tool._TALLY.search(good), good
    # from the Assembly's text it stands
    assert tool.check({"recenice": [{"tekst": "Odbor je jednoglasno izabrao predsednicu.", "izvor": "objava"},
                                    {"tekst": "Rasprave nije bilo.", "izvor": "prepis"}]}, objava, said, set()) == []


def test_the_days_list_hall_first_then_by_the_hour(tmp_path, monkeypatch):
    conv = tmp_path / "data" / "15"
    (conv / "sazetak").mkdir(parents=True)
    page = "https://www.parlament.gov.rs/odbor.1.13.html"
    sitting = lambda sid, body, rec: {"day": "2026-12-02", "title": f"седница Одбора за {body}", "recordings": rec,
                                      "url": f"https://www.parlament.gov.rs/{sid}.43.html", "documents": [], "bills": [],
                                      "bodies": [{"name": f"Одбор за {body}", "page": page}]}
    (conv / "odbori.json").write_text(json.dumps({"sittings": {
        "2": sitting("2", "финансије", ["https://arhiva.example/odbor2026120214.mp4"]),
        "1": sitting("1", "здравље", []),
        "3": {**sitting("3", "културу", []), "day": "2026-12-01"}}}), encoding="utf-8")
    (conv / "kalendar.json").write_text(json.dumps({"events": {
        "a": {"day": "2026-12-02", "kind": "odbor", "when": "9.30", "title": "седница Одбора за здравље"},
        "b": {"day": "2026-12-02", "kind": "konferencija", "when": "12.00", "title": "конференција за новинаре"}}}),
        encoding="utf-8")
    (conv / "sazetak" / "2026-12-02.json").write_text(json.dumps({"kratko": "Sala je zasedala."}), encoding="utf-8")
    out = tmp_path / "obrada"
    (out / "2").mkdir(parents=True)
    (out / "2" / "sazetak.json").write_text(json.dumps({"recenice": [{"tekst": "Odbor je raspravljao.", "izvor": "prepis"}]}),
                                            encoding="utf-8")
    monkeypatch.setattr(tool, "REPO", tmp_path)
    tool.danas(type("A", (), {"saziv": "15", "dan": "2026-12-02", "izlaz": str(out)}))
    lines = [ln for ln in (out / "danas.md").read_text(encoding="utf-8").splitlines() if ln.startswith("- ")]
    assert lines[0].startswith("- **Sala.** Sala je zasedala.")
    assert [ln.split("**")[1] for ln in lines[1:]] == ["9.30", "12.00", "14.00"]
    assert "Odbor je raspravljao." in lines[3] and "[snimak](https://arhiva.example/odbor2026120214.mp4)" in lines[3]
    assert "kulturu" not in "".join(lines)


def test_a_name_only_when_the_chair_and_the_voice_agree():
    np = pytest.importorskip("numpy")
    from uzivo import names
    A, B, C = np.eye(512)[:3]
    people = [names.Person(names.person_key(n), n, tool.site_slug(n)) for n in ("Mitov Petar", "Ilić Aleksandra")]
    refs = {"mitov-petar": A, "ilic-aleksandra": B}
    members = {"mitov-petar": "član", "ilic-aleksandra": "predsednik"}
    said = "Reč ima narodni poslanik Petar Mitov. Izvolite."
    assert tool.whom({"v": A}, said, "", people, refs, members, None) == {"ime": "mitov-petar", "po": "najava i glas"}
    # the chair's words name him, the voice is someone else's: a role, never the name
    assert tool.whom({"v": C}, said, "", people, refs, members, None) == {"uloga": "član odbora", "po": "najava"}
    # the voice alone names nobody
    assert tool.whom({"v": A}, "Hvala.", "", people, refs, members, None) == {"uloga": "član odbora", "po": "glas"}
    # the committee's chair is never named by voice
    said_chair = "Reč ima narodna poslanica Aleksandra Ilić."
    assert "ime" not in tool.whom({"v": B}, said_chair, "", people, refs, members, None)
    # the chair's voice, or the chair's words in a piece no one was given
    assert tool.whom({"v": C}, "", "", people, refs, members, C)["uloga"] == "predsedavajući"
    own = "Prelazimo na drugu tačku dnevnog reda. Da li se neko javlja za reč?"
    assert tool.whom({"v": C, "cut": False}, "", own, people, refs, members, None)["uloga"] == "predsedavajući"
    assert tool.whom({"v": C}, "", "Ja predlažem zamenika.", people, refs, members, None) == {}


def test_a_conference_is_held_by_whom_the_announcement_names():
    from uzivo import names
    people = [names.Person(names.person_key(n), n, tool.site_slug(n)) for n in ("Brnabić Ana", "Kuburović Nina", "Brnabić Marko")]
    got = tool.holders("конференција за новинаре народне посланице Ане Брнабић", people)
    assert [p.slug for p in got] == ["brnabic-ana"]
    assert [p.slug for p in tool.holders("konferencija narodne poslanice Nine Kuburović", people)] == ["kuburovic-nina"]
    assert tool.holders("konferencija Poslaničke grupe Studentska lista", people) == []
    assert tool.held_by("конференција за новинаре народне посланице Ане Брнабић") == "poslanica"


def test_a_conferences_speaker_named_from_the_announcement_unless_the_voice_says_otherwise():
    np = pytest.importorskip("numpy")
    from uzivo import names
    A, B, C = np.eye(512)[:3]
    t = np.arange(0, 240, 1.5)
    f = np.array([A if x < 150 else B if x < 190 else A for x in t], np.float32)  # the holder, a journalist, the holder
    ana = [names.Person(names.person_key("Brnabić Ana"), "Brnabić Ana", "brnabic-ana")]
    got = tool.conference_speakers(t, f, {"brnabic-ana": A}, ana, "poslanica")
    assert [g["ko"].get("ime") for g in got] == ["brnabic-ana", None, "brnabic-ana"]
    assert got[0]["ko"]["po"] == "najava i glas"
    # with no sample, the announcement alone names the voice that holds it
    assert tool.conference_speakers(t, f, {}, ana, "poslanica")[0]["ko"] == {"ime": "brnabic-ana", "po": "najava"}
    # her known voice is not the one heard: nobody is named
    other = tool.conference_speakers(t, f, {"brnabic-ana": C, "mirkovic-aleksandar": A}, ana, "poslanica")
    assert other[0]["ko"] == {"uloga": "govornik", "po": "glas nije najavljenog"}


def test_a_summary_is_kept_with_its_sources_only(tmp_path):
    folder = tmp_path / "54134"
    folder.mkdir()
    (folder / "ko.json").write_text(json.dumps({"sednica": {"dan": "2026-12-02", "naslov": "Prva sednica Odbora"},
                                                "snimci": [{"govori": [{"ko": {"uloga": "predsedavajući"}}]}]}), encoding="utf-8")
    (folder / "sazetak.json").write_text(json.dumps({"recenice": [{"tekst": "Odbor je izabrao predsednika.", "izvor": "objava"},
                                                                  {"tekst": "Rasprave nije bilo.", "izvor": "prepis"}]}),
                                         encoding="utf-8")
    got = tool.kept(folder, "odbor-54134", "https://x/odbor2026120209.mp4", today="2026-12-02")
    assert got == {"id": "odbor-54134", "dan": "2026-12-02", "napisano": "2026-12-02", "automatski": True,
                   "recenice": [{"t": "Odbor je izabrao predsednika.", "izvor": "objava"},
                                {"t": "Rasprave nije bilo.", "izvor": "prepis"}],
                   "linkovi": {"snimak": "https://x/odbor2026120209.mp4"}}


def test_the_kept_summaries_keep_the_rule():
    """Every summary in the site's data is the kept shape and its sentences keep the rule's form (2-4, sources, no
    quotation marks, no judging words, at most 500 characters)."""
    for f in sorted((REPO / "data").glob("*/odbori-sazeci/*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        assert d["id"] == f.stem and d["automatski"] is True
        assert set(d) <= {"id", "dan", "napisano", "automatski", "recenice", "linkovi"}
        assert 2 <= len(d["recenice"]) <= 4 and len(" ".join(x["t"] for x in d["recenice"])) <= 500
        for x in d["recenice"]:
            assert set(x) == {"t", "izvor"} and x["izvor"] in ("objava", "prepis")
            assert not tool._QUOTES.search(x["t"])
            assert x["izvor"] == "objava" or not tool._TALLY.search(x["t"]), x["t"]
            m = tool._AFFILIATION.search(x["t"])
            assert x["izvor"] == "objava" or not m or tool._OWN_WORDS.search(x["t"][:m.start()]), x["t"]
