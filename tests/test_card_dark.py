from PIL import Image

from zailiprotiv import card


def test_the_dark_card_draws_a_law_and_a_bill(tmp_path, monkeypatch):
    monkeypatch.setenv("ZAILIPROTIV_CACHE", str(tmp_path / "cache"))
    gist = "Prema predlagaču, zakon daje amnestiju licima koja se terete za krivično delo. " * 3
    card.picture(tmp_path / "zakon.png", "Usvojen 23. april 2026.", "Zaštita potrošača", gist, {"za": 141, "protiv": 18})
    card.picture(tmp_path / "predlog.png", "Predlog poslanika · podnet 7. decembar 2026.", "Predlog zakona o amnestiji", "", None, True)
    for name in ("zakon.png", "predlog.png"):
        assert Image.open(tmp_path / name).size == (1200, 630)
    assert len(list((tmp_path / "cache" / "og").glob("d*.png"))) == 2  # drawn once each, kept for the next build
