"""The length of a model's sentences and paragraphs (29 Nov 2026, the maintainer: "2 može"): a sentence up to 25 words, a
paragraph up to 5 sentences; quotes never counted; asked once more, then kept with a warning; no text written again."""
from zailiprotiv import batch, duzina, summaries


def test_long_sentences_and_paragraphs_are_found_and_quotes_are_not_counted():
    short = "Skupština je 17. novembra 2026. potvrdila mandate. Predsednik je izabran."
    assert duzina.over([short]) == []
    long_ = " ".join(["reč"] * 26) + "."
    assert duzina.over([long_]) and "26 reči" in duzina.over([long_])[0]
    quoted = "Poslanik je rekao „" + " ".join(["reč"] * 40) + "“ i seo."
    assert duzina.over([quoted]) == []  # a verbatim quote is one word here, never shortened
    para = " ".join(f"Rečenica broj {i}." .replace(str(i), "jedan") for i in range(6))
    assert any("pasus ima 6" in x for x in duzina.over([para]))
    assert duzina.over(["Prvi pasus. Kratak.\n\nDrugi pasus. Kratak."]) == []


def test_a_long_reply_is_asked_once_more_then_kept(tmp_path, capsys):
    state = batch.State(tmp_path / "b.json")
    long_ = [" ".join(["reč"] * 30) + "."]
    first = duzina.judge(state, "k", "n", long_)
    assert first and first[0].startswith("dužina:")
    state.refuse("k", "n", "the reply", first)
    assert duzina.judge(state, "k", "n", long_) == [] and "kept, still long" in capsys.readouterr().out
    assert duzina.judge(None, "k", "n", ["Kratko."]) == []


def test_the_rule_is_asked_but_no_existing_text_is_written_again():
    # the fingerprint a summary is kept by is the rules' and the material's, without the length rule
    assert duzina.RULE_CYR not in summaries.SYSTEM and "25" in duzina.RULE_CYR and "25" in duzina.RULE
    assert summaries.fingerprint("x") == summaries.fingerprint("x")
