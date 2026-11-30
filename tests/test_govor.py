"""govor.py: the notes' speeches found in the recording's words."""
from zailiprotiv import govor

F = "https://arhiva.example/zas1.mp4"


def heard(text: str, start: float = 0.0, url: str = F, step: float = 0.5):
    return [(w, url, start + i * step) for i, w in enumerate(govor.fold(text))]


def test_fold_latin_lower_no_diacritics():
    assert govor.fold("Реч има народни посланик Ђорђе Милићевић.") == ["rec", "ima", "narodni", "poslanik", "djordje",
                                                                       "milicevic"]
    assert govor.fold("Gjordjević") == ["djordjevic"]


def test_anchors_keep_one_order():
    said = "a b c d e f g h i j".split()
    got = "x a b c d e y f g h i j".split()
    runs = govor.anchors(said, got, n=4)
    assert runs and all(p2 > p1 for (_, p1), (_, p2) in zip(runs, runs[1:]))
    assert runs[0] == (0, 1)


def test_place_and_day():
    chair = "Hvala vam. Reč ima narodni poslanik Petar Petrović, izvolite kolega."
    mp = ("Poštovani predsedavajući, dame i gospodo, govorim danas o budžetu za školstvo i o tome kako se novac deli "
          "opštinama na jugu zemlje gde škole nemaju grejanje već treću godinu zaredom.")
    speeches = [{"key": "1", "chair": True, "speaker": "ПРЕДСЕДАВАЈУЋИ", "text": chair},
                {"key": "2", "chair": False, "speaker": "ПЕТАР ПЕТРОВИЋ", "text": mp},
                {"key": "3", "chair": True, "speaker": "ПРЕДСЕДАВАЈУЋИ", "text": "Zahvaljujem."}]
    # the recording: a few words before, the chair, the speech with one word misheard, the end
    words = heard("buka u sali " + chair, 100) + heard(mp.replace("grejanje", "grijanje"), 120) + heard("hvala", 160)
    placed = govor.place(speeches, words)
    assert placed[1]["datoteka"] == F and 119 <= placed[1]["od"] <= 121 and placed[1]["do"] > 130
    assert "datoteka" not in placed[2]  # one word is no run of four: no place
    turns = govor.day(placed, [{"url": F, "od": 1_000_000}], lambda s: {"ime": "Petrović Petar", "adresa": "petrovic-petar",
                                                                       "grupa": "", "uloga": ""})
    assert [t["ime"] for t in turns] == ["Petrović Petar"]  # the chair is not listed
    t = turns[0]
    assert t["od"] == 1_000_000 + int(placed[1]["od"]) and t["snimak"] == int(placed[1]["od"] - govor.LEAD)
    assert t["okvira"] >= govor.MIN_ANCHORS and t["beleske"] == ["2"]


def test_a_speechs_beginning_the_recording_missed_is_not_counted_back_into_the_speech_before():
    """25 Nov 2026: Whisper missed the first words of 18 Nov's Kamberi; counting them back from his first run took the
    chair's words and Vučić's end, 78 s early. The beginning is not counted over a hole of GAP seconds in the words
    heard, nor into another speech's runs; and the end the same way, not over applause into the chair's words."""
    before = "i zato vas pozivam da glasate za ovaj zakon koji je dobar za sve građane naše zemlje hvala vam"
    chair = "zahvaljujem reč ima narodni poslanik šaip kamberi izvolite"
    missed = "zahvaljujem gospodine predsedavajući dame i gospodo počinjem od toga šta piše u članu prvom"
    mp = "početak novog saziva uvek predstavlja priliku da se preispitaju odnosi i otvore nova pitanja za sve nas"
    after = "a to bi bilo sve što imam da kažem danas"
    speeches = [{"key": "1", "chair": False, "speaker": "A", "text": before},
                {"key": "2", "chair": True, "speaker": "ПРЕДСЕДАВАЈУЋИ", "text": chair},
                {"key": "3", "chair": False, "speaker": "Б", "text": missed + " " + mp + " " + after},
                {"key": "4", "chair": True, "speaker": "ПРЕДСЕДАВАЈУЋИ", "text": "hvala vam idemo dalje sa listom govornika"}]
    # Whisper heard nothing of "missed" (30 s of words lost) nor of "after" (applause, then the chair)
    words = (heard(before, 100) + heard(chair, 115) + heard(mp, 150) + heard("hvala vam idemo dalje sa listom govornika",
                                                                            185))
    placed = govor.place(speeches, words)
    assert placed[2]["od"] == 150 and placed[2]["do"] == 150 + (len(govor.fold(mp)) - 1) * 0.5
    assert placed[0]["do"] == 100 + (len(govor.fold(before)) - 1) * 0.5  # the speech before keeps its end


