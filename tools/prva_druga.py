"""How long each working body of a convocation waited from its first sitting to its second (2 Dec 2026, the
maintainer: "koliko dugo u proseku se ceka od prve konstituivne sednice do druge sednice, istorijski gledano? … obradi
ranije sazive"). From `data/<N>/odbori.json` only, by the Assembly's titles: a sitting is a body's first or second
when its title's number is that word or figure, whole ("Прва", "Prva", "1."; "Друга", "Другa" with a Latin "a", "2."),
and the body is the rest of the title after "седница" ("Одбора за финансије …"), in Latin, letter case, spaces,
dashes and commas aside. A joint sitting of several bodies ("Прва заједничка седница …") is no body's own. Nothing on the site reads
this; it prints what a report takes.

    uv run python tools/prva_druga.py 11 12 13 14 15 [--json]
"""

from __future__ import annotations

import json
import re
import statistics
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from zailiprotiv.translit import latin  # noqa: E402

FIRST = {"prva", "1."}
SECOND = {"druga", "2."}


def body(title: str) -> str:
    """The body a sitting's title names, in Latin and lower case: "odbora za finansije, …"; "" when it names none."""
    t = " ".join(re.sub(r"[–—,-]", " ", latin(title)).split()).lower()  # dashes and commas written in many ways
    m = re.search(r"\bsednic[aei]\s+(.+)$", t)
    return m.group(1).strip(" .") if m else ""


def kind(name: str) -> str:
    for word, k in (("pododbor", "pododbor"), ("anketn", "anketni odbor"), ("radne grupe", "radna grupa"),
                    ("komisij", "komisija"), ("odbor", "odbor")):
        if name.startswith(word) or name.split(" ")[0].startswith(word):
            return k
    return "drugo"


def which(number: str) -> str:
    n = " ".join(latin(number).lower().split())
    return "first" if n in FIRST else "second" if n in SECOND else ""


def pairs(sittings: dict) -> dict[str, dict]:
    """{body: {"first": [(day, id)], "second": [...], "all": count}} for every body a title names."""
    out: dict[str, dict] = {}
    for sid, s in sittings.items():
        name = body(s.get("title", ""))
        if not name:
            continue
        row = out.setdefault(name, {"first": [], "second": [], "all": 0, "kind": kind(name)})
        row["all"] += 1
        w = which(s.get("number", ""))
        if w and s.get("day"):
            row[w].append((s["day"], sid))
    return out


def gaps(sittings: dict) -> tuple[list[dict], list[dict]]:
    """The bodies with both a first and a second sitting, with the days between, and those without, with why."""
    done, open_ = [], []
    for name, row in sorted(pairs(sittings).items()):
        f, s = sorted(row["first"]), sorted(row["second"])
        if f and s:
            days = (date.fromisoformat(s[0][0]) - date.fromisoformat(f[0][0])).days
            done.append({"body": name, "kind": row["kind"], "first": f[0][0], "first_id": f[0][1], "second": s[0][0],
                         "second_id": s[0][1], "days": days, "firsts": len(f), "seconds": len(s)})
        else:
            why = ("no first and no second by title" if not f and not s else
                   "no second by title" if f else "no first by title")
            open_.append({"body": name, "kind": row["kind"], "why": why, "sittings": row["all"],
                          "first": f[0][0] if f else "", "second": s[0][0] if s else ""})
    return done, open_


def summary(done: list[dict]) -> dict:
    d = [r["days"] for r in done]
    if not d:
        return {"n": 0}
    return {"n": len(d), "mean": round(statistics.mean(d), 1), "median": statistics.median(d), "min": min(d), "max": max(d)}


def main(argv: list[str]) -> int:
    as_json = "--json" in argv
    convs = [a for a in argv if a.isdigit()]
    report = {}
    for conv in convs:
        path = ROOT / "data" / conv / "odbori.json"
        sittings = (json.loads(path.read_text(encoding="utf-8")).get("sittings") or {}) if path.exists() else {}
        done, open_ = gaps(sittings)
        committees = [r for r in done if r["kind"] == "odbor"]
        report[conv] = {"sittings": len(sittings), "odbori": summary(committees), "all_bodies": summary(done),
                        "done": done, "open": open_}
    if as_json:
        print(json.dumps(report, ensure_ascii=False, indent=1))
        return 0
    for conv, r in report.items():
        print(f"== {conv}: {r['sittings']} sittings; committees {r['odbori']}; all bodies {r['all_bodies']}")
        for x in r["done"]:
            print(f"  {x['days']:>4}  {x['first']} → {x['second']}  [{x['kind']}] {x['body']}")
        for x in r["open"]:
            print(f"     -  {x['why']} ({x['sittings']} sittings, first {x['first'] or '-'})  [{x['kind']}] {x['body']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
