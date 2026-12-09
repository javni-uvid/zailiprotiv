"""Bills in procedure and the sittings convened.

Moved out of `site.build` (13 Nov 2026); it takes what it needs from the build as arguments.
"""
from __future__ import annotations

from zailiprotiv import jsonfile
from zailiprotiv.config import NEWEST
from zailiprotiv.site import (  # noqa: F401
    days_between, dt, json, kinds, load, slug
)


def render(*, common, current, env, items_by_conv, loaded, out, root, persons=None):
    # Bills in procedure (the current convocation): what waits now, what is no longer listed, and the sittings
    # convened whose votes are not out yet, with their agenda.
    from zailiprotiv import link as link_, procedure as procedure_
    index_path = root / current / "index.json"
    proc = procedure_.shown(root, current, NEWEST)
    # The newer convocation's bills are read and summarised in its own folder (its bills/ and summaries/), which the
    # build does not load while it has no law.
    newer = root / NEWEST
    bill_data = ({**loaded[current][2], **load(newer)[2]} if NEWEST not in loaded and (newer / "laws.json").exists()
                 else loaded[current][2])
    # With the newest convocation's, while its first law has not made it the current one (25 Nov 2026): its sittings
    # are the ones being convened, and the bills now listed are theirs.
    sittings_index = {**jsonfile.load(index_path, {"sittings": {}})["sittings"],
                      **jsonfile.load(root / NEWEST / "index.json", {"sittings": {}})["sittings"]}
    today = dt.date.today()
    coming = sorted(({"title": sv["title"], "url": u, "starts": sv.get("starts", ""), "agenda": sv["agenda"]}
                     for u, sv in sittings_index.items() if sv.get("agenda") and not sv.get("votes")
                     and (sv.get("starts") or "9999")[:10] >= (today - dt.timedelta(days=45)).isoformat()),
                    key=lambda x: x["starts"])
    on_agenda = {}
    for sv in coming:
        for item in sv["agenda"]:
            on_agenda.setdefault(link_.act_name(item), sv)
    by_bill_pdf = {it["law"].get("bill_pdf"): it for it in items_by_conv[current] if it["law"].get("bill_pdf")}
    waiting, gone = [], []
    for pdf, b in proc["bills"].items():
        row = {**b, "pdf": pdf, "who": procedure_.proposer_kind(b["proposer"]),
               "kind": kinds.KINDS.get(kinds.kind(b["title"]), ""), "kind_key": kinds.kind(b["title"]),
               "days": days_between(b["submitted"], today.isoformat()), "law": by_bill_pdf.get(pdf),
               "gist": ((bill_data.get(b.get("bill_file", ""), {}).get("summary") or {}).get("summary") or {}).get("ukratko", ""),
               "areas": b.get("areas") or [], "area_names": [kinds.AREAS[a] for a in b.get("areas") or [] if a in kinds.AREAS],
               "sitting": on_agenda.get(link_.act_name(b["title"]))}
        (waiting if b["last_seen"] == proc["fetched"] and not row["law"] else gone).append(row)
    # Every bill gets a page of its own (predlog/<name>.html): what is known of it while it waits. The name comes
    # from the title and, when two bills share one, the file's own name at the Assembly, so it does not move when
    # another bill arrives. A bill since passed keeps its address and sends the reader on to the law's page.
    from collections import Counter

    from zailiprotiv.dan_skupstine import bill_base, bill_slugs  # one rule, also for the live page's committees (1 Dec 2026)
    slugs = bill_slugs({row["pdf"]: row for row in waiting + gone})
    (out / "predlog").mkdir(exist_ok=True)
    page = env.get_template("bill.html")
    for row in waiting + gone:
        row["slug"] = slugs[row["pdf"]]
    bases = Counter(bill_base(row["title"]) for row in waiting + gone)
    shared = {row["slug"] for row in waiting + gone if bases[bill_base(row["title"])] > 1}  # one title, several bills
    for row in waiting + gone:
        row["summary"] = bill_data.get(row.get("bill_file", ""), {}).get("summary")
        row["ocr"] = bool(bill_data.get(row.get("bill_file", ""), {}).get("ocr"))
        if persons is not None:  # who proposed it and who represents the proposer (lica.py, 9 Dec 2026)
            from zailiprotiv import lica
            row["lica"] = {"proposers": [persons.card(p["name"], kind="mp") if p["kind"] == "mp" else p
                                         for p in lica.proposers(row["proposer"])],
                           "representatives": [persons.card(r["name"], post=r.get("post", "")) for r in
                                               bill_data.get(row.get("bill_file", ""), {}).get("representatives") or []
                                               if r["name"] != "svi članovi Vlade"]}
        if row in waiting:  # the picture shown when the bill's page is shared (card.dark, 9 Dec 2026)
            from zailiprotiv import card
            from zailiprotiv.months import day as day_
            from zailiprotiv.translit import latin as latin_
            kind = {"vlada": "Predlog Vlade", "poslanici": "Predlog poslanika"}.get(row["who"], "Predlog zakona")
            card.picture(out / "predlog" / f"{row['slug']}.png", kind + (f" · podnet {day_(row['submitted'])}" if row["submitted"] else ""),
                         latin_(row["title"]), latin_(row["gist"] or ""), None, row["days"] is not None and row["days"] <= 7,
                         tuple((p["name"], str(root / "photos" / p["photo"]) if p.get("photo") else "")
                               for p in (row.get("lica") or {}).get("proposers", []) if p.get("kind") == "mp"))
        (out / "predlog" / f"{row['slug']}.html").write_text(page.render(  # a title shared by several: with its day
            **common, b=row, waits=row in waiting, checked=proc["fetched"], root="../",
            shared=row["slug"] in shared), encoding="utf-8")
    # The counter accepts votes on the bills that wait, by the name "p.<bill>": added to the list the build wrote.
    allowed_path = out / "glasanje.json"
    if allowed_path.exists():
        allowed = json.loads(allowed_path.read_text(encoding="utf-8"))
        allowed["laws"].update({"p." + row["slug"]: [] for row in waiting})
        allowed_path.write_text(json.dumps(allowed, separators=(",", ":")), encoding="utf-8")
    waiting.sort(key=lambda r: (r["submitted"] or "", r["title"]), reverse=True)
    gone.sort(key=lambda r: (r["last_seen"], r["submitted"] or ""), reverse=True)
    who_label = {"vlada": "Vlada", "poslanici": "Poslanici", "drugi": "Drugi predlagači"}
    (out / "u-proceduri.html").write_text(env.get_template("procedure.html").render(
        **common, waiting=waiting, gone=gone[:200], coming=coming, checked=proc["fetched"], who_label=who_label,
        who_counts=[(k, who_label[k], sum(1 for r in waiting if r["who"] == k)) for k in who_label],
        oldest=min((r["submitted"] for r in waiting if r["submitted"]), default=None), root=""), encoding="utf-8")
    return coming, waiting, gone