def test_a_very_short_speech_between_two_placed_ones_gets_a_place():
    """21 Nov 2026: "Ne želim." (two words) answering the chair has no run of four, and so no place by runs; it stands
    just after the speech before it. A longer speech with no runs, or a short one at the edge, still has none."""
    def sp(key, text, **kw):
        return {"key": key, "speaker": "P" if key != "2" else "A", "chair": key != "2", "text": text, "sidra": 0, **kw}
    chair1 = sp("1", "Да ли желите да се Скупштина изјасни о овоме што сте рекли?", datoteka=F, od=10.0, do=15.0, sidra=2)
    mp = sp("2", "Не желим.")
    chair2 = sp("3", "Нећете. Имамо још једну пријаву повреде Пословника.", datoteka=F, od=14.0, do=26.0, sidra=2)
    out = govor.between([dict(chair1), dict(mp), dict(chair2)])
    assert out[1]["datoteka"] == F and out[1]["od"] == 15.0 and 15.0 < out[1]["do"] < 17.0 and out[1]["sidra"] == 0
    long_ = sp("2", "Ovo je govor koji ima mnogo više reči nego što staje u kratak odgovor i nema nijedan niz.")
    assert "datoteka" not in govor.between([dict(chair1), dict(long_), dict(chair2)])[1]
    assert "datoteka" not in govor.between([dict(chair1), dict(mp)])[1]  # nothing after it
    other = dict(chair2, datoteka=F + "b")
    assert "datoteka" not in govor.between([dict(chair1), dict(mp), other])[1]  # the neighbours in two files
    turns = govor.day(govor.between([dict(chair1, speaker="A", chair=False), dict(mp), dict(chair2)]),
                      [{"url": F, "od": 0}], lambda s: {"ime": s, "adresa": "", "grupa": "", "uloga": ""})
    assert len(turns) == 1 and turns[0]["okvira"] == 2  # joined to the speech before it as one turn, no sample of its own


def test_day_joins_one_speaker_across_the_chair():
    a = {"key": "1", "speaker": "A", "datoteka": F, "od": 10.0, "do": 50.0, "sidra": 3}
    c = {"key": "2", "speaker": "P", "chair": True}
    b = {"key": "3", "speaker": "A", "datoteka": F, "od": 60.0, "do": 90.0, "sidra": 2}
    other = {"key": "4", "speaker": "B", "datoteka": F, "od": 100.0, "do": 120.0, "sidra": 2}
    turns = govor.day([a, c, b, other], [{"url": F, "od": 0}], lambda s: {"ime": s, "adresa": "", "grupa": "", "uloga": ""})
    assert [(t["ime"], t["od"], t["do"], t["okvira"]) for t in turns] == [("A", 10, 90, 5), ("B", 100, 120, 2)]


