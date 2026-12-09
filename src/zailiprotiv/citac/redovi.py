"""Šta PyMuPDF vidi na strani, reč po reč: da li je reč podebljana, kurzivom, podvučena ili precrtana, i gde red stoji na strani.
Tabele se čitaju posebno: mreža ćelija se sastavlja iz nacrtanih linija, a reči se raspoređuju po ćelijama.
Tabela bez linija prepoznaje se po praznim uspravnim pojasevima između kolona.

Samo čita PDF. Upotreba: uv run --no-project --with pymupdf python -I redovi.py <pdf> <strana> [<strana> ...]   (ispisuje JSON)
"""

import pymupdf


def crte(page):
    """Tanke prave crte na strani: vodoravne kao (y, x0, x1) i uspravne kao (x, y0, y1). Precrtavanje, podvlačenje i
    ivice tabela se u PDF-u crtaju kao crte ili vrlo tanki pravougaonici; nisu svojstvo slova."""
    vod, usp = [], []
    for d in page.get_drawings():
        for it in d["items"]:
            if it[0] == "l":
                a, b = it[1], it[2]
                if abs(a.y - b.y) < 1 and abs(a.x - b.x) > 3:
                    vod.append((a.y, min(a.x, b.x), max(a.x, b.x)))
                elif abs(a.x - b.x) < 1 and abs(a.y - b.y) > 3:
                    usp.append((a.x, min(a.y, b.y), max(a.y, b.y)))
            elif it[0] == "re":
                r = it[1]
                if r.height < 2.5 and r.width > 3:
                    vod.append(((r.y0 + r.y1) / 2, r.x0, r.x1))
                elif r.width < 2.5 and r.height > 3:
                    usp.append(((r.x0 + r.x1) / 2, r.y0, r.y1))
    return vod, usp


def spoji_crte(crte_):
    """Crte na istom pravcu (do 1,5 tačke razlike) spajaju se u jednu, a njihovi delovi u neprekinute odsečke
    (prekid do 3 tačke se premošćuje: ivica tabele je u PDF-u isečena na komade, po jedan za svaku ćeliju)."""
    grupe = []
    for p, a, b in sorted(crte_):
        if grupe and p - grupe[-1][0] <= 1.5:
            grupe[-1][1].append((a, b))
        else:
            grupe.append([p, [(a, b)]])
    out = []
    for p, odsecci in grupe:
        spojeni = []
        for a, b in sorted(odsecci):
            if spojeni and a - spojeni[-1][1] <= 3:
                spojeni[-1][1] = max(spojeni[-1][1], b)
            else:
                spojeni.append([a, b])
        out.append((p, spojeni))
    return out


def pokriva(odsecci, a, b):
    """Koliki deo raspona od a do b pokrivaju odsečci."""
    return sum(max(0.0, min(d, b) - max(c, a)) for c, d in odsecci) / max(0.1, b - a)


def nadji_tabele(vod, usp):
    """Tabele kao mreža ćelija. Vodoravne ivice dele stranu na trake; u svakoj traci uspravne crte koje je prelaze
    daju granice ćelija, pa trake mogu imati različit broj kolona (zaglavlje od dve kolone iznad tabele od osam).
    Uzastopne trake čine jednu tabelu. Ćelija se spaja sa onom ispod sebe ako između njih nema vodoravne ivice."""
    vodoravne = [(y, o) for y, o in spoji_crte(vod) if sum(b - a for a, b in o) >= 30]
    uspravne = spoji_crte(usp)
    tabele, tekuca = [], None
    for (ya, vrh), (yb, ivica) in zip(vodoravne, vodoravne[1:]):
        xs = [x for x, o in uspravne if pokriva(o, ya, yb) >= 0.8] if yb - ya >= 4 else []
        if len(xs) < 2:
            tekuca = None
            continue
        # Tabela bez spoljnih uspravnih ivica (samo unutrašnje linije između kolona): krajnje kolone se pružaju
        # do krajeva vodoravnih ivica. Bez ovoga bi se videla samo srednja kolona, a ostale bi ostale običan tekst.
        levo, desno = min(a for a, _ in vrh + ivica), max(b for _, b in vrh + ivica)
        if pokriva(vrh, levo, xs[0]) >= 0.8 and pokriva(ivica, levo, xs[0]) >= 0.8 and xs[0] - levo > 15:
            xs = [levo] + xs
        if pokriva(vrh, xs[-1], desno) >= 0.8 and pokriva(ivica, xs[-1], desno) >= 0.8 and desno - xs[-1] > 15:
            xs = xs + [desno]
        traka = {"y0": ya, "y1": yb, "dno": ivica, "celije": [{"x0": a, "x1": b, "y0": ya, "y1": yb, "visina": 1, "komadi": []} for a, b in zip(xs, xs[1:])]}
        if tekuca is None:
            tekuca = {"trake": []}
            tabele.append(tekuca)
        tekuca["trake"].append(traka)
    for t in tabele:
        for i in range(len(t["trake"]) - 2, -1, -1):  # odozdo naviše, da se spajanje nadovezuje
            gore, dole = t["trake"][i], t["trake"][i + 1]
            for c in gore["celije"]:
                ispod = next((d for d in dole["celije"] if abs(d["x0"] - c["x0"]) <= 2 and abs(d["x1"] - c["x1"]) <= 2), None)
                if ispod and pokriva(gore["dno"], c["x0"], c["x1"]) < 0.5:
                    c["y1"], c["visina"] = ispod["y1"], c["visina"] + ispod["visina"]
                    dole["celije"].remove(ispod)
    return [t for t in tabele if sum(len(tr["celije"]) for tr in t["trake"]) >= 2]


