"""tools/odbori_hvatanje.py and odbor_obrada's boundaries: a committee's sitting caught off the live stream (2 Dec 2026).
The boundaries are checked on the lines Whisper wrote that day (tests/fixtures/odbori-granice-2026-12-02.json: the lines
with an opening or a closing word, and the line after each), the archive's recordings and the streams caught live."""
import json
import math
import struct
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "tools")]

import odbor_obrada as tool  # noqa: E402
import odbori_hvatanje as cap  # noqa: E402

LINES = json.loads((REPO / "tests" / "fixtures" / "odbori-granice-2026-12-02.json").read_text(encoding="utf-8"))
BODIES = tool.bodies("15")


def found(name):
    return [(round(b["od"]), b["vrsta"][:3], b["telo"].removeprefix("Odbor za ")[:20] if b["vrsta"] == "otvaranje" else "")
            for b in tool.boundaries(LINES[name], BODIES)]


def test_a_sittings_opening_and_its_body_from_the_chairs_words():
    assert found("odbor2026120209") == [(0, "otv", "zaštitu životne sred"), (717, "zat", "")]
    assert found("odbor2026120212") == [(16, "otv", "prostorno planiranje"), (411, "zat", "")]
    assert found("odbor2026120212a") == [(0, "otv", "Kosovo i Metohiju"), (729, "zat", "")]  # "zaključujem prvu" | "sednicu"
    assert found("odbor2026120212b") == [(0, "otv", "poljoprivredu, šumar")]  # "odbor za" (Whisper), no closing said
    assert found("odbor2026120212c") == [(12, "otv", "zdravlje i porodicu"), (640, "zat", "")]  # "zd ravlje"
    assert found("odbor2026113014")[0] == (10, "otv", "pravosuđe, državnu u")


def test_a_body_the_words_do_not_fit_is_unknown_never_guessed():
    assert found("odbor2026120212e")[0] == (13, "otv", "nepoznato")  # "kulturu i informiranje"
    assert found("odbor2026120213")[0] == (4, "otv", "nepoznato")  # "ravnopravnost povlova"
    assert tool.body_named("odbora za finansije", BODIES) == ""  # one word of five: no guess
    assert tool.body_named("prvu sednicu odbora za spoljne poslove", BODIES) == "Odbor za spoljne poslove"


def test_two_sittings_on_one_channel_under_one_title():
    """Odbori 2, 14.39-15.43, under the European integration committee's title: that sitting, then foreign affairs."""
    got = found("uzivo-nsOdbor2-1439")
    assert got == [(1402, "otv", "evropske integracije"), (1698, "zat", ""),
                   (2744, "otv", "spoljne poslove"), (3481, "zat", "")]  # "da otvorim", "prvu sedmicu" (Whisper)


def test_closing_a_vote_or_a_debate_closes_no_sitting():
    said = [{"od": 0, "do": 3, "tekst": "Zaključujem glasanje i saopštavam rezultat."},
            {"od": 4, "do": 8, "tekst": "Ukoliko ne, zaključujem diskusiju i molim vas da se izjasnimo."}]
    assert tool.boundaries(said, BODIES) == []
    # a chair handing over says "ovim zaključujem" first: the sitting ends at the last closing before the next opening
    assert [b for b in found("zajedno") if b[1] == "zat"] == [(950, "zat", ""), (1104, "zat", "")]


def seconds(sit, start, pattern):
    """Feeds `sit` one second at a time from `start`: pattern is a list of (seconds, speech)."""
    at = start
    for n, speech in pattern:
        for _ in range(n):
            sit.second(at, speech)
            at += 1
    return at


def test_a_pause_after_three_minutes_of_quiet_not_after_a_silent_vote():
    sit = cap.Sitting()
    at = seconds(sit, 1000, [(30, True)])
    assert sit.state == "sednica" and sit.proof == "zvuk"
    at = seconds(sit, at, [(106, False), (30, True)])  # 2 Dec's longest quiet in a sitting (a vote)
    assert sit.state == "sednica" and not sit.ended
    at = seconds(sit, at, [(cap.PAUSE_AFTER, False)])
    assert sit.state == "pauza" and len(sit.ended) == 1 and sit.ended[0]["kraj"] == "pauza"


def test_the_chairs_closing_ends_the_sitting_after_a_minute_of_quiet_and_a_handover_does_not():
    sit = cap.Sitting()
    sit.lines([{"od": 1000, "do": 1004, "tekst": "Otvaram prvu sednicu Odbora za spoljne poslove."}], BODIES)
    assert (sit.state, sit.body, sit.proof) == ("sednica", "Odbor za spoljne poslove", "prepis")
    at = seconds(sit, 1000, [(60, True)])
    sit.lines([{"od": at - 5, "do": at, "tekst": "I ovim zaključujem, predajem sednicu izabranom predsedniku."}], BODIES)
    assert sit.state == "pauza"
    at = seconds(sit, at, [(40, True)])  # the new chair goes on: the closing was not the end
    assert sit.state == "sednica" and not sit.ended
    sit.lines([{"od": at, "do": at + 3, "tekst": "Zaključujem prvu sednicu Odbora za spoljne poslove."}], BODIES)
    seconds(sit, at + 3, [(cap.QUIET_AFTER_CLOSE + 1, False)])
    assert [s["kraj"] for s in sit.ended] == ["zatvaranje"] and sit.ended[0]["od"] == 1000


