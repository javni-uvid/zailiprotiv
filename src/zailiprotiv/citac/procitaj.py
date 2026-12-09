"""Čita strane jednog PDF-a i za svaku reč vraća: tekst, položaj reda, podebljano, kurziv, precrtano, i da li je reč pod navodnicima.

Strana koja ima slova u PDF-u čita se iz PDF-a (redovi.py). Strana bez slova je sken: pretvara se u sliku od 300
tačaka po inču, čita je Tesseract (tačniji srpski model), a podebljano, kurziv i precrtano mere se sa slike (sken.py).
"""
import os
import re
import shutil
import subprocess
import tempfile

import pymupdf

from zailiprotiv.citac import redovi, sken

# Tesseract iz PATH-a, ili sa uobičajenog mesta na Windowsu. Tačniji modeli (tessdata_best: srp, srp_latn, eng) iz
# ZAILIPROTIV_TESSDATA; bez njih se čita modelima koje Tesseract ima uz sebe (brži, manje tačni).
TESSERACT = (os.environ.get("TESSERACT") or shutil.which("tesseract")
             or next((p for p in [r"C:\Program Files\Tesseract-OCR\tesseract.exe"] if os.path.exists(p)), None))
TESSDATA = os.environ.get("ZAILIPROTIV_TESSDATA") or None
TESSDATA_BRZI = os.environ.get("ZAILIPROTIV_TESSDATA_BRZI") or None
DPI = 300
SLOVO = re.compile(r"[^\W\d_]")
BROJ = re.compile(r"^\d+[.)]?$")
NECITKO = 55  # red sa prosečnim poverenjem Tesseracta ispod ovoga vodi se kao nečitak (pečat, rukopis)


def strane_iz(opis, ukupno):
    out = []
    for deo in opis.split(","):
        a, _, b = deo.partition("-")
        out.extend(range(int(a), int(b or a) + 1))
    return [n for n in out if 1 <= n <= ukupno]


def ocr(slika, osnova, jezici, tessdata=None):
    okolina = dict(os.environ, OMP_THREAD_LIMIT="2")  # najviše dva jezgra, da računar ostane slobodan
    tessdata = tessdata or TESSDATA
    subprocess.run([TESSERACT, slika, osnova, *(["--tessdata-dir", tessdata] if tessdata else []), "-l", jezici, "--psm", "6", "-c", "tessedit_create_tsv=1"],
                   capture_output=True, check=True, env=okolina)
    with open(osnova + ".tsv", encoding="utf-8") as f:
        return f.read()


def skenirana(page, n):
    """Strana se prvo čita sa oba pisma. Ako su slova pretežno latinična, čita se ponovo samo latiničnim modelom:
    sa oba modela Tesseract u latiničnom tekstu poneku reč pročita ćirilicom („и Bujanovcu га“). Ćirilična strana
    ostaje na oba modela (zbog rimskih brojeva); pojedini redovi se posle čitaju ponovo drugim modelom (sken.py)."""
    with tempfile.TemporaryDirectory() as d:
        slika, osnova = os.path.join(d, "s.png"), os.path.join(d, "s")
        page.get_pixmap(dpi=DPI, colorspace=pymupdf.csGRAY).save(slika)
        reci = " ".join(r[1] for r in sken.tsv_reci(ocr(slika, osnova, "srp+srp_latn")))
        cir, lat = len(re.findall(r"[А-Яа-яЂЈЉЊЋЏђјљњћџ]", reci)), len(re.findall(r"[A-Za-zČĆŽŠĐčćžšđ]", reci))
        latinica = lat > 2 * cir
        if latinica:
            ocr(slika, osnova, "srp_latn")
        drugo = None
        if not latinica:  # drugo mišljenje za reči pročitane latiničnim slovima usred ćirilice: brzi model
            ocr(slika, osnova + "2", "srp+srp_latn", TESSDATA_BRZI)
            drugo = osnova + "2.tsv"
        s = sken.strana(slika, osnova + ".tsv", n, DPI, TESSERACT, TESSDATA, latinica, drugo)
        s["pismo"] = "latinica" if latinica else "ćirilica"
        procitaj_precrtano(s, slika, osnova, "srp_latn" if latinica else "srp+srp_latn")
        for r in s["redovi"]:
            for w in r["reci"]:
                del w["okvir"]
        return s