def test_a_piece_of_the_same_speaker_with_no_place_does_not_end_the_turn():
    """26 Nov 2026, the maintainer: one card for a speaker until the chair speaks at length. A short piece of the same
    speaker with no place, between the chair's words, keeps the turn whole; another speaker's piece ends it."""
    a = {"key": "1", "speaker": "A", "datoteka": F, "od": 10.0, "do": 50.0, "sidra": 3}
    c = {"key": "2", "speaker": "P", "chair": True}
    gap = {"key": "3", "speaker": "A", "sidra": 1}  # no place
    b = {"key": "5", "speaker": "A", "datoteka": F, "od": 60.0, "do": 90.0, "sidra": 2}
    who = lambda s: {"ime": s, "adresa": "", "grupa": "", "uloga": ""}
    turns = govor.day([a, c, gap, dict(c, key="4"), b], [{"url": F, "od": 0}], who)
    assert [(t["ime"], t["od"], t["do"]) for t in turns] == [("A", 10, 90)]
    other = dict(gap, speaker="B")
    assert len(govor.day([a, c, other, dict(c, key="4"), b], [{"url": F, "od": 0}], who)) == 2


def test_a_beginning_from_the_speakers_timer_with_its_safeguards():
    """26 Nov 2026: Whisper missed Kamberi's first words (heard nothing from 6749 to 6777); his caption's timer read
    0:33 at 6785 and 0:39 at 6791, so he began at 6752. A name that is another's, frames that disagree, a single frame,
    a frame with nothing, or a timer from before the hole move nothing past the last word heard before it."""
    got = [("hvala", F, 6740.0), ("izvolite", F, 6749.0), ("i", F, 6777.0), ("ambicijom", F, 6778.0)]
    def speech():
        return [{"key": "k", "speaker": "ШАИП КАМБЕРИ", "datoteka": F, "od": 6777.0, "do": 7000.0, "sidra": 9}]
    def read(**kw):
        return [{"beleske": "k", "datoteka": F, "ime": "Шаип Камбери",
                 "okviri": [{"sek": 6785, "merac": "0:33"}, {"sek": 6791, "merac": "0:39"}], **kw}]
    assert govor.timer_starts(speech(), got, read())[0]["od"] == 6752
    assert govor.timer_starts(speech(), got, read(ime="Александар Вучић"))[0]["od"] == 6777  # another's name
    two = [{"sek": 6785, "merac": "0:33"}, {"sek": 6791, "merac": "0:29"}]
    assert govor.timer_starts(speech(), got, read(okviri=two))[0]["od"] == 6777  # the frames disagree
    one = [{"sek": 6785, "merac": "0:33"}, {"sek": 6791, "merac": None}]
    assert govor.timer_starts(speech(), got, read(okviri=one))[0]["od"] == 6777  # one frame read, one with nothing
    early = [{"sek": 6785, "merac": "0:53"}, {"sek": 6791, "merac": "0:59"}]  # 6732: before the hole
    assert govor.timer_starts(speech(), got, read(okviri=early))[0]["od"] == 6749  # clamped to the last word heard
    late = [{"sek": 6785, "merac": "0:03"}, {"sek": 6791, "merac": "0:09"}]
    assert govor.timer_starts(speech(), got, read(okviri=late))[0]["od"] == 6777  # only ever earlier
    assert govor.timer_starts(speech(), got, read(datoteka="u/other.mp4"))[0]["od"] == 6777  # another file


def test_a_turn_ends_where_the_floor_is_given_anew_or_the_microphone_is_cut():
    """26 Nov 2026, the maintainer: a reply and then the debate are two ("replika i posle kad dobije rec ... odvojene
    stavke"); the microphone cut ends a speech; a warning or an argument while the speaker keeps the floor does not."""
    who = lambda s: {"ime": s, "adresa": "", "grupa": "", "uloga": ""}
    f = [{"url": F, "od": 0}]
    a = {"key": "1", "speaker": "A", "datoteka": F, "od": 10.0, "do": 50.0, "sidra": 3, "text": "…"}
    b = {"key": "3", "speaker": "A", "datoteka": F, "od": 60.0, "do": 90.0, "sidra": 2, "text": "…"}
    def chair(text):
        return {"key": "2", "speaker": "P", "chair": True, "text": text}
    assert len(govor.day([a, chair("Дајем реч народном посланику. По претресу."), b], f, who)) == 2
    assert len(govor.day([a, chair("Даћу вам право на реплику."), b], f, who)) == 2
    assert len(govor.day([a, chair("Проглашавам паузу."), b], f, who)) == 2
    assert len(govor.day([dict(a, text="Вратите ми време…(Искључен микрофон.)"), chair("Пријавите се поново."), b], f, who)) == 2
    assert len(govor.day([a, chair("Молим вас за ред. Изричем опомену."), b], f, who)) == 1  # a warning ends nothing
    assert len(govor.day([a, chair("Господин Вучић има реч, да заврши."), b], f, who)) == 1  # "let him finish"