def test_the_next_opening_ends_the_sitting_before_it():
    sit = cap.Sitting()
    sit.lines([{"od": 0, "do": 4, "tekst": "Otvaram prvu sednicu Odbora za evropske integracije."}], BODIES)
    sit.lines([{"od": 300, "do": 304, "tekst": "Zaključujem prvu sednicu Odbora za evropske integracije."}], BODIES)
    sit.lines([{"od": 310, "do": 314, "tekst": "Imam zadovoljstvo da otvorim prvu sednicu Odbora za spoljne poslove."}],
              BODIES)
    assert sit.ended[0]["telo"] == "Odbor za evropske integracije" and sit.ended[0]["do"] == 300
    assert sit.body == "Odbor za spoljne poslove"
    sit.lines([{"od": 310, "do": 314, "tekst": "Imam zadovoljstvo da otvorim prvu sednicu Odbora za spoljne poslove."}],
              BODIES)  # read again with the next line: taken once
    assert len(sit.ended) == 1


def test_loudness_tells_speech_from_the_rooms_quiet():
    loud = cap.Loudness()
    quiet = struct.pack(f"<{cap.RATE}h", *([3] * cap.RATE))
    tone = struct.pack(f"<{cap.RATE}h", *(int(3000 * math.sin(i / 8)) for i in range(cap.RATE)))
    assert loud.feed(quiet * 20) == [False] * 20
    assert loud.feed(tone + quiet + tone[:cap.RATE]) == [True, False]  # the third second waits for its other half
    assert loud.feed(tone[cap.RATE:]) == [True]


def test_the_live_pages_view_of_a_channel():
    sit = cap.Sitting()
    sit.lines([{"od": 1000, "do": 1004, "tekst": "Otvaram prvu sednicu Odbora za Kosovo i Metohiju."}], BODIES)
    seconds(sit, 1000, [(30, True)])
    v = sit.view(1040, "Прва седница Одбора за Косово и Метохију")
    assert v["stanje"] == "sednica" and v["telo"] == "Odbor za Kosovo i Metohiju" and v["potvrda"] == "prepis"
    assert v["poslednji_govor_pre"] == 11 and set(v) == {"stanje", "od", "telo", "potvrda", "poslednji_govor_pre",
                                                         "naslov"}


def test_channels_are_the_known_streams_with_a_title():
    st = {"channels": {"Odbori 2": ["Прва седница Одбора за спољне послове", "200"], "Odbori 3": ["", ""],
                       "Ostalo1": ["нешто", "200"]}}
    assert cap.channels(st) == {"Odbori 2": ("nsOdbor2", "Прва седница Одбора за спољне послове")}


def test_a_closing_names_the_body_where_no_opening_was_heard():
    """Odbori 2, 2 Dec: the children's rights committee caught after its opening."""
    sit = cap.Sitting()
    seconds(sit, 1000, [(30, True)])
    assert (sit.state, sit.body, sit.proof) == ("sednica", "", "zvuk")
    sit.lines([{"od": 1030, "do": 1033, "tekst": "Zahvaljujem se svima na saradnji, zaključujem prvu sedmicu"},
               {"od": 1033, "do": 1036, "tekst": "odbora za prava deteta, osim ako neko nema nešto da doda,"}], BODIES)
    assert sit.body == "Odbor za prava deteta"


def test_a_runs_pieces_follow_on_the_sounds_clock(tmp_path):
    """The stream comes faster than real time at first: a piece starts where the one before it ended."""
    c = cap.Catch.__new__(cap.Catch)
    c.dir, c.clock, c.last = tmp_path, {}, ()
    for name, secs in (("p20261202155041-0.wav", 120), ("p20261202155231-0.wav", 5), ("p20261202160000-1.wav", 1)):
        (tmp_path / name).write_bytes(bytes(44 + 2 * cap.RATE * secs))
    ps = c.pieces()
    assert c.at(ps[1]) - c.at(ps[0]) == 120  # named 110 s later
    assert c.at(ps[2]) == cap.piece_start(ps[2])  # a new ffmpeg after a break: by its name


def test_an_opening_whisper_split_in_two():
    """Odbori 2, 2 Dec, the economy committee in the archive: "ot voram prvu sednicu"."""
    said = [{"od": 0, "do": 4, "tekst": "Dobar dan, vreme da krenemo. Poštovani članovi odbora, ot"},
            {"od": 4, "do": 9, "tekst": "voram prvu sednicu odbora za privredu, regionalni razvoj, tr"},
            {"od": 9, "do": 13, "tekst": "govinu, turizam i energetiku Narodne skupštine Republike Sr"}]  # the name on three
    got = tool.boundaries(said, BODIES)
    assert [(b["vrsta"], b["telo"][:21]) for b in got] == [("otvaranje", "Odbor za privredu, re")]
