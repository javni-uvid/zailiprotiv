"""Mapa dokumenta: iz pročitanih strana (izlaz skripte procitaj.py za ceo dokument) nalazi delove predloga zakona.

Delovi: propratni deo (pismo, potpisi), tekst zakona, naslov obrazloženja, ustavni osnov, razlozi, objašnjenje
rešenja, sredstva, hitnost, ranije stupanje na snagu, analiza efekata, pregled odredaba, izjava o usklađenosti.
Naslov dela se prepoznaje po dve stvari zajedno: po rečima na početku reda i po obliku reda (velika slova,
podebljano, broj ispred, centrirano, podvučeno ili kurziv, kratak red). Sama reč nije dovoljna: i rečenica u
tekstu ume da počne sa „Ustavni osnov za donošenje ovog zakona…“.
Bez jezičkog modela.
"""
import re

U_LATINICU = {"а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "ђ": "dj", "е": "e", "ж": "z", "з": "z", "и": "i", "ј": "j", "к": "k",
              "л": "l", "љ": "lj", "м": "m", "н": "n", "њ": "nj", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "ћ": "c", "у": "u",
              "ф": "f", "х": "h", "ц": "c", "ч": "c", "џ": "dz", "ш": "s", "đ": "dj", "ž": "z", "č": "c", "ć": "c", "š": "s"}
BROJ_ISPRED = re.compile(r"^\(?([ivxlc]{1,5}|\d{1,2})[.):]?\s+|^(\d{1,2}|[ivx]{1,4})[.)](?=\S)")
# Reči kojima naslov dela počinje (latinicom, bez kvačica, malim slovima), posle broja ispred. Redosled je bitan:
# „razlozi za donošenje zakona po hitnom postupku“ mora da se proba pre „razlozi za donošenje“.
NASLOVI = [
    ("hitnost", r"(objasnjenje )?razlo\w+ (za|zbog) .*hitn|^hitn\w+ postup|^razlozi za hitn"),
    ("ranije stupanje na snagu", r"razlo\w+ .*(stup\w+ na snagu|pre osmog dana)|^stupanje na snagu pre"),
    ("ustavni osnov", r"ustavni(,? odnosno pravni)? osnov|pravni osnov( za donosenje| zakona|$)"),
    ("razlozi", r"razlo\w+ (za|zbog) (\w+ ){0,3}(dono\w*|done\w*|potvrdj\w*|izmen\w*)|razlozi i cilj"),
    ("objašnjenje rešenja", r"(sadrzina zakona \W* ?)?obj[ae]snjenj\w+ (osnovnih|pojedin\w*|pravnih|predlozenih|resenja)|osnovna resenja|obrazlozenje (pojedinacnih|pojedinih|osnovnih)|sadrzina zakona"),
    ("sredstva", r"(procena |ocena |iznos\w* )*(potreb\w+ )?(finansijsk\w+ sredst|sredst\w+ potrebn)|finansijski efekti|stvaranje finansijskih obaveza"),
    ("analiza efekata", r"(obrazac )?(izvestaj\w* o (sprovedenoj )?)?(ex ante )?analiz\w+ efekata|obrazac izvestaja o$"),
    ("pregled odredaba", r"pregled odred\w+|odredb\w+ (\w+ )?zakona koj\w+ se (menja|dopunj)"),
    ("izjava o usklađenosti", r"(obrazac )?izjav\w+ o (ne)?(mogucnosti )?usklad|tabela usklad"),
]
NASLOVI = [(vrsta, re.compile("^(?:" + uzorak + ")")) for vrsta, uzorak in NASLOVI]
OBRAZLOZENJE = re.compile(r"^obrazlozenje\W*$")
CLAN_1 = re.compile(r"^clan 1[.,]?$")  # na skenu tačka ume da bude pročitana kao zarez
ZAKON = re.compile(r"^(predlog )?(zakon\w*)( o\b| $|$)|^predlog$")


OCR_BROJ = re.compile(r"^(?:[pstgu1l|]{1,3}|t ?i{1,2})[.,]\s+(?=\w)")


RIMSKI = {"i": 1, "ii": 2, "iii": 3, "iv": 4, "v": 5, "vi": 6, "vii": 7, "viii": 8, "ix": 9, "x": 10, "xi": 11, "xii": 12}
# Posle ovih delova dolaze prilozi sa sopstvenim naslovima (glave zakona u pregledu odredaba, tačke analize), pa se
# tu nepoznat naslov sa rimskim brojem ne uzima kao nov deo obrazloženja.
PRILOZI = ("tekst zakona", "pregled odredaba", "analiza efekata", "izjava o usklađenosti")