def procitaj_precrtano(s, slika, osnova, jezici):
    """Tesseract precrtanu reč čita zajedno sa crtom, pa izađe besmislica („Бујаневањ“ za „Бујановац“). Zato se na
    kopiji slike crte izbrišu, cela strana pročita ponovo, i precrtane reči uzmu tekst iz tog drugog čitanja (po
    mestu na strani). Briše se i u kratkim rečima između dve precrtane, koje se same ne mere. Staro čitanje ostaje
    u polju „sa_crtom“."""
    nizovi = []  # (red, prvi, poslednji): uzastopne precrtane reči u jednom redu
    for r in s["redovi"]:
        reci, i = r["reci"], 0
        while i < len(reci):
            def ide(k):
                w = reci[k]
                return w["x"] or (w["kratka"] and ((k > 0 and reci[k - 1]["x"]) or (k + 1 < len(reci) and reci[k + 1]["x"])))
            if ide(i):
                j = i
                while j + 1 < len(reci) and ide(j + 1):
                    j += 1
                nizovi.append((r, i, j))
                i = j + 1
            else:
                i += 1
    if not nizovi:
        return
    sken.obrisi_crte(slika, osnova + "-bez.png", [w["okvir"] for r, i, j in nizovi for w in r["reci"][i:j + 1]])
    drugo = sken.tsv_reci(ocr(osnova + "-bez.png", osnova + "-bez", jezici))
    for r, i, j in sorted(nizovi, key=lambda q: -q[1]):  # zdesna nalevo, da se mesta u redu ne pomeraju
        stare = r["reci"][i:j + 1]
        x0, x1 = stare[0]["okvir"][0], stare[-1]["okvir"][0] + stare[-1]["okvir"][2]
        y0, vis = min(w["okvir"][1] for w in stare), max(w["okvir"][3] for w in stare)
        novo = sorted([d for d in drugo if x0 - 0.2 * vis <= d[2] + d[4] / 2 <= x1 + 0.2 * vis and y0 <= d[3] + d[5] / 2 <= y0 + vis], key=lambda d: d[2])
        if not novo:
            continue
        pov_staro, pov_novo = sum(w["poverenje"] for w in stare) / len(stare), sum(d[6] for d in novo) / len(novo)
        if " ".join(d[1] for d in novo) == " ".join(w["t"] for w in stare) or pov_novo < pov_staro - 10:
            continue
        nove = [dict(stare[0], t=d[1], poverenje=round(d[6]), okvir=[d[2], d[3], d[4], d[5]], x=True, kratka=False) for d in novo]
        nove[0]["sa_crtom"] = " ".join(w["t"] for w in stare)
        r["reci"][i:j + 1] = nove


def od_suseda(reci, polje, mera):
    """Mera se veruje samo za reč sa bar tri slova. Kraće reči, brojevi i znaci uzimaju ono što važi za najbliže
    izmerene reči levo i desno u istom redu (obe moraju biti iste, ako postoje obe)."""
    mer = [mera(w) if len(SLOVO.findall(w["t"])) >= 3 and w["deb"] > 0 else None for w in reci]
    for i, w in enumerate(reci):
        if mer[i] is not None:
            w[polje] = mer[i]
            continue
        levo = next((m for m in reversed(mer[:i]) if m is not None), None)
        desno = next((m for m in mer[i + 1:] if m is not None), None)
        if polje == "b" and BROJ.match(w["t"]) and i > 0 and mer[i - 1] is not None:
            w[polje] = mer[i - 1]  # broj odmah iza reči ide uz nju: „Članom 7.“
            continue
        w[polje] = (any(c.isalnum() for c in w["t"]) and (levo is not None or desno is not None)
                    and levo is not False and desno is not False)


# Šta Tesseract u ćirilici napravi od rimskog broja ispred naslova. Samo jednoznačni slučajevi: „1.“ se ne dira,
# jer neki predlozi delove zaista broje arapskim brojevima, a „М“ je kod nas ispadalo i od IV i od V.
RIMSKI_OD = {"П": "II", "Ш": "III", "У": "V", "УІ": "VI", "УI": "VI", "УП": "VII", "УШ": "VIII", "ІУ": "IV", "IУ": "IV", "ТУ": "IV",
             "ГУ": "IV", "Х": "X", "ІХ": "IX", "IХ": "IX", "ІІ": "II", "ІІІ": "III", "І": "I"}


def rimski(r):
    """Prva reč reda koji je dalje ceo velikim slovima (bar dve reči): ako je jedan od poznatih pogrešno pročitanih
    rimskih brojeva, ispravlja se, a ono što je pročitano ostaje zapisano u polju „izvorno“."""
    reci = r["reci"]
    if len(reci) < 3:
        return
    m = re.match(r"^([^\W\d_]{1,3})([.,:]?)$", reci[0]["t"])
    ostalo = [w["t"] for w in reci[1:] if SLOVO.search(w["t"])]
    if m and m.group(1) in RIMSKI_OD and len(ostalo) >= 2 and all(t == t.upper() for t in ostalo):
        reci[0]["izvorno"] = reci[0]["t"]
        reci[0]["t"] = RIMSKI_OD[m.group(1)] + m.group(2)
        r["rimski"] = True


