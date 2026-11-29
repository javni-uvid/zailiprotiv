"""The lists' colours, a ladder of lightness by seats (29 Nov 2026, the maintainer: "Može B za boju", "Može prva")."""
import re
from pathlib import Path

from zailiprotiv import pages_mikrofon, site

ROOT = Path(__file__).resolve().parents[1]


def lum(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    r, g, b = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    x, y = sorted((lum(a), lum(b)), reverse=True)
    return (x + 0.05) / (y + 0.05)


def test_the_colours_are_a_ladder_by_the_order_they_were_chosen_for_and_hold_on_their_grounds():
    live, _ = pages_mikrofon._uzivo()
    css = (ROOT / "live/uzivo/static/live.css").read_text(encoding="utf-8")
    light = dict(re.findall(r"--(c-av|c-sl|c-mn): (#[0-9a-f]{6})", css.split("prefers-color-scheme: dark")[0]))
    dark = dict(re.findall(r"--(c-av|c-sl|c-mn): (#[0-9a-f]{6})", css.split("prefers-color-scheme: dark")[1].split("}")[0]))
    steps = [live.LIST_COLOURS[n] for n in live.LADDER] + ["c-mn"]  # most seats first, "ostali" last
    for theme, grounds in ((light, ("#111318", "#ffffff")), (dark, ("#111318", "#1b1e25"))):
        lums = [lum(theme[k]) for k in steps]
        assert lums == sorted(lums), theme  # darkest for most seats, lightest for the rest
        assert all(contrast(theme[k], g) >= 3 for k in steps for g in grounds)  # a bar at 3:1 on the card and the page
    assert live.HEX["c-sl"] == light["c-sl"] and live.HEX["c-av"] == light["c-av"]  # the pictures as the page
    style = (ROOT / "src/zailiprotiv/static/style.css").read_text(encoding="utf-8")
    assert f"--g-av: {light['c-av']}; --g-sl: {light['c-sl']}; --g-mn: {light['c-mn']};" in style
    assert f"--g-av: {dark['c-av']}; --g-sl: {dark['c-sl']}; --g-mn: {dark['c-mn']};" in style


def test_the_build_says_when_the_seats_no_longer_follow_the_ladder(capsys):
    groups = [{"name": "Studentska lista", "n": 140}, {"name": "Aleksandar Vučić - Srbija pobeđuje", "n": 102}, {"name": "X", "n": 8}]
    assert site.ladder_holds(groups)
    groups[1]["n"] = 150
    assert not site.ladder_holds(groups) and "choose them again" in capsys.readouterr().out
