"""Čitač predloga zakona preuzet iz ogleda sa lančanjem (9. dec 2026): umesto teksta iz pdftotext-a čita reči sa
njihovim oblikom (podebljano, velika slova, kurziv, broj ispred, položaj u redu), pa naslove delova obrazloženja
nalazi po rečima i po obliku reda zajedno. Skenirane strane čita Tesseract (tačniji modeli tessdata_best, kad su
dati u ZAILIPROTIV_TESSDATA), a oblik reči meri se sa slike.

Moduli zadržavaju srpska imena iz ogleda (procitaj, redovi, sken, mapa), da bi se izmene mogle porediti sa njim.
Počiva na PyMuPDF-u (AGPL-3.0); kod sajta ostaje pod MIT licencom.
"""

from __future__ import annotations

from pathlib import Path

# Delovi mape koji idu u obrazloženje na sajtu, pod ključevima koje sajt već koristi.
DELOVI = {"ustavni osnov": "basis", "razlozi": "reasons", "objašnjenje rešenja": "explained", "sredstva": "funds",
          "analiza efekata": "effects", "hitnost": "urgency"}
DRUGI = "drugi dokument u istom PDF-u"


def obrazlozenje(pdf: Path | str, najvise_skena: int = 200) -> tuple[dict[str, str], bool, str]:
    """Delovi obrazloženja (prvi deo svake vrste, bez naslova), da li je išta pročitano sa skena, i tekst propratnog
    dela (pismo uz predlog, gde piše ko zastupa predlagača)."""
    from zailiprotiv.citac import mapa, procitaj
    dok = procitaj.procitaj(pdf, najvise_skena)
    out: dict[str, str] = {}
    propratno = ""
    for deo in mapa.mapa(dok, s_tekstom=True)["delovi"]:
        if deo["vrsta"] == "propratni deo" and not propratno:
            propratno = deo["telo"]
        if deo["vrsta"] == DRUGI:  # drugi predlog u istom PDF-u (ili isti, drugim pismom)
            break
        kljuc = DELOVI.get(deo["vrsta"])
        if kljuc and kljuc not in out and deo["telo"].strip():
            out[kljuc] = deo["telo"].strip()
    sken = any(s["vrsta"] == "skenirana" and s["redovi"] for s in dok["strane"])
    return out, sken and bool(out), propratno