def sirovi_redovi(komadi):
    """Komadi teksta koji stoje na istoj visini (preklapaju se bar polovinom visine) čine jedan red, sleva nadesno.
    Kod teksta poravnatog uz obe ivice PDF ume da vodi svaku reč kao poseban red, pa se ovde ponovo sastavljaju."""
    redovi = []
    for k in sorted(komadi, key=lambda k: (k["y0"], k["x0"])):
        z = redovi[-1] if redovi else None
        if z and min(z["y1"], k["y1"]) - max(z["y0"], k["y0"]) >= 0.5 * min(z["y1"] - z["y0"], k["y1"] - k["y0"]):
            z["reci"].append(k)
            z["y1"] = max(z["y1"], k["y1"])
        else:
            redovi.append({"y0": k["y0"], "y1": k["y1"], "reci": [k]})
    for r in redovi:
        r["reci"].sort(key=lambda w: w["x0"])
    return redovi


def za_izlaz(red, sirina=None):
    out = {"y": round(red["y0"]), "reci": [{"t": w["t"], "b": w["b"], "i": w["i"], "x": w["x"], "u": w["u"], "razmak": w["razmak"]} for w in red["reci"]]}
    if sirina is not None:
        out["levo"], out["desno"] = round(red["reci"][0]["x0"]), round(sirina - max(w["x1"] for w in red["reci"]))
    return out


def u_redove(komadi, sirina=None):
    return [za_izlaz(r, sirina) for r in sirovi_redovi(komadi)]


def praznine(redovi, dozvoljeno, najmanje):
    """Uspravni pojasevi u koje ne ulazi tekst: rasponi po širini (bar `najmanje` tačaka) koje dodiruje najviše
    `dozvoljeno` deo redova. Gledaju se samo pojasevi unutar teksta, ne margine."""
    if not redovi:
        return []
    levo, desno = int(min(r["reci"][0]["x0"] for r in redovi)), int(max(w["x1"] for r in redovi for w in r["reci"])) + 1
    zauzeto = [0] * (desno - levo + 1)
    for r in redovi:
        dodir = set()
        for w in r["reci"]:
            dodir.update(range(max(0, int(w["x0"]) - levo), min(len(zauzeto), int(w["x1"]) - levo + 1)))
        for i in dodir:
            zauzeto[i] += 1
    out, pocetak = [], None
    for i, z in enumerate(zauzeto + [len(redovi)]):
        if z <= dozvoljeno * len(redovi):
            pocetak = i if pocetak is None else pocetak
        else:
            if pocetak is not None and pocetak > 0 and i - pocetak >= najmanje:
                out.append((levo + pocetak, levo + i))
            pocetak = None
    return out


def tabele_bez_linija(redovi):
    """Tabela bez nacrtanih linija (budžet, spisak zajmova): kolone se vide samo po tome što je između njih prazan
    uspravan pojas kroz mnogo redova. Redovi običnog teksta (bez većeg razmaka među rečima, a široki bar 55% teksta
    na strani) dele stranu na odsečke. U svakom odsečku od bar četiri reda traže se pojasevi širine bar 6 tačaka u
    koje ulazi najviše 3% redova. Bar dva takva pojasa (tri kolone), uz bar polovinu redova sa dve popunjene ćelije,
    čine tabelu. Redovi koji se po visini delom preklapaju, a popunjavaju različite kolone, spajaju se u jedan red
    tabele (u budžetu opis stoji malo iznad šifre i iznosa). Ćelija prelomljena u više redova ostaje u više redova.
    Vraća (tabele, redovi koji ostaju običan tekst)."""
    if len(redovi) < 4:
        return [], redovi
    levo, desno = min(r["reci"][0]["x0"] for r in redovi), max(w["x1"] for r in redovi for w in r["reci"])

    def obican_tekst(r):
        reci = r["reci"]
        razmak = max([b["x0"] - a["x1"] for a, b in zip(reci, reci[1:])] or [0])
        return razmak < 10 and reci[-1]["x1"] - reci[0]["x0"] >= 0.55 * (desno - levo)

    tabele, ostaju, odsecak = [], [], []

    def zavrsi():
        if len(odsecak) >= 4:
            ivice = [(a + b) / 2 for a, b in praznine(odsecak, 0.03, 6)]

            def kolona(w):
                return sum(1 for m in ivice if (w["x0"] + w["x1"]) / 2 >= m)

            trake = []
            for r in odsecak:
                celije = {}
                for w in r["reci"]:
                    celije.setdefault(kolona(w), []).append(w)
                z = trake[-1] if trake else None
                if (z and min(z["y1"], r["y1"]) - max(z["y0"], r["y0"]) >= 0.2 * min(z["y1"] - z["y0"], r["y1"] - r["y0"])
                        and not set(z["celije"]) & set(celije)):
                    z["celije"].update(celije)
                    z["y1"] = max(z["y1"], r["y1"])
                else:
                    trake.append({"y0": r["y0"], "y1": r["y1"], "celije": celije})
            if len(ivice) >= 2 and sum(1 for t in trake if len(t["celije"]) >= 2) >= len(trake) / 2:
                tabele.append({"y": round(odsecak[0]["y0"]), "kolona": len(ivice) + 1, "bez_linija": True,
                               "trake": [[{"od": k, "do": k + 1, "visina": 1,
                                           "redovi": [za_izlaz({"y0": t["y0"], "reci": t["celije"][k]})] if k in t["celije"] else []}
                                          for k in range(len(ivice) + 1)] for t in trake]})
                odsecak.clear()
                return
        ostaju.extend(odsecak)
        odsecak.clear()

    for r in redovi:
        if obican_tekst(r):
            zavrsi()
            ostaju.append(r)
        else:
            odsecak.append(r)
    zavrsi()
    return tabele, sorted(ostaju, key=lambda r: r["y0"])


