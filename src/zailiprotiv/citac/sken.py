"""Skenirana strana: reči koje je pročitao Tesseract (sa položajem) i mere sa slike za svaku reč.

Sa slike se meri troje, jer u skenu nema podataka o pismu:
- precrtano: kroz sredinu reči ide vodoravna crta koja prelazi i malo preko njenih ivica, u razmak ka susednim rečima
  (slova neprecrtane reči nikad ne ulaze u taj razmak; crta ume da bude tanka i siva, pa se računa i svetlije mastilo);
- debljina poteza: po njoj se kasnije odlučuje šta je podebljano;
- nagib slova: po njemu se kasnije odlučuje šta je kurziv.
Na ćiriličnoj strani red u kome su bar dve reči latinicom čita se ponovo samo engleskim modelom, i uzima se to čitanje
ako je Tesseract u njega sigurniji (srpski model engleske reči čita kao ćirilicu). Pojedinačne reči pročitane
latiničnim slovima koja liče na ćirilična zamenjuju se iz drugog čitanja iste strane (drugo_misljenje).
Izlaz je istog oblika kao kod redovi.py.

"""
import csv
import io
import os
import re
import subprocess
import tempfile

import pymupdf

PRAG = 0.87  # koliki deo širine (reč i razmak sa obe strane) crta mora da pokrije
SIVO = 200  # tačka tamnija od ovoga je mastilo (0 crno, 255 belo)
PREKO = 0.12  # koliko se gleda preko ivica reči, kao deo njene visine
NAGIBI = [i * 0.05 for i in range(0, 9)]  # 0 je uspravno; 0,2 je oko 11 stepeni udesno
LATINICA = re.compile(r"^[A-Za-z]{2,}[.,;:!?]*$")
LAT_SLOVO = re.compile(r"[A-Za-z]")
CIR_SLOVO = re.compile(r"[А-Яа-яЂЈЉЊЋЏђјљњћџ]")
RIMSKI = re.compile(r"^[(]?[IVXLC]+[.,:)]?$")
LICE = dict(zip("AaBCcEeHJjKkMOoPpTXxYy", "АаВСсЕеНЈјКкМОоРрТХхУу"))
CIFRA_U_RECI = re.compile(r"[A-Za-z][0-9]+[A-Za-z]|^[0-9]+[A-Za-z]{2,}")


def precrtana(pix, x, y, w, h):
    """Najveći udeo tamnih tačaka u jednom vodoravnom nizu kroz srednji deo reči (niz debljine 3 tačke, zbog nagiba skena)."""
    n, sirina, uzorci = pix.n, pix.width, pix.samples
    preko = max(2, int(h * PREKO))
    x, w = max(0, x - preko), min(sirina - max(0, x - preko), w + 2 * preko)
    naj = 0.0
    for red in range(y + int(h * 0.38), y + int(h * 0.62) + 1):
        tamnih = 0
        for kol in range(x, x + w):
            for d in (-1, 0, 1):
                r = red + d
                if 0 <= r < pix.height and uzorci[(r * sirina + kol) * n] < SIVO:
                    tamnih += 1
                    break
        naj = max(naj, tamnih / max(1, w))
    return naj


def obrisi_crte(png, izlaz, okviri):
    """Pravi kopiju slike strane na kojoj su crte precrtavanja izbrisane, da bi se precrtan tekst pročitao ponovo.
    U okviru svake precrtane reči traže se vodoravni nizovi kroz srednji deo visine u kojima je bar 60 % tačaka
    tamno: to je crta. Tačke crte se beli, osim tamo gde je i odmah iznad i odmah ispod crte mastilo, jer tu
    crtu preseca potez slova i on treba da ostane ceo."""
    pix = pymupdf.Pixmap(png)
    n, sirina, visina = pix.n, pix.width, pix.height
    b = bytearray(pix.samples)

    def tamno(r, k):
        return 0 <= r < visina and 0 <= k < sirina and b[(r * sirina + k) * n] < SIVO

    for x, y, w, h in okviri:
        preko = max(2, int(h * PREKO))
        x0, x1 = max(0, x - preko), min(sirina, x + w + preko)
        redovi = [r for r in range(y + int(h * 0.3), y + int(h * 0.7) + 1)
                  if sum(1 for k in range(x0, x1) if tamno(r, k)) >= 0.6 * (x1 - x0)]
        if not redovi:
            continue
        vrh, dno = min(redovi) - 1, max(redovi) + 1
        for k in range(x0, x1):
            if (tamno(vrh - 1, k) or tamno(vrh - 2, k)) and (tamno(dno + 1, k) or tamno(dno + 2, k)):
                continue
            for r in range(vrh, dno + 1):
                if 0 <= r < visina:
                    for c in range(n):
                        b[(r * sirina + k) * n + c] = 255
    pymupdf.Pixmap(pix.colorspace, sirina, visina, bytes(b), bool(pix.alpha)).save(izlaz)