def test_a_very_short_answer_to_the_chair_ends_or_stands_alone_and_is_no_speech():
    """26 Nov 2026, the maintainer, of 3.16: a very short answer to the chair is no speech; where the same speaker goes
    on after it, it stays in the turn."""
    who = lambda s: {"ime": s, "adresa": "", "grupa": "", "uloga": ""}
    f = [{"url": F, "od": 0}]
    a = {"key": "1", "speaker": "A", "datoteka": F, "od": 10.0, "do": 50.0, "sidra": 3, "text": "…"}
    ask = {"key": "2", "speaker": "P", "chair": True, "text": "Да ли желите да се Скупштина изјасни?"}
    ans = {"key": "3", "speaker": "A", "datoteka": F, "od": 70.0, "do": 75.0, "sidra": 2, "text": "Не желим."}
    b = {"key": "5", "speaker": "B", "datoteka": F, "od": 80.0, "do": 99.0, "sidra": 2, "text": "…"}
    turns = govor.day([a, ask, ans, dict(ask, key="4", text="Хвала."), b], f, who)
    assert [(t["ime"], t["od"], t["do"]) for t in turns] == [("A", 10, 50), ("B", 80, 99)]  # it would end A's turn
    goes_on = dict(b, speaker="A")
    turns = govor.day([a, ask, ans, dict(ask, key="4", text="Изволите."), goes_on], f, who)
    assert [(t["ime"], t["od"], t["do"], t["beleske"]) for t in turns] == [("A", 10, 99, ["1", "3", "5"])]  # it stays
    long_ = dict(ans, text=" ".join(["реч"] * 21))
    assert len(govor.day([a, ask, long_, b], f, who)) == 2 and govor.day([a, ask, long_, b], f, who)[0]["do"] == 75


def test_the_chairs_own_stretches_between_turns():
    """26 Nov 2026, the maintainer: the chair's long words between speeches are the chair's ("to je govor
    predsedavajuceg"), a card from 30 s ("spustio bih prag na 30 sekundi"); never inside a member's turn, never a roll call."""
    f = [{"url": F, "od": 0}]
    def ch(key, od, do, **kw):
        return {"key": key, "speaker": "P", "chair": True, "datoteka": F, "od": od, "do": do, "text": "…", **kw}
    mp = lambda key, od, do: {"key": key, "speaker": "A", "datoteka": F, "od": od, "do": do, "sidra": 3, "text": "…"}
    speeches = [mp("1", 0.0, 100.0), ch("2", 101.0, 120.0), ch("3", 125.0, 160.0), mp("4", 165.0, 300.0),
                ch("5", 301.0, 310.0), mp("6", 312.0, 400.0), ch("7", 410.0, 500.0, prozivka=True), mp("8", 505.0, 600.0)]
    turns = [{"od": 0, "do": 100}, {"od": 165, "do": 300}, {"od": 312, "do": 400}, {"od": 505, "do": 600}]
    got = govor.chair_stretches(speeches, f, turns)
    assert [(c["od"], c["do"], c["beleske"]) for c in got] == [(101, 160, ["2", "3"])]  # 9 s too short; a roll call none
    inside = [mp("1", 0.0, 100.0), ch("2", 30.0, 80.0)]
    assert govor.chair_stretches(inside, f, [{"od": 0, "do": 100}]) == []
    # the length is the seconds the chair is heard: a minute of silence (no word for over GAP) is left out of it
    heard = [("rec", F, float(t)) for t in [*range(101, 115, 2), *range(147, 161, 2)]]
    got = govor.chair_stretches(speeches, f, turns, heard)
    assert [(c["od"], c["do"], c["trajanje"]) for c in got] == []  # 12 + 12 s heard: under CHAIR_CARD, no card
    heard += [("rec", F, float(t)) for t in range(115, 147, 2)]
    assert [(c["od"], c["do"], c["trajanje"]) for c in govor.chair_stretches(speeches, f, turns, heard)] == [(101, 160, 58)]


