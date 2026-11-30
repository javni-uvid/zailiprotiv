"""A name the notes misspell, joined to its MP only when the slip is plain (29 Nov 2026: "(Ана Брбанић: …)" for Ana
Brnabić left a warning on the Fifteenth's first sitting with no MP)."""
from types import SimpleNamespace

from zailiprotiv import debates, mps


def test_one_slip_of_the_hand():
    assert debates.one_edit("брбанић", "брнабић")  # two letters exchanged, across one
    assert debates.one_edit("зечвић", "зечевић") and debates.one_edit("козмо", "козма") and debates.one_edit("шутанова", "шутановац")
    assert not debates.one_edit("брнабић", "брнабић") and not debates.one_edit("јовановић", "јованов")
    assert not debates.one_edit("абвгд", "бавдг")


def test_a_misspelt_name_is_its_mp_only_when_no_one_else_fits():
    roster = {debates.loose(mps.key(n)) for n in ("Брнабић Ана", "Јованов Миленко", "Ђурђевић Стаменковски Јелена")}
    real = {w for k in roster for w in k.split()}
    assert debates.misspelt("Ана Брбанић", roster, (), real) == "ана брнабић"
    assert debates.misspelt("Ана Брнабић", roster, (), real) is None  # an exact name is joined as it always was
    assert debates.misspelt("Јана Брбанић", roster, (), real) is None  # another first name
    two = roster | {debates.loose(mps.key("Брнабић Ана")).replace("брнабић", "брбаниђ")}
    assert debates.misspelt("Ана Брбанић", two, (), real) is None  # two MPs fit
    assert debates.misspelt("Ана Брбанић", roster, ["Ана Брбанин"], real) is None  # someone else at the sitting fits too
    assert debates.misspelt("Ана Брбанић", roster, ["АНА БРНАБИЋ", "Ана Брбанић"], real) == "ана брнабић"  # she herself
    assert debates.misspelt("Ана Брбанић", roster - {"ана брнабић"}, (), real) is None  # not an MP on that day
    assert debates.misspelt("Ана Брбанић", roster, (), real | {"брбанић"}) is None  # a real surname as written
    assert debates.misspelt("Ана Бин", {"ана бон"}, (), set()) is None  # too short to tell
    assert debates.misspelt("Сара Ел Сараг", roster, (), real) is None  # not two words


def test_the_measure_goes_to_the_mp_and_says_how_the_notes_write_the_name():
    from zailiprotiv import pages_floor
    people = {"ана брнабић": SimpleNamespace(name="Brnabić Ana", slug="brnabic-ana"),
              "миленко јованов": SimpleNamespace(name="Jovanov Milenko", slug="jovanov-milenko")}
    speech = lambda k, who, text, chair=False: (k, {"day": 1, "speaker": who, "chair": chair, "part": "other", "items": [], "text": text})
    notes = {"agenda": {}, "amendments": [],
             "days": [{"day": 1, "url": "", "title": "СТЕНОГРАФСКЕ БЕЛЕШКЕ - Прва седница", "date": "2026-11-25", "listed_date": "2026-11-25"}],
             "speeches": dict([
                 speech("00948", "МИЛЕНКО ЈОВАНОВ", "Поштовани, ово је мој говор о дневном реду."),
                 speech("00949", "ПРЕДСЕДНИК", "Молим вас за мир. (Ана Брбанић: Човече, има ризик за нас.) "
                                               "Ја морам поново да вам изрекнем опомену.", chair=True)])}
    seated = {"ана брнабић": [__import__("datetime").date(2026, 11, 19)], "миленко јованов": [__import__("datetime").date(2026, 11, 19)]}
    floor = pages_floor.count(debates={"15": {"s": notes}}, people=people, convs=[("15", None)], items_by_conv={}, seated=seated)
    [e] = [e for e in floor.by_conv[0]["events"] if e["type"] == "mera"]
    assert e["likely"]["slug"] == "brnabic-ana" and not e["to"]
    assert e["why"].endswith("; ime je u beleškama zapisano „Ana Brbanić“")
    assert "Ана Брбанић" in e["chair"]["text"]  # the notes' words as written
    [mine] = floor.per_mp["brnabic-ana"]
    assert mine["measures_likely"] == 1 and mine["measure_events"] == [e]
    # an exact name in the notes: as before, with no word about the spelling
    notes["speeches"]["00949"]["text"] = notes["speeches"]["00949"]["text"].replace("Брбанић", "Брнабић")
    floor = pages_floor.count(debates={"15": {"s": notes}}, people=people, convs=[("15", None)], items_by_conv={}, seated=seated)
    [e] = [e for e in floor.by_conv[0]["events"] if e["type"] == "mera"]
    assert e["likely"]["slug"] == "brnabic-ana" and "zapisano „" not in e["why"]


def test_a_sitting_without_notes_is_no_row_of_the_table():
    """An empty record (a page with no notes) gave "Po sednicama" a row with no title and 0 days (30 Nov 2026)."""
    from zailiprotiv import pages_floor
    people = {"миленко јованов": SimpleNamespace(name="Jovanov Milenko", slug="jovanov-milenko")}
    notes = {"agenda": {}, "amendments": [],
             "days": [{"day": 1, "url": "", "title": "СТЕНОГРАФСКЕ БЕЛЕШКЕ - Прва седница", "date": "2026-11-25",
                       "listed_date": "2026-11-25"}],
             "speeches": {"00001": {"day": 1, "speaker": "МИЛЕНКО ЈОВАНОВ", "chair": False, "part": "other", "items": [],
                                    "text": "Поштовани, ово је мој говор о дневном реду."},
                          "00002": {"day": 1, "speaker": "ПРЕДСЕДНИК", "chair": True, "part": "other", "items": [],
                                    "text": "Молим вас за мир. Ја морам поново да вам изрекнем опомену."}}}
    empty = {"agenda": {}, "amendments": [], "days": [], "speeches": {}}
    seated = {"миленко јованов": [__import__("datetime").date(2026, 11, 19)]}
    floor = pages_floor.count(debates={"15": {"s": notes, "e": empty}}, people=people, convs=[("15", None)],
                              items_by_conv={}, seated=seated)
    assert [r["url"] for r in floor.by_conv[0]["table"]] == ["s"] and floor.by_conv[0]["sittings"] == 1