def debljina(pix, x, y, w, h):
    """Debljina poteza u reči: prosečna dužina vodoravnog niza tamnih tačaka (srednja polovina nizova). Uspravne crte
    slova daju većinu tih nizova, a kod podebljanih slova su šire. Vraća 0 ako u okviru nema dovoljno mastila."""
    n, sirina, uzorci = pix.n, pix.width, pix.samples
    nizovi = []
    for red in range(max(0, y), min(pix.height, y + h)):
        duz = 0
        for kol in range(max(0, x), min(sirina, x + w) + 1):
            tamno = kol < min(sirina, x + w) and uzorci[(red * sirina + kol) * n] < 128
            if tamno:
                duz += 1
            elif duz:
                nizovi.append(duz)
                duz = 0
    if len(nizovi) < 10:
        return 0.0
    nizovi.sort()
    sredina = nizovi[len(nizovi) // 4: len(nizovi) * 3 // 4 + 1]  # srednja polovina: bez tankih serifa i dugih vodoravnih crta
    return round(sum(sredina) / len(sredina), 2)


def nagib(pix, x, y, w, h):
    """Nagib slova u reči. Reč se u mislima iskosi za svaki od nagiba iz NAGIBI i gleda se kad uspravne crte slova
    najbolje padnu jedna iznad druge (tada je zbir kvadrata tamnih tačaka po kolonama najveći). Uspravna slova daju 0."""
    n, sirina, uzorci = pix.n, pix.width, pix.samples
    tamne = [(kol, red) for red in range(max(0, y), min(pix.height, y + h)) for kol in range(max(0, x), min(sirina, x + w))
             if uzorci[(red * sirina + kol) * n] < 128]
    if len(tamne) < 30:
        return 0.0
    naj, naj_s = -1, 0.0
    for s in NAGIBI:
        kolone = {}
        for kol, red in tamne:
            k = int(kol + s * (red - y))  # niži redovi se pomeraju udesno, pa se nagnuta crta uspravi
            kolone[k] = kolone.get(k, 0) + 1
        ocena = sum(v * v for v in kolone.values())
        if ocena > naj:
            naj, naj_s = ocena, s
    return round(naj_s, 2)


def tsv_reci(tekst):
    """Reči iz Tesseractovog TSV izlaza: (ključ reda, tekst, x, y, širina, visina, poverenje)."""
    out = []
    for r in csv.DictReader(io.StringIO(tekst), delimiter="\t", quoting=csv.QUOTE_NONE):
        t = (r.get("text") or "").strip()
        if r["level"] == "5" and t and t.strip("|"):  # sama uspravna crta je trag ivice papira, nije tekst
            out.append(((int(r["block_num"]), int(r["par_num"]), int(r["line_num"])), t, int(r["left"]), int(r["top"]),
                        int(r["width"]), int(r["height"]), float(r["conf"])))
    return out


def ponovo_procitaj(pix, reci, tesseract, tessdata, jezik):
    """Isti red isečen iz slike i pročitan drugim jezičkim modelom. Vraća reči u istom obliku kao tsv_reci."""
    rub = 12
    x0, y0 = max(0, min(r[2] for r in reci) - rub), max(0, min(r[3] for r in reci) - rub)
    x1, y1 = min(pix.width, max(r[2] + r[4] for r in reci) + rub), min(pix.height, max(r[3] + r[5] for r in reci) + rub)
    isecak = pymupdf.Pixmap(pix.colorspace, pymupdf.IRect(x0, y0, x1, y1))
    isecak.set_rect(isecak.irect, (255,) * pix.n)
    isecak.copy(pix, pymupdf.IRect(x0, y0, x1, y1))
    with tempfile.TemporaryDirectory() as d:
        slika = os.path.join(d, "red.png")
        isecak.save(slika)
        subprocess.run([tesseract, slika, os.path.join(d, "red"), *(["--tessdata-dir", tessdata] if tessdata else []), "-l", jezik, "--psm", "7",
                        "-c", "tessedit_create_tsv=1"], capture_output=True, check=True)
        with open(os.path.join(d, "red.tsv"), encoding="utf-8") as f:
            novo = tsv_reci(f.read())
    return [(reci[0][0], t, x + x0, y + y0, w, h, c) for _, t, x, y, w, h, c in novo]


def poverenje(reci):
    return sum(r[6] for r in reci) / len(reci)


def engleski(pix, reci, tesseract, tessdata):
    """Red pročitan samo engleskim modelom, ili None ako Tesseract u to čitanje nije sigurniji nego u prvo."""
    novo = ponovo_procitaj(pix, reci, tesseract, tessdata, "eng")
    return novo if novo and poverenje(novo) > poverenje(reci) else None


def drugo_misljenje(reci, drugo):
    """U ćiriličnom tekstu Tesseract poneku reč pročita latiničnim slovima koja liče („YkMHyT“ za „Укинут“, „Ha“ za
    „на“). Ista strana se zato pročita i drugim (brzim) jezičkim modelom, koji greši na drugim mestima. Sumnjiva reč
    se zamenjuje rečju iz drugog čitanja koja stoji na istom mestu, ako je ta cela ćirilicom. Rimski brojevi se ne
    diraju, kao ni red u kome je latinicom bar trećina reči (to je strani tekst, ne greška). Vraća (reči, broj zamena)."""
    sumnjive = [i for i, r in enumerate(reci) if LAT_SLOVO.search(r[1]) and not RIMSKI.match(r[1])]
    sa_slovima = sum(1 for r in reci if LAT_SLOVO.search(r[1]) or CIR_SLOVO.search(r[1]))
    if not sumnjive or 3 * len(sumnjive) >= sa_slovima:
        return reci, 0
    reci, zamena = list(reci), 0
    for i in sumnjive:
        kljuc, t, x, y, w, h, c = reci[i]
        naj, naj_p = None, 0
        for n in drugo:
            if min(y + h, n[3] + n[5]) - max(y, n[3]) < 0.5 * h:
                continue  # nije u istom redu
            preklop = min(x + w, n[2] + n[4]) - max(x, n[2])
            if preklop > naj_p:
                naj, naj_p = n, preklop
        if naj and naj_p >= 0.6 * w and naj_p >= 0.6 * naj[4] and not LAT_SLOVO.search(naj[1]) and CIR_SLOVO.search(naj[1]):
            reci[i] = (kljuc, naj[1], x, y, w, h, naj[6])
            zamena += 1
        elif all(ch in LICE or not ch.isalpha() for ch in t):
            # Ni drugo čitanje nije pomoglo, a sva slova reči imaju ćiriličnog dvojnika („Koja“, „Ha“): zamenjuju se
            # slovo po slovo. Velika slova postaju mala (mala ćirilična н, к, т liče na velika latinična), osim prvog na početku rečenice.
            novo = "".join(LICE.get(ch, ch) for ch in t)
            pocetak = i == 0 or reci[i - 1][1][-1:] in ".!?:"  # veliko početno slovo ostaje samo na početku reda ili rečenice
            reci[i] = (kljuc, (novo[:1] if pocetak else novo[:1].lower()) + novo[1:].lower(), x, y, w, h, c)
            zamena += 1
    return reci, zamena


def strana(png, tsv, broj, dpi, tesseract=None, tessdata=None, latinica=False, drugo_tsv=None):
    pix = pymupdf.Pixmap(png)
    u_tacke = 72.0 / dpi
    po_redu = {}
    with open(tsv, encoding="utf-8") as f:
        for r in tsv_reci(f.read()):
            po_redu.setdefault(r[0], []).append(r)
    drugo = []
    if drugo_tsv:
        with open(drugo_tsv, encoding="utf-8") as f:
            drugo = tsv_reci(f.read())
    out = []
    for reci in po_redu.values():
        eng, zamena = False, 0
        if tesseract and latinica:
            # Latinična strana: red u kome su bar dve reči sa cifrom usred slova („4ND“, „L4W“) proba se engleskim.
            if sum(1 for r in reci if CIFRA_U_RECI.search(r[1])) >= 2:
                novo = engleski(pix, reci, tesseract, tessdata)
                if novo:
                    reci, eng = novo, True
        elif tesseract:
            # Ćirilična strana: red sa bar dve reči latinicom proba se engleskim; ako to nije bolje, sumnjive reči
            # se zamenjuju iz drugog čitanja iste strane.
            if sum(1 for r in reci if LATINICA.match(r[1])) >= 2:
                novo = engleski(pix, reci, tesseract, tessdata)
                if novo:
                    reci, eng = novo, True
            if not eng and drugo:
                reci, zamena = drugo_misljenje(reci, drugo)
        izmereno = []
        for _, t, x, y, w, h, c in reci:
            # Crta se meri za reč sa bar tri slova ili cifre, i za dvocifren broj. Dvoslovne reči (не, од, да) imaju
            # vodoravne crtice slova baš po sredini, pa ih mera lažno hvata; one kasnije uzimaju ocenu suseda.
            znakova, cifara = sum(ch.isalnum() for ch in t), sum(ch.isdigit() for ch in t)
            udeo = precrtana(pix, x, y, w, h) if znakova >= 3 or cifara >= 2 else 0.0
            izmereno.append({"t": t, "b": False, "i": False, "x": udeo >= PRAG, "razmak": True, "crta": round(udeo, 2),
                             "kratka": not (znakova >= 3 or cifara >= 2), "poverenje": round(c),
                             "deb": debljina(pix, x, y, w, h), "nagib": nagib(pix, x, y, w, h), "okvir": [x, y, w, h]})
        out.append({"levo": round(min(r[2] for r in reci) * u_tacke), "desno": round((pix.width - max(r[2] + r[4] for r in reci)) * u_tacke),
                    "y": round(min(r[3] for r in reci) * u_tacke), "engleski": eng, "zamenjeno": zamena, "reci": izmereno})
    out.sort(key=lambda r: (r["y"], r["levo"]))
    return {"strana": broj, "sirina": round(pix.width * u_tacke), "redovi": out}