NAVODNICI = "„“”\"«»‚‘’ˮ″‟"  # i ređi oblici koje Word ume da stavi (ˮ ″ ‟)
OTVARA = "„«‚"
NAJDUZI_NAVOD = 400  # reči; duži „navod“ je verovatno zalutao navodnik, pa se poništava


def oznaci_navode(strana):
    """Reči pod navodnicima dobijaju oznaku „n“: nazivi propisa i glasila („Službeni glasnik RS“), navedeni tekst
    odredbe koja se dodaje, naslovi. Navod se prati kroz redove jedne strane, a u tabeli unutar jedne ćelije.
    Navodnik na početku reči otvara navod, a navodnik na kraju reči (ispred tačke ili zareza) ga zatvara; isti znak
    ume da stoji i na početku i na kraju, pa se gleda mesto, ne oblik. Ne prenosi se na sledeću stranu."""
    def kroz(redovi):
        otvoren = []  # reči u navodu koji još nije zatvoren
        for r in redovi:
            if r.get("necitko"):
                continue
            for w in r["reci"]:
                t = w["t"]
                pocetak, kraj = t.lstrip("(["), t.rstrip(".,;:!?)]")
                otvara = pocetak[:1] in NAVODNICI and len(pocetak) > 1
                zatvara = kraj[-1:] in NAVODNICI and kraj[-1:] not in OTVARA and len(kraj) > 1
                if not otvoren:
                    if otvara:
                        otvoren.append(w)
                        if zatvara and len(kraj.strip(NAVODNICI)) > 0 and kraj is not pocetak[:1]:
                            w["n"] = True
                            otvoren = []
                else:
                    otvoren.append(w)
                    if zatvara or t.strip(".,;:!?)") in tuple(NAVODNICI):
                        for q in otvoren:
                            q["n"] = True
                        otvoren = []
                    elif len(otvoren) > NAJDUZI_NAVOD:
                        otvoren = []
        for q in otvoren:  # navod koji prelazi na sledeću stranu: označava se do kraja ove
            q["n"] = True
        return bool(otvoren)

    strana["navod_otvoren"] = kroz(strana["redovi"])
    for t in strana.get("tabele", []):
        for traka in t["trake"]:
            for c in traka:
                kroz(c["redovi"])


def oceni_sken(strane):
    """Podebljano: potez bar 1,3 puta deblji od uobičajenog u dokumentu (medijana po svim rečima skeniranih strana).
    Kurziv: slova nagnuta udesno između 0,15 i 0,30; veći nagib nije pismo nego smetnja na slici."""
    deb = sorted(w["deb"] for s in strane for r in s["redovi"] for w in r["reci"] if w["deb"] > 0)
    if not deb:
        return None
    obicno = deb[len(deb) // 2]
    for s in strane:
        for r in s["redovi"]:
            reci = r["reci"]
            r["necitko"] = sum(w["poverenje"] for w in reci) / len(reci) < NECITKO
            for i, w in enumerate(reci):  # kratka reč je precrtana samo ako su precrtane obe susedne reči u redu
                if w["kratka"]:
                    w["x"] = 0 < i < len(reci) - 1 and reci[i - 1]["x"] and not reci[i - 1]["kratka"] and reci[i + 1]["x"] and not reci[i + 1]["kratka"]
            od_suseda(r["reci"], "b", lambda w: w["deb"] >= 1.3 * obicno)
            od_suseda(r["reci"], "i", lambda w: 0.15 <= w["nagib"] <= 0.3)
            rimski(r)
            if r["necitko"]:  # u nečitkom redu mere sa slike ne znače ništa
                for w in reci:
                    w["x"] = w["b"] = w["i"] = False
    return obicno


def procitaj(pdf, najvise_skena=200):
    """Ceo dokument, strana po strana. Skeniranih strana čita se najviše najvise_skena (Tesseract je spor); strana
    preko toga, i svaka skenirana kad Tesseract nije instaliran, ostaje bez redova."""
    doc = pymupdf.open(str(pdf))
    out, skenova = [], 0
    for n in range(1, doc.page_count + 1):
        page = doc[n - 1]
        if len("".join(page.get_text().split())) >= 50:
            s = redovi.strana(doc, n)
            s["vrsta"] = "digitalna"
        elif TESSERACT and skenova < najvise_skena:
            skenova += 1
            s = skenirana(page, n)
            s["vrsta"] = "skenirana"
        else:
            s = {"strana": n, "redovi": [], "tabele": [], "vrsta": "nepročitana"}
        s["visina"] = round(page.rect.height)
        out.append(s)
    obicno = oceni_sken([s for s in out if s["vrsta"] == "skenirana"])
    for s in out:
        oznaci_navode(s)
    return {"pdf": os.path.basename(str(pdf)), "strana_ukupno": doc.page_count, "obican_potez": obicno, "strane": out}
