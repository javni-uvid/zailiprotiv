"""How long a working body waited from its first sitting to its second (tools/prva_druga.py, 2 Dec 2026)."""

import importlib.util
from pathlib import Path

TOOL = Path(__file__).resolve().parents[1] / "tools" / "prva_druga.py"
spec = importlib.util.spec_from_file_location("prva_druga", TOOL)
prva_druga = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prva_druga)


def test_first_and_second_by_the_titles_whole_word_in_either_script():
    sittings = {
        "1": {"title": "Прва седница Одбора за рад", "number": "Прва", "day": "2024-04-02"},
        "2": {"title": "Другa седница Одбора за рад", "number": "Другa", "day": "2024-09-16"},  # a Latin "a"
        "3": {"title": "Prva sednica Odbora za finansije", "number": "Prva", "day": "2016-06-27"},
        "4": {"title": "2. sednica Odbora za finansije", "number": "2.", "day": "2016-07-04"},
        "5": {"title": "Прва заједничка седница Одбора за рад и Одбора за финансије", "number": "Прва заједничка",
              "day": "2024-05-01"},
        "6": {"title": "Прва седница Пододбора за спорт", "number": "Прва", "day": "2026-05-08"},
        "7": {"title": "Двадесет друга седница Одбора за рад", "number": "Двадесет друга", "day": "2025-01-01"},
    }
    done, open_ = prva_druga.gaps(sittings)
    assert {(r["body"], r["days"]) for r in done} == {("odbora za rad", 167), ("odbora za finansije", 7)}
    assert {(r["body"], r["why"], r["kind"]) for r in open_} == {
        ("pododbora za sport", "no second by title", "pododbor"),
        ("odbora za rad i odbora za finansije", "no first and no second by title", "odbor")}
    assert prva_druga.summary(done) == {"n": 2, "mean": 87, "median": 87.0, "min": 7, "max": 167}