def test_a_days_part_the_archive_holds_before_its_page_lists_it():
    from zailiprotiv import videos
    base = "https://arhiva.videonet.co.rs/filesnsrs/zasedanja/zas2026111910"
    parts = [{"part": i + 1, "title": "Sednica", "url": f"{base}{s}.mp4"} for i, s in enumerate(["", "a", "b", "c", "d"])]
    there = {f"{base}e.mp4"}
    got = videos.unlisted(parts, lambda u: u in there)
    assert got == [{"part": 6, "title": "Sednica", "url": f"{base}e.mp4", "nenavedeno": True}]
    assert videos.unlisted(parts[:1], lambda u: u in there) == []  # "a" is not there: nothing further is tried
    assert videos.unlisted([], lambda u: True) == []


def test_files_placed_on_the_clock_by_captions_read_in_passing():
    a, b, c = "u/a.mp4", "u/b.mp4", "u/c.mp4"
    files = [{"url": a, "trajanje": 1000}, {"url": b, "trajanje": 2000}, {"url": c, "trajanje": 500}]
    stretches = {b: [("pastor", 100.0, 400.0, 0.8)], c: [("pastor", 50.0, 150.0, 0.8)]}
    # one caption of Pastor read in passing in each: b alone could start anywhere in 300 s, but b's end and c's start
    # must meet (no break between them), and c has one reading too
    record = [{"adresa": "pastor", "od": 10_200}, {"adresa": "pastor", "od": 12_100 + 100}]
    got = govor.clock(files, stretches, record, {a: 5000})
    assert got[a] == (5000, "poznato")
    assert set(got) == {a, b, c} and abs(got[b][0] + 2000 - got[c][0]) <= govor.AGREE
    assert govor.clock(files, {b: stretches[b]}, record[:1], {a: 5000}).keys() == {a}  # one reading, no neighbour to confirm it


def test_voice_day_joins_and_places():
    f = "u/b.mp4"
    st = {f: [("x", 100.0, 200.0, "glas"), ("x", 250.0, 300.0, "glas"), ("y", 400.0, 500.0, "glas")]}
    turns = govor.voice_day([{"url": f, "trajanje": 1000}], st, {f: (1000.0, "")},
                            lambda w: {"ime": w, "adresa": w, "grupa": "", "uloga": ""})
    assert [(t["adresa"], t["od"], t["do"], t["snimak"], t["po"]) for t in turns] == [
        ("x", 1100, 1300, 95, "glas"), ("y", 1400, 1500, 395, "glas")]


def test_a_part_starts_after_the_one_before_it():
    a, b = "u/a.mp4", "u/b.mp4"
    files = [{"url": a, "trajanje": 1000}, {"url": b, "trajanje": 1000}]
    st = {b: [("x", 100.0, 200.0, 0.8)]}
    # x was read in the morning, inside a's time, and again later: only the later readings can place b
    record = [{"adresa": "x", "od": 5150}, {"adresa": "x", "od": 5160}, {"adresa": "x", "od": 9150}, {"adresa": "x", "od": 9160}]
    got = govor.clock(files, st, record, {a: 5000})
    assert 8950 <= got[b][0] <= 9060