def redni_broj(n):
    """Broj ispred naslova: rimski ili arapski, kao ceo broj; None ako ga nema."""
    m = re.match(r"^\(?([ivx]{1,4}|\d{1,2})[.):]", n)
    if not m:
        return None
    return RIMSKI.get(m.group(1)) or (int(m.group(1)) if m.group(1).isdigit() else None)


def norm(t):
    """Latinicom, malim slovima, bez kvačica; slova pisana sa razmacima (O B R A Z L O Ž E NJ E) se sastavljaju."""
    t = "".join(U_LATINICU.get(c, c) for c in t.lower())
    # OCR u razvučenom naslovu ume da pročita crtice i tilde između reči: reč bez slova i cifara se izbacuje.
    t = " ".join(w for w in t.split() if any(c.isalnum() for c in w))
    if re.fullmatch(r"(\S{1,2} ){3,}\S{1,2}", t):
        t = t.replace(" ", "")
    return t


def slova(t):
    return [c for c in t if c.isalpha()]


def udeo(reci, polje):
    sve = da = 0
    for w in reci:
        n = len(slova(w["t"])) + sum(c.isdigit() for c in w["t"])
        sve += n
        da += n if w.get(polje) else 0
    return da / sve if sve else 0.0


def margina(redovi, polje):
    """Kao u pregled.js: najmanji razmak od ivice od koga počinje (ili do koga stiže) bar desetina čitkih redova."""
    br = {}
    citki = [r for r in redovi if not r.get("necitko")]
    for r in citki:
        br[r[polje]] = br.get(r[polje], 0) + 1
    if not br:
        return 0
    dovoljno = [k for k, v in br.items() if v >= max(3, len(citki) / 10)]
    return min(dovoljno or br)


def znaci_reda(r, m_levo, m_desno):
    """Šta se vidi na redu: skup znakova oblika."""
    reci = r["reci"]
    sl = [c for w in reci for c in slova(w["t"])]
    z = set()
    if len(sl) >= 4 and sum(c == c.upper() for c in sl) / len(sl) >= 0.9:
        z.add("velika slova")
    if udeo(reci, "b") >= 0.9:
        z.add("podebljano")
    if udeo(reci, "i") >= 0.9:
        z.add("kurziv")
    if udeo(reci, "u") >= 0.9:
        z.add("podvučeno")
    a, b = r["levo"] - m_levo, r["desno"] - m_desno
    if a >= 6 and abs(a - b) <= min(8, a / 2):
        z.add("centrirano")
    if len(reci) <= 8:
        z.add("kratak red")
    return z


TEZINA = {"velika slova": 2, "podebljano": 2, "broj ispred": 1, "centrirano": 1, "kurziv": 1, "podvučeno": 1, "kratak red": 1}


def nadji_naslove(strane):
    """Svi redovi koji su naslov dela: (vrsta, strana, redni broj reda na strani, tekst, znaci)."""
    naslovi = []
    for s in strane:
        m_levo, m_desno = margina(s["redovi"], "levo"), margina(s["redovi"], "desno")
        for i, r in enumerate(s["redovi"]):
            if r.get("necitko") or len(r["reci"]) > 16:
                continue
            tekst = " ".join(w["t"] for w in r["reci"])
            n = norm(tekst)
            z = znaci_reda(r, m_levo, m_desno)
            bez_broja = BROJ_ISPRED.sub("", n, count=1)
            if bez_broja != n:
                z.add("broj ispred")
            ocena = sum(TEZINA[x] for x in z)
            if OBRAZLOZENJE.match(bez_broja) and z & {"velika slova", "podebljano", "centrirano"}:
                naslovi.append({"vrsta": "naslov obrazloženja", "strana": s["strana"], "red": i, "y": r["y"], "tekst": tekst, "znaci": sorted(z)})
                continue
            if ocena < 3:
                continue
            zadnji = naslovi[-1] if naslovi else None
            # Na skenu se rimski broj ume slepiti sa naslovom i pogrešno pročitati („ТУОБЈАШЊЕЊА“ za „IV. ОБЈАШЊЕЊА“):
            # kod reda velikim slovima naslov se traži i posle prvog, drugog ili trećeg slova.
            pokusaji = [bez_broja] + ([bez_broja[k:] for k in (1, 2, 3)] if "velika slova" in z and bez_broja == n else [])
            # Na skenu OCR rimski broj ispred naslova malim slovima čita kao slovo („П.“ za II, „Ш.“ za III, „ТУ.“
            # za IV, „1.“ za I): kratka oznaka sa tačkom ispred se skida, a naslov se i dalje traži po rečima.
            ocr_broj = OCR_BROJ.match(n) if s.get("vrsta") == "skenirana" and bez_broja == n else None
            if ocr_broj:
                pokusaji.append(n[ocr_broj.end():])
                if "broj ispred" not in z:
                    z.add("broj ispred")
                    ocena += TEZINA["broj ispred"]
            for vrsta, uzorak in NASLOVI:
                if any(uzorak.match(p) for p in pokusaji):
                    # „Pravni osnov:“ je u budžetu i natpis u opisu svakog programa (podebljan, kratak). Kao naslov
                    # dela važi samo uz broj ispred ili velikim slovima; „Ustavni osnov“ važi uvek.
                    if vrsta == "ustavni osnov" and "ustavni" not in bez_broja[:12] and not z & {"broj ispred", "velika slova"}:
                        break
                    # Naslov iste vrste kao deo koji je u toku je podnaslov („5. Analiza efekata na društvo“), ne nov deo.
                    if not (zadnji and zadnji["vrsta"] == vrsta):
                        naslovi.append({"vrsta": vrsta, "strana": s["strana"], "red": i, "y": r["y"], "tekst": tekst, "znaci": sorted(z),
                                        "broj": redni_broj(n)})
                    break
            else:
                # Naslov koji nije na spisku, a po obliku i broju pripada nizu delova obrazloženja (budžet:
                # „II. МАКРОЕКОНОМСКЕ ПРЕТПОСТАВКЕ…“): rimski broj koji nastavlja niz, velika slova.
                broj = redni_broj(n)
                if (broj and zadnji and zadnji["vrsta"] not in PRILOZI and zadnji.get("broj") == broj - 1
                        and "velika slova" in z and ocena >= 4 and re.match(r"^[ivx]+\.", n)):
                    naslovi.append({"vrsta": "drugi deo (naslov nije na spisku)", "strana": s["strana"], "red": i, "y": r["y"], "tekst": tekst,
                                    "znaci": sorted(z), "broj": broj})
    return naslovi