def strana(doc, n):
    page = doc[n - 1]
    sirina = page.rect.width
    vod, usp = crte(page)
    tabele = nadji_tabele(vod, usp)
    celije = [c for t in tabele for tr in t["trake"] for c in tr["celije"]]
    ivice = [y for t in tabele for tr in t["trake"] for y in (tr["y0"], tr["y1"])]
    crte_teksta = [(y, a, b) for y, a, b in vod if not any(abs(y - i) <= 1.5 for i in ivice)]
    slobodni = []
    for blok in page.get_text("rawdict")["blocks"]:
        for red in blok.get("lines", []):
            x0, y0, x1, y1 = red["bbox"]
            reci, tek = [], None
            for span in red["spans"]:
                podebljan = bool(span["flags"] & 16) or "Bold" in span["font"]
                kurziv = bool(span["flags"] & 2) or "Italic" in span["font"] or "Oblique" in span["font"]
                for ch in span["chars"]:
                    if ch["c"].isspace():
                        if tek:
                            tek["razmak"] = True
                            reci.append(tek)
                            tek = None
                        continue
                    if tek and (tek["b"], tek["i"]) != (podebljan, kurziv):  # reč čiji je samo deo podebljan ili kurzivom: dva komada bez razmaka
                        reci.append(tek)
                        tek = None
                    if not tek:
                        tek = {"t": "", "b": podebljan, "i": kurziv, "x0": ch["bbox"][0], "x1": ch["bbox"][2], "y0": y0, "y1": y1, "razmak": False,
                               "osnova": ch["origin"][1], "velicina": span["size"]}
                    tek["t"] += ch["c"]
                    tek["x1"] = ch["bbox"][2]
            if tek:
                reci.append(tek)
            if not reci:
                continue
            reci[-1]["razmak"] = True
            for r in reci:
                # Položaj crte se meri od linije na kojoj slova stoje. Precrtavanje ide kroz sredinu malih slova
                # (15% do 50% veličine slova iznad te linije), a podvlačenje malo ispod nje. Ivice tabela se ne broje.
                def pokriveno(od, do):
                    return sum(max(0.0, min(b, r["x1"]) - max(a, r["x0"])) for y, a, b in crte_teksta
                               if r["osnova"] + od * r["velicina"] < y < r["osnova"] + do * r["velicina"]) >= 0.5 * max(0.1, r["x1"] - r["x0"])
                r["x"], r["u"] = pokriveno(-0.5, -0.15), pokriveno(0.0, 0.3)
                sx, sy = (r["x0"] + r["x1"]) / 2, (y0 + y1) / 2
                celija = next((c for c in celije if c["x0"] <= sx <= c["x1"] and c["y0"] <= sy <= c["y1"]), None)
                (celija["komadi"] if celija else slobodni).append(r)
    izlaz_tabele = []
    for t in tabele:
        granice = []  # sve uspravne granice u tabeli, da se zna preko koliko kolona se ćelija prostire
        for x in sorted(x for tr in t["trake"] for c in tr["celije"] for x in (c["x0"], c["x1"])):
            if not granice or x - granice[-1] > 2:
                granice.append(x)
        trake = []
        for tr in t["trake"]:
            trake.append([{"od": min(range(len(granice)), key=lambda i: abs(granice[i] - c["x0"])),
                           "do": min(range(len(granice)), key=lambda i: abs(granice[i] - c["x1"])),
                           "visina": c["visina"], "redovi": u_redove(c["komadi"])} for c in tr["celije"]])
        izlaz_tabele.append({"y": round(t["trake"][0]["y0"]), "kolona": len(granice) - 1, "trake": trake})
    bez_linija, obicni = tabele_bez_linija(sirovi_redovi(slobodni))
    return {"strana": n, "sirina": round(sirina), "redovi": [za_izlaz(r, sirina) for r in obicni], "tabele": izlaz_tabele + bez_linija}