def test_a_speech_across_two_files_has_a_place_in_each():
    """24 Nov 2026: an hour's speech of 19 Nov ended in the next file of the archive and had no place."""
    g = "https://arhiva.example/zas2.mp4"
    first = "govorim danas o budžetu za školstvo i o tome kako se novac deli opštinama na jugu zemlje"
    rest = "gde škole nemaju grejanje već treću godinu zaredom i gde nastavnici sami kupuju drva za zimu"
    speeches = [{"key": "1", "chair": False, "speaker": "ПЕТАР ПЕТРОВИЋ", "text": first + " " + rest}]
    placed = govor.place(speeches, heard(first, 3000) + heard(rest, 0, url=g))
    assert placed[0]["datoteka"] == F and placed[0]["od"] == 3000 and placed[0]["dalje"]["datoteka"] == g
    turns = govor.day(placed, [{"url": F, "od": 1_000_000}, {"url": g, "od": 1_010_000}],
                      lambda s: {"ime": "Petrović Petar", "adresa": "petrovic-petar", "grupa": "", "uloga": ""})
    assert [(t["datoteka"], t["od"]) for t in turns] == [(F, 1_003_000), (g, 1_010_000)]


def test_a_vote_read_out_is_no_speech_and_a_misspelt_name_is_the_one_near():
    roll = "; ".join(f"Презиме{i} Име – за" for i in range(20)) + ";"
    assert govor.roll_call(roll) and not govor.roll_call("Поштовани, говорим о закону – и то дуго; хвала.")
    keys = {"бакић јово": 1, "митов петар": 1, "јовановић петар": 1, "вучић александар": 1}
    assert govor.nearest("бакић јова", keys) == "бакић јово" and govor.nearest("митев петар", keys) == "митов петар"
    assert govor.nearest("смиљанић срђан", keys) is None  # nobody near
    anas = {"ана брнабић": 1, "ана белоица": 1, "вујичић јован": 1}
    assert govor.nearest("ана брбанић", anas) == "ана брнабић"  # two letters exchanged (25 Nov 2026)
    assert govor.nearest("ана бранчић", anas) is None  # more than two letters out of place
    assert govor.nearest("бакић јова", {"бакић јово": 1, "бакић јоца": 1}) is None  # two as near


def test_a_speaker_seen_first_on_a_day_without_groups_has_the_lists_group(tmp_path, monkeypatch):
    """24 Nov 2026: Vjerica Radeta, whose turn of the 17th names no list, would have stood under none."""
    import json
    from types import SimpleNamespace
    from zailiprotiv.cli import common, recordings
    c = tmp_path / "15"
    for d in ("snimak", "uzivo", "transcripts", "reci"):
        (c / d).mkdir(parents=True)

    def write(path, data):
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    url = "https://x/a.mp4"
    text = "један два три четири пет шест седам осам девет десет"
    write(c / "videos.json", {"days": {"2026-11-24": [{"part": 1, "url": url}]}})
    write(c / "arhiva.json", {url: {"od": 1000, "trajanje": 100}})
    write(c / "members.json", {"members": [{"name": "РАДЕТА ВЈЕРИЦА", "group": "Листа А"}, {"name": "БАКИЋ ЈОВО", "group": "Листа Б"}]})
    write(c / "snimak" / "2026-11-17.json", {"govori": [
        {"ime": "Radeta Vjerica", "adresa": "radeta-vjerica", "grupa": "", "uloga": "", "od": 1, "do": 2},
        {"ime": "Bakić Jovo", "adresa": "bakic-jovo", "grupa": "", "uloga": "Lista s potpisa", "od": 3, "do": 4}]})
    write(c / "transcripts" / "1.json", {"days": [{"day": 4, "listed_date": "2026-11-24"}], "speeches": {
        "1": {"day": 4, "speaker": "ВЈЕРИЦА РАДЕТА", "chair": False, "text": text},
        "2": {"day": 4, "speaker": "ЈОВО БАКИЋ", "chair": False, "text": "а" + text.replace(" ", " а")}}})
    words = text.split() + ("а" + text.replace(" ", " а")).split()
    (c / "reci" / "a.jsonl").write_text(json.dumps({"reci": [[i, i + 1, w] for i, w in enumerate(words)]}), encoding="utf-8")
    monkeypatch.setattr(common, "ROOT", tmp_path)
    monkeypatch.setattr(common, "CONVOCATION", "15")
    recordings.govor_cmd(SimpleNamespace(day="2026-11-24", heard=str(c / "reci"), note="", dry_run=False))
    turns = json.loads((c / "snimak" / "2026-11-24.json").read_text(encoding="utf-8"))["govori"]
    assert [(t["ime"], t["grupa"], t["uloga"]) for t in turns] == [("Radeta Vjerica", "Lista A", ""),
                                                                  ("Bakić Jovo", "", "Lista s potpisa")]