def pocetak_zakona(strane):
    """Tekst zakona počinje na strani gde stoji red „Član 1.“: od naslova sa rečju „zakon“ iznad njega na toj
    ili prethodnoj strani, a ako takvog nema, od vrha te strane."""
    for k, s in enumerate(strane):
        for i, r in enumerate(s["redovi"]):
            if r.get("necitko") or not CLAN_1.match(norm(" ".join(w["t"] for w in r["reci"]))):
                continue
            for s2, do in ([(s, i)] + ([(strane[k - 1], len(strane[k - 1]["redovi"]))] if k else [])):
                for j in range(do):
                    r2 = s2["redovi"][j]
                    n = norm(" ".join(w["t"] for w in r2["reci"]))
                    sl = [c for w in r2["reci"] for c in slova(w["t"])]
                    if not r2.get("necitko") and ZAKON.match(n) and sl and sum(c == c.upper() for c in sl) / len(sl) >= 0.9:
                        return {"vrsta": "tekst zakona", "strana": s2["strana"], "red": j, "y": r2["y"], "tekst": " ".join(w["t"] for w in r2["reci"]),
                                "znaci": ["naslov iznad reda „Član 1.“"]}
            return {"vrsta": "tekst zakona", "strana": s["strana"], "red": 0, "y": s["redovi"][0]["y"], "tekst": "(bez naslova, strana na kojoj je „Član 1.“)",
                    "znaci": ["red „Član 1.“"]}
    return None


PROPRATNO = re.compile(r"^(republika srbija|narodna skupstina|predsj?edniku narodne)\b")


def druga_verzija(strane, naslovi):
    """Isti predlog još jednom, drugim pismom (poslanički predlog skeniran na ćirilici pa na latinici, 9. 12. 2026):
    drugi red „Član 1.“ posle naslova obrazloženja. Počinje od propratnog pisma na prethodnoj strani ako ono stoji
    tamo (strana koja počinje sa „Republika Srbija“), inače od vrha strane sa drugim „Član 1.“."""
    prvo_obr = next((n for n in naslovi if n["vrsta"] == "naslov obrazloženja"), None)
    if not prvo_obr:
        return None
    for k, s in enumerate(strane):
        if s["strana"] <= prvo_obr["strana"]:
            continue
        for i, r in enumerate(s["redovi"]):
            if r.get("necitko") or not CLAN_1.match(norm(" ".join(w["t"] for w in r["reci"]))):
                continue
            # Pregled odredaba i analiza efekata citiraju članove („Član 1.“ zakona koji se menja): tu nije nova verzija.
            pre = [n for n in naslovi if (n["strana"], n["red"]) < (s["strana"], i)]
            if pre and pre[-1]["vrsta"] in ("pregled odredaba", "analiza efekata", "tekst zakona"):
                continue
            # Nova verzija ima svoj naslov zakona velikim slovima („PRIJEDLOG“, „ZAKON O …“) iznad reda „Član 1.“.
            iznad = [r2 for r2 in s["redovi"][max(0, i - 6):i] if not r2.get("necitko")]
            if not any(ZAKON.match(norm(" ".join(w["t"] for w in r2["reci"]))) and
                       all(c == c.upper() for w in r2["reci"] for c in slova(w["t"])) for r2 in iznad):
                continue
            pocetak = s
            if k and strane[k - 1]["strana"] > prvo_obr["strana"]:
                prvi_redovi = [norm(" ".join(w["t"] for w in r2["reci"])) for r2 in strane[k - 1]["redovi"][:8] if not r2.get("necitko")]
                if any(PROPRATNO.match(x) for x in prvi_redovi):
                    pocetak = strane[k - 1]
            return {"vrsta": "drugi dokument u istom PDF-u", "strana": pocetak["strana"], "red": 0, "y": pocetak["redovi"][0]["y"],
                    "tekst": "(isti predlog drugim pismom ili drugi predlog, od strane %d)" % pocetak["strana"], "znaci": ["drugi red „Član 1.“"]}
    return None