def test_a_name_misspelt_in_the_notes_takes_the_lists_spelling_and_address(tmp_path, monkeypatch):
    """30 Nov 2026: the notes of 19 Nov wrote "АЛЕКСАНДАР НЕШКОИВИЋ"; the speech was his, but stood under the address
    "neskoivic-aleksandar", which no page has, as the name was mended only to find his group."""
    import json
    from types import SimpleNamespace
    from zailiprotiv.cli import common, recordings
    c = tmp_path / "15"
    for d in ("snimak", "uzivo", "transcripts", "reci"):
        (c / d).mkdir(parents=True)

    def write(path, data):
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    url = "https://x/a.mp4"
    text = "један два три четири пет шест седам осам девет десет"
    write(c / "videos.json", {"days": {"2026-11-19": [{"part": 1, "url": url}]}})
    write(c / "arhiva.json", {url: {"od": 1000, "trajanje": 100}})
    write(c / "members.json", {"members": [{"name": "НЕШКОВИЋ АЛЕКСАНДАР", "group": "Студентска листа"}]})
    write(c / "transcripts" / "1.json", {"days": [{"day": 3, "listed_date": "2026-11-19"}], "speeches": {
        "1": {"day": 3, "speaker": "АЛЕКСАНДАР НЕШКОИВИЋ", "chair": False, "text": text}}})
    (c / "reci" / "a.jsonl").write_text(json.dumps({"reci": [[i, i + 1, w] for i, w in enumerate(text.split())]}),
                                        encoding="utf-8")
    monkeypatch.setattr(common, "ROOT", tmp_path)
    monkeypatch.setattr(common, "CONVOCATION", "15")
    recordings.govor_cmd(SimpleNamespace(day="2026-11-19", heard=str(c / "reci"), note="", dry_run=False))
    turns = json.loads((c / "snimak" / "2026-11-19.json").read_text(encoding="utf-8"))["govori"]
    assert [(t["ime"], t["adresa"], t["grupa"]) for t in turns] == [("Nešković Aleksandar", "neskovic-aleksandar",
                                                                    "Studentska lista")]


def test_a_file_the_archive_cut_inside_has_a_clock_for_each_stretch():
    """24 Nov 2026: 12 minutes of the first file were published 70 minutes late, the break being cut out of it."""
    f = {"url": "u", "od": 5000, "delovi": [{"sek": 0, "od": 1000}, {"sek": 100, "od": 5000}]}
    assert [govor.start_at(f, s) for s in (0, 99.9, 100, 500)] == [1000, 1000, 5000, 5000]
    assert govor.start_at({"url": "u", "od": 7}, 3) == 7
    speech = lambda key, who, a, b: {"key": key, "speaker": who, "text": "x", "chair": False, "datoteka": "u",
                                     "od": a, "do": b, "sidra": 3}
    turns = govor.day([speech("1", "А", 10, 60), speech("2", "А", 110, 150), speech("3", "А", 200, 220)], [f],
                      lambda s: {"ime": s, "adresa": "", "grupa": "", "uloga": ""})
    # one speaker on both sides of the cut is two turns; each opens at its own second of the file
    assert [(t["od"], t["do"], t["snimak"]) for t in turns] == [(1010, 1060, 5), (5110, 5220, 105)]
    assert govor.stretches(f, 900) == [{"url": "u", "od": 1000, "trajanje": 100},
                                       {"url": "u", "od": 5000, "trajanje": 900, "preskoceno": 100}]
    assert govor.stretches({"url": "u", "od": 7}, 900) == [{"url": "u", "od": 7, "trajanje": 900}]