def tekst_tabele(t):
    return [" ".join(w["t"] for r in c["redovi"] for w in r["reci"]) for traka in t["trake"] for c in traka]


def mapa(dok, s_tekstom=False):
    """Delovi dokumenta; sa s_tekstom svaki deo nosi i ceo svoj tekst (polje „telo“), za prenos u sajt."""
    strane = dok["strane"]
    naslovi = nadji_naslove(strane)
    prvi = naslovi[0] if naslovi else None
    zakon = pocetak_zakona(strane)
    if zakon and (not prvi or (zakon["strana"], zakon["red"]) < (prvi["strana"], prvi["red"])):
        naslovi.insert(0, zakon)
    druga = druga_verzija(strane, naslovi)
    if druga:  # sve posle početka druge verzije istog predloga (drugim pismom) je jedan deo, bez svojih naslova
        naslovi = [n for n in naslovi if (n["strana"], n["red"]) < (druga["strana"], druga["red"])] + [druga]
    naslovi.sort(key=lambda n: (n["strana"], n["red"]))
    if not naslovi or (naslovi[0]["strana"], naslovi[0]["red"]) > (strane[0]["strana"], 0):
        naslovi.insert(0, {"vrsta": "propratni deo", "strana": strane[0]["strana"], "red": 0, "y": 0, "tekst": "(početak dokumenta)", "znaci": []})
    visine = {s["strana"]: s.get("visina", 842) for s in strane}
    delovi = []
    for k, n in enumerate(naslovi):
        sled = naslovi[k + 1] if k + 1 < len(naslovi) else None
        reci, tekst, necitkih, redova, zadnja = [], [], 0, 0, n["strana"]
        for s in strane:
            if s["strana"] < n["strana"] or (sled and s["strana"] > sled["strana"]):
                continue
            od = n["red"] if s["strana"] == n["strana"] else 0
            do = sled["red"] if sled and s["strana"] == sled["strana"] else len(s["redovi"])
            y_od = n["y"] if s["strana"] == n["strana"] else -1
            y_do = sled["y"] if sled and s["strana"] == sled["strana"] else 1e9
            for r in s["redovi"][od:do]:
                redova += 1
                if r.get("necitko"):
                    necitkih += 1
                    continue
                reci.extend(r["reci"])
                tekst.append(" ".join(w["t"] for w in r["reci"]))
                zadnja = s["strana"]
            for t in s.get("tabele", []):
                if y_od <= t["y"] < y_do:
                    tekst.extend(x for x in tekst_tabele(t) if x)
                    reci.extend(w for traka in t["trake"] for c in traka for r in c["redovi"] for w in r["reci"])
                    zadnja = s["strana"]
        ceo = "\n".join(tekst)
        telo = "\n".join(tekst[1:]) if n["vrsta"] not in ("propratni deo",) else ceo
        delovi.append({"vrsta": n["vrsta"], "naslov": n["tekst"], "znaci": n["znaci"], "strana": n["strana"], "strana_do": zadnja,
                       "y": n["y"], "visina_strane": visine[n["strana"]], "znakova": len(telo), "reci": len(reci),
                       "precrtano": round(udeo(reci, "x"), 3), "velika": round(sum(1 for w in reci if len(slova(w["t"])) >= 2 and w["t"].upper() == w["t"]) / max(1, len(reci)), 3),
                       "pod_navodnicima": round(udeo(reci, "n"), 3), "necitkih_redova": necitkih, "redova": redova,
                       "pocetak": re.sub(r"\s+", " ", telo)[:220], **({"telo": telo} if s_tekstom else {})})
    return {"pdf": dok["pdf"], "strana_ukupno": dok["strana_ukupno"], "procitano_strana": len(strane),
            "skeniranih": sum(1 for s in strane if s["vrsta"] == "skenirana"), "delovi": delovi}
