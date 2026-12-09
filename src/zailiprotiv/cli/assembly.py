"""Reading the Assembly's site: sittings, roll calls, laws, bills, members, offices, photos, the Rules, the notes of
debates."""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import subprocess
import tempfile
import time
import urllib.parse
from pathlib import Path

from zailiprotiv import bills, jsonfile, kinds, laws, link, rollcall, skupstina, transcripts
from zailiprotiv.config import CONVOCATIONS, CURRENT
from zailiprotiv.translit import latin

from zailiprotiv.cli import common
from zailiprotiv.cli.common import _shrunk, _waiting, all_votes, file_name, sitting_id


def index(args) -> int:
    """The current convocation's sittings and the roll-call PDF of each agenda item, into data/index.json."""
    found, later = skupstina.index(convocation=common.CONVOCATION)
    store = {
        "fetched": dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat(),
        "sittings": {
            s.url: {"listed": i, "title": s.title, "votes": [[v.item, v.pdf] for v in s.votes],
                    "agenda": s.agenda, "starts": s.starts, **({"continues": s.continues} if s.continues else {})}
            for i, s in enumerate(found)
        },
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    total = sum(len(s.votes) for s in found)
    known = jsonfile.load(out, {}).get("sittings") or {}
    if _shrunk(out, "sittings", sum(1 for s in found if s.votes), lambda v: bool(v.get("votes"))):
        return 0
    jsonfile.save(out, store, "sittings")
    print(f"sittings: {len(found)}, roll calls: {total}")
    if getattr(args, "tell", ""):  # the votes workflow opens an issue of each file
        for i, (head, body) in enumerate(skupstina.news_of(known, store["sittings"])):
            Path(args.tell).mkdir(parents=True, exist_ok=True)
            (Path(args.tell) / f"{i}.txt").write_text(head + "\n" + body, encoding="utf-8", newline="\n")
            print(f"convened, new or changed: {head}")
    for title in later:  # the votes workflow opens an issue on this line
        print(f"::notice::A later convocation's sitting is listed: {title}")
    for s in found:
        print(f"  {len(s.votes):4}  {s.title[:100]}")
    # No roll call at all in the current convocation is a sign the page changed; a newer one may have none yet.
    if found and not total and common.CONVOCATION == CURRENT:
        print("no roll calls found: has the sittings' page layout changed?")
        return 1
    return 0


def adopted(args) -> int:
    """The laws the current convocation passed, from the Assembly's page of adopted laws, into data/laws.json."""
    source = CONVOCATIONS[common.CONVOCATION]["laws"]
    found = laws.parse(skupstina.fetch(source).decode("utf-8", "replace"), source)
    listed = len(found)
    found = [law for law in found if skupstina.within(law.passed or "", CONVOCATIONS[common.CONVOCATION])]  # the page may hold two
    store = {"fetched": dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat(), "source": source,
             "convocation": common.CONVOCATION,
             "laws": {law.pdf: law.as_dict() for law in found}}
    if _shrunk(Path(args.out), "laws", len(found)):
        return 0
    if Path(args.out).exists():
        laws.carry(json.loads(Path(args.out).read_text(encoding="utf-8")).get("laws") or {}, store["laws"])
    jsonfile.save(Path(args.out), store, "laws")
    print(f"laws: {len(found)} (of {listed} on the page), international treaties: {sum(l.treaty for l in found)}, "
          f"without a bill: {sum(not l.bill_pdf for l in found)}")
    # A page that lists nothing is broken, but for a convocation newer than the current one (config.CURRENT): the page
    # is empty until its first law, as it was from 17 Nov 2026.
    return 0 if found or listed or int(common.CONVOCATION) > int(CURRENT) else 1


def linked(args) -> int:
    """Each law's kind, roll calls and final vote, into data/laws.json."""
    path = Path(args.laws)
    store = json.loads(path.read_text(encoding="utf-8"))
    votes = all_votes(Path(args.votes))
    found = link.link(store["laws"], votes)
    # Links made by hand where the Assembly's PDF names the act otherwise (a wrong year, a typo, another word):
    # data/<N>/links.json, {law title: {"vote": vote key, "why": "…"}}, each checked to be a vote of that day.
    manual_path = path.parent / "links.json"
    manual = jsonfile.load(manual_path, {})
    for key, law in store["laws"].items():
        law["kind"] = kinds.kind(law["title"], law.get("treaty", False))
        law.update(found[key])
        m = manual.get(law["title"])
        if m and not law["final_vote"]:
            vote = votes.get(m["vote"])
            if not vote or vote["when"][:10] != law.get("passed"):
                print(f"  manual link refused (no such vote that day): {law['title'][:90]}")
                continue
            law.update(final_vote=m["vote"], matched="manual", votes=sorted(set(law.get("votes", [])) | {m["vote"]}))
    jsonfile.save(path, store, "laws")
    n = len(store["laws"])
    final = sum(1 for law in store["laws"].values() if law["final_vote"])
    print(f"laws: {n}, with their final vote: {final}, with some vote: "
          f"{sum(1 for law in store['laws'].values() if law['votes'])}; roll calls read: {len(votes)}")
    for law in store["laws"].values():
        if not law["final_vote"]:
            print(f"  no final vote: {law['passed']}  {law['title'][:110]}")
    return 0


def memoranda(args) -> int:
    """Each adopted law's bill, read once: its memorandum's sections and constitutional basis, into
    data/bills/<file>.json, and the law's area(s) into data/laws.json."""
    path = Path(args.laws)
    store = json.loads(path.read_text(encoding="utf-8"))
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    read = failed = 0
    proc_path, proc, waiting = _waiting(path)
    for law in list(store["laws"].values()) + waiting:
        url = law.get("bill_pdf")
        if not url:
            continue
        target = out_dir / (file_name(url).removesuffix(".pdf") + ".json")
        stale = False
        if target.exists() and not args.again:
            old = json.loads(target.read_text(encoding="utf-8"))
            # read again by a newer reader: a bill with no section found, or with nothing but its basis; and a scan
            # read as "reasons" alone, which reader 5 may part into its sections (9 Dec 2026)
            found = set(old.get("sections") or {})
            stale = old.get("reader", 1) < bills.READER and (found <= {"basis"} or (found == {"reasons"} and old.get("ocr")))
        if not target.exists() or args.again or stale:
            if args.limit and read >= args.limit:
                continue
            try:
                body = skupstina.fetch(url)
            except skupstina.FetchError as e:
                failed += 1
                print(f"  failed {urllib.parse.unquote(url)}: {e}")
                continue
            # closed before pdftotext opens it (Windows won't share an open file), removed when the block ends
            with tempfile.NamedTemporaryFile(suffix=".pdf", delete_on_close=False) as f:
                f.write(body)
                f.close()
                try:
                    memo = bills.read(f.name)
                except subprocess.CalledProcessError:  # a file pdftotext can't open: the law goes without its bill
                    failed += 1
                    print(f"  unreadable {urllib.parse.unquote(url)}")
                    continue
            target.write_text(json.dumps({"bill": url, "sha256": hashlib.sha256(body).hexdigest(),
                                          "reader": bills.READER, **memo.as_dict()},
                                         ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
            read += 1
        memo = json.loads(target.read_text(encoding="utf-8"))
        if "representatives" not in memo and law in waiting and not (args.limit and read >= args.limit):
            # who represents the proposer, for a bill waiting read before the reader kept it (9 Dec 2026): the
            # covering letter on the first pages, no OCR
            try:
                body = skupstina.fetch(url)
                with tempfile.NamedTemporaryFile(suffix=".pdf", delete_on_close=False) as f:
                    f.write(body)
                    f.close()
                    memo["representatives"] = bills.cover_of(f.name)
                target.write_text(json.dumps(memo, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
            except (skupstina.FetchError, subprocess.CalledProcessError) as e:
                print(f"  no covering letter for {urllib.parse.unquote(url)}: {e}")
        again_read = bills.articles(memo.get("sections", {}).get("basis", ""))  # rules may have changed
        if again_read != memo.get("articles"):
            memo["articles"] = again_read
            target.write_text(json.dumps(memo, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        law["bill_file"] = target.name
        law["constitution"] = memo["articles"]
        law["areas"] = kinds.areas(memo["articles"])
    jsonfile.save(path, store, "laws")
    if waiting:
        for b in waiting:
            b.pop("bill_pdf", None)
        jsonfile.save(proc_path, proc, "bills")
    all_laws = store["laws"].values()
    no_memo = [l for l in all_laws if l.get("bill_file") and not l.get("constitution")]
    print(f"bills read now: {read}, failed: {failed}; laws with an area: {sum(1 for l in all_laws if l.get('areas'))}, "
          f"treaties (Art. 99): {sum(1 for l in all_laws if any(a['article'] == 99 for a in l.get('constitution', [])))}, "
          f"no constitutional basis found: {len(no_memo)}")
    for l in no_memo[:30]:
        print(f"  no basis: {l['title'][:110]}")
    return 0


def in_procedure(args) -> int:
    """The bills waiting in the Assembly now, from its page "Zakoni u proceduri", into data/<N>/procedure.json, which
    also remembers the bills no longer listed and when each was first and last seen."""
    from zailiprotiv import procedure
    found = procedure.parse(skupstina.fetch(procedure.PAGE).decode("utf-8", "replace"))
    out = Path(args.out)
    store = jsonfile.load(out, {})
    today = dt.datetime.now(dt.timezone.utc).date().isoformat()
    before = {k for k, b in (store.get("bills") or {}).items() if b["last_seen"] == store.get("fetched")}
    store = procedure.merge(store, found, today)
    now = {b.pdf for b in found}
    jsonfile.save(out, store, "bills")
    print(f"bills in procedure: {len(found)}, new: {len(now - before)}, no longer listed: {len(before - now)}")
    return 0


def votes(args) -> int:
    """Read every roll call in data/index.json not read yet, into data/votes/<sitting>.json."""
    index = json.loads(Path(args.index).read_text(encoding="utf-8"))
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    read = failed = 0
    problems: list[str] = []
    for url, sitting in sorted(index["sittings"].items(), key=lambda kv: kv[1]["listed"]):
        if not sitting["votes"]:
            continue
        path = out_dir / f"{sitting_id(url)}.json"
        store = jsonfile.load(path, {})
        store.update({"sitting": url, "title": sitting["title"]})
        store.setdefault("pdfs", {})
        store.setdefault("votes", {})
        changed = False
        for item, pdf in sitting["votes"]:
            again = args.again or (args.reread and args.reread in urllib.parse.unquote(pdf))
            if pdf in store["pdfs"] and not again:
                continue
            if args.limit and read >= args.limit:
                break
            try:
                body = skupstina.fetch(pdf)
            except skupstina.FetchError as e:
                failed += 1
                print(f"  failed {urllib.parse.unquote(pdf)}: {e}")
                continue
            with tempfile.NamedTemporaryFile(suffix=".pdf", delete_on_close=False) as f:  # closed first, as above
                f.write(body)
                f.close()
                found = rollcall.read(f.name)
            for key in [k for k in store["votes"] if k.split("#")[0] == pdf]:
                del store["votes"][key]
            # A sitting listed without a day can be another convocation's (the Eleventh's first, on the Tenth's
            # page, 17 Nov 2026): a roll call outside the convocation's dates is not its own.
            if any(not skupstina.within(v.when or "", CONVOCATIONS[common.CONVOCATION]) for v in found):
                print(f"  another convocation's (by its day): {urllib.parse.unquote(pdf)}")
                found = [v for v in found if skupstina.within(v.when or "", CONVOCATIONS[common.CONVOCATION])]
            for i, v in enumerate(found):
                store["votes"][f"{pdf}#{i}"] = {
                    "when": v.when, "item": v.item, "kind": v.kind, "session": v.session,
                    "listed_as": item, "counts": v.count(), "problems": v.problems,
                    "rows": [[r.number, r.name, r.vote, r.club] for r in v.rows],
                }
                problems += [f"{urllib.parse.unquote(pdf)} #{i}: {p}" for p in v.problems]
            if not found:
                problems.append(f"{urllib.parse.unquote(pdf)}: no vote read")
            store["pdfs"][pdf] = hashlib.sha256(body).hexdigest()
            read += 1
            changed = True
        if changed and (store["votes"] or path.exists()):
            jsonfile.save(path, store, "votes")
    total = sum(len(json.loads(p.read_text(encoding="utf-8"))["votes"]) for p in out_dir.glob("*.json"))
    print(f"PDFs read now: {read}, failed: {failed}; votes in the archive: {total}")
    for p in problems[:50]:
        print(f"  problem: {p}")
    return 1 if failed and not read else 0


def unread(args) -> int:
    """The roll calls the sittings' index lists and no file of votes has: one line each, nothing when all are read. A
    reading that a run skipped shows here (17-25 Nov 2026: the Fifteenth's, in silence)."""
    have: set[str] = set()
    for path in sorted((common.DATA / "votes").glob("*.json")):
        have |= set(jsonfile.load(path)["pdfs"])
    for sitting in jsonfile.load(common.DATA / "index.json", {}).get("sittings", {}).values():
        for item, pdf in sitting["votes"]:
            if pdf not in have:
                print(f"- saziv {common.CONVOCATION}: {latin(item)} ({urllib.parse.quote(urllib.parse.unquote(pdf), safe=':/')})")
    return 0


def download(args) -> int:
    """Save each URL into a folder, named by file_name: to add real roll calls to the tests."""
    to = Path(args.to)
    to.mkdir(parents=True, exist_ok=True)
    for url in args.urls:
        body = skupstina.fetch(url)
        (to / file_name(url)).write_bytes(body)
        print(f"{len(body):9,}  {file_name(url)}")
    return 0


def notes_of_debate(args) -> int:
    """The stenographic notes of the sittings where the laws with the most votes against (or the ones named) had
    their final vote, into data/<N>/transcripts/<sitting>.json: the agenda, every speech with the part of the debate
    it was given in, and the amendments announced. A sitting already read is skipped unless --again, or --more and its
    page links notes of a day the record lacks (the Assembly adds a sitting's days as they are ready)."""
    import hashlib
    from zailiprotiv.site import against_share
    store = json.loads(Path(args.laws).read_text(encoding="utf-8"))
    votes_ = all_votes(Path(args.votes))
    finals = [(law, votes_[law["final_vote"]]) for law in store["laws"].values()
              if law.get("final_vote") in votes_]
    if args.law:
        chosen = [(l, v) for l, v in finals if l.get("bill_file") in args.law or l["title"] in args.law]
    else:
        chosen = sorted((x for x in finals if x[1]["counts"]["protiv"]),
                        key=lambda x: (against_share(x[1]["counts"]), x[1]["counts"]["protiv"]), reverse=True)
        chosen = chosen[:args.top]
    sittings = sorted({v["sitting"] for _, v in chosen})
    if args.all:  # every sitting of the convocation the index knows, not only those of the contested laws
        sittings = sorted(json.loads(Path(args.index).read_text(encoding="utf-8"))["sittings"])
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    until = time.time() + args.minutes * 60 if args.minutes else None
    read = failed = 0
    for url in sittings:
        path = out / f"{sitting_id(url)}.json"
        if path.exists() and not args.again and not getattr(args, "more", False):
            continue
        if until and time.time() > until:  # the rest next run: what was read is kept
            print(f"time is up; {sum(1 for u in sittings if not (out / (sitting_id(u) + '.json')).exists())} sittings left for the next run")
            break
        try:
            page = skupstina.fetch(url).decode("utf-8", "replace")
            listed = transcripts.days(page, url)
            if path.exists() and not args.again:  # --more: only when a day's notes are new
                had = {d["url"] for d in json.loads(path.read_text(encoding="utf-8")).get("days", [])}
                if {d["url"] for d in listed} <= had:
                    continue
            if not listed:
                print(f"{url}: no stenographic notes linked")
                if args.all:  # written down as read and empty, so the next run does not ask again
                    jsonfile.save(path, {"sitting": url, "days": [], "agenda": {}, "amendments": [], "speeches": {}},
                                  "speeches")
                continue
            days, meta = [], []
            for d in sorted(listed, key=lambda d: d["day"]):
                body = skupstina.fetch(d["url"])
                try:
                    paras = transcripts.paragraphs(body)
                except transcripts.Unreadable as e:  # the day is left out, and the log says why
                    print(f"  {d['url']}: {e}")
                    paras = []
                days.append(paras)
                meta.append({**d, **transcripts.heading(paras), "sha256": hashlib.sha256(body).hexdigest()})
            found = transcripts.debate(days)
        except Exception as e:  # one sitting that cannot be fetched or read does not stop the others
            if not args.all:
                raise
            failed += 1
            print(f"{url}: not read ({type(e).__name__}: {e})")
            continue
        record = {"sitting": url, "days": meta, "agenda": {str(k): v for k, v in found["agenda"].items()},
                  "amendments": found["amendments"],
                  "speeches": transcripts.mended({f"{i:05d}": s for i, s in enumerate(found["speeches"])})}
        jsonfile.save(path, record, "speeches")
        read += 1
        print(f"{path}: {len(meta)} days, {len(found['speeches'])} speeches, {len(found['amendments'])} amendments", flush=True)
    if args.all:
        print(f"transcripts: {read} sittings read, {failed} not read")
    return 0


def members_cmd(args) -> int:
    """The sitting MPs from the Assembly's list → data/<N>/members.json (members.py), for the newest convocation
    before its first roll call. A page with far fewer MPs than the file keeps the file."""
    from zailiprotiv import members
    from zailiprotiv.config import NEWEST
    conv = NEWEST
    page = skupstina.fetch(members.URL).decode("utf-8", "replace")
    found = members.read(page)
    by_group = {}
    for value, label in members.groups(page):  # each group's MPs: the page filtered by it (members.py)
        by_group[label] = members.read(skupstina.fetch(members.group_url(value)).decode("utf-8", "replace"))
        print(f"  {label}: {len(by_group[label])}")
    found = members.with_groups(found, by_group)
    path = common.ROOT / conv / "members.json"
    old = jsonfile.load(path, {"members": []})["members"]
    if len(found) < 200 or jsonfile.shrank(len(found), len(old)):
        print(f"members: {len(found)} read, {len(old)} kept; the file stays")
        return 0 if old else 1
    # Each MP's occupation, from the MP's own page at the Assembly: read once, then kept (members.py).
    had = {(m["name"], m["year"]): m["occupation"] for m in old if "occupation" in m}
    links, read_now = members.pages(page), 0
    for m in found:
        if (m["name"], m["year"]) in had:
            m["occupation"] = had[(m["name"], m["year"])]
        elif m["name"] in links:
            try:
                m["occupation"] = members.occupation(skupstina.fetch(links[m["name"]]).decode("utf-8", "replace"))
                read_now += 1
            except skupstina.FetchError as e:  # tried again at the next run
                print(f"  {m['name']}: {e}")
    print(f"members: occupations read now: {read_now}, known: {sum('occupation' in m for m in found)}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(members.dumps(dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat(), found),
                    encoding="utf-8")
    print(f"members: {len(found)} MPs of convocation {conv}")
    return 0


def _government(get) -> None:
    """The newest convocation's decisions electing or dismissing the Government's members (vlada.py), those not in
    data/vlada.json yet; one that can't be read is named and left for the next reading."""
    from zailiprotiv import bills, vlada
    from zailiprotiv.config import NEWEST
    path = common.ROOT / "vlada.json"
    old = jsonfile.load(path, {}).get("decisions", [])
    have = {d["url"] for d in old}
    new = []
    for title, url in vlada.decisions(get(vlada.LISTS[NEWEST])) if NEWEST in vlada.LISTS else []:
        url = url.replace(" ", "%20")
        if url in have:
            continue
        try:
            with tempfile.TemporaryDirectory() as tmp:
                pdf = os.path.join(tmp, "odluka.pdf")
                with open(pdf, "wb") as f:
                    f.write(skupstina.fetch(url))
                got = vlada.parse(bills.text_of(pdf))
        except Exception as exc:  # a scan, or a wording not met before: for a person to look at
            print(f"vlada: not read: {title} ({url}): {exc}")
            continue
        if got:
            new.append({**got, "title": title, "url": url})
        else:
            print(f"vlada: not read: {title} ({url})")
    if new:
        path.write_text(vlada.dumps(vlada.merge(old, new)), encoding="utf-8")
    print(f"vlada: {len(new)} new decisions, {len(old) + len(new)} in all")


def offices_cmd(args) -> int:
    """Who holds which office in the newest convocation (the Speaker, the deputy Speakers, the groups' chairs, the
    committees, the delegations) → data/<N>/offices.json, and the Assembly's news → data/vesti.json (offices.py). The
    committees' and delegations' own pages are read when their lists changed (a body, or its number of members), when
    a relevant news item is new, or once a week (once a day while a body's page gives fewer members than listed); an earlier
    convocation's (offices.ARCHIVE) once. With --unread, only what the kept file shows was not read: nothing is asked."""
    from zailiprotiv import offices
    from zailiprotiv.config import NEWEST
    now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
    if args.unread:
        for line in offices.unread(jsonfile.load(common.ROOT / NEWEST / "offices.json", {}), now):
            print(line)
        return 0
    today = now.date().isoformat()

    def get(url):
        return skupstina.fetch(url).decode("utf-8", "replace")

    news_path = common.ROOT / "vesti.json"
    old_news = jsonfile.load(news_path, {"items": []})["items"]
    found_news = offices.news(get(offices.NEWS))
    items, fresh = offices.merge_news(old_news, found_news, today)
    if found_news:
        news_path.write_text(offices.dumps_news(now.isoformat(), items), encoding="utf-8")
    print(f"news: {len(found_news)} listed, {len(items) - len(old_news)} new, {len(fresh)} relevant new")
    for x in fresh:
        print(f"  relevant: {x['title']} ({x['url']})")
    if fresh and os.environ.get("GITHUB_STEP_SUMMARY"):  # on the run's page, for whoever looks at it
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write("### Nove vesti Skupštine o izboru i funkcijama\n\n"
                    + "".join(f"- [{x['title']}]({x['url']})\n" for x in fresh) + "\n")

    def read_parts(bodies):
        return [(t, url, offices.members(get(url))) for t, url in bodies]  # named as the list names it

    def read_lists(lists):
        """Each list's bodies, and every body listed with the number of members the list gives (0: none given)."""
        bodies, said = {}, {}
        for k, u in lists.items():
            page = get(u)
            bodies[k], many = offices.parts(page, u), offices.numbers(page, u)
            said.update({url: many.get(url, 0) for _, url in bodies[k]})
        return bodies, said

    def fewer(parts, said):
        """The bodies whose pages gave fewer members than listed, with how many; each difference said in the log."""
        out = {}
        for rows in parts.values():
            for t, url, got in rows:
                n = sum(m["role"] != "заменик члана" for m in got)  # the committees' lists count no deputies
                if n != said[url]:
                    print(f"  {t}: {n} read, {said[url]} listed ({url})")
                if n < said[url]:
                    out[url] = said[url] - n
        return out

    # An earlier convocation's archive doesn't change: read once, one a run. Its file has "listed" since 25 Nov 2026;
    # one without was read by the reader that passed over some rows. Rows are only added: were one to be lost, the
    # file keeps its own, says which, and no other archive is read until that is looked at.
    files = {c: common.ROOT / c / "offices.json" for c in offices.ARCHIVE if (common.ROOT / c).exists()}
    archives = {c: jsonfile.load(p, {"offices": []}) for c, p in files.items()}
    todo = [] if any(a.get("lost") for a in archives.values()) else [c for c, a in archives.items() if "listed" not in a]
    for conv in todo[:1]:
        bodies, said = read_lists(offices.ARCHIVE[conv])
        parts = {k: read_parts(bodies[k]) for k in bodies}
        missed = fewer(parts, said)
        found = [{**o, "since": ""} for o in offices.offices_of(speaker=None, vice=[], chairs=[], committees=parts["committees"],
                                                                delegations=parts["delegations"], sources={})]
        before = [o for o in archives[conv]["offices"] if not o.get("dated")]
        added, lost = offices.compare(before, found)
        if found or before:
            rows = [o for o in archives[conv]["offices"] if o.get("dated")] + (before if lost else found)
            files[conv].write_text(offices.dumps(now.isoformat(), rows, now.isoformat(), said, missed, lost), encoding="utf-8")
        print(f"offices: convocation {conv}'s archive: {len(before)} kept before, {len(found)} read, {len(added)} added, {len(lost)} lost")
        for o in added:
            print(f"  added: {o['body']}: {o['name']}, {o['role']}")
        for o in lost:
            print(f"::warning::offices: would be lost in convocation {conv}: {o['body']}: {o['name']}, {o['role']}. The file keeps its rows.")
    # The Speakers and deputies of every convocation, with their days (one page; 23 Nov 2026): an earlier one's are
    # added to its file, the newest's get the day they took office.
    past = offices.history(get(offices.HISTORY))
    for conv in offices.ARCHIVE:
        path = common.ROOT / conv / "offices.json"
        if past and path.exists():
            kept = json.loads(path.read_text(encoding="utf-8"))
            rows = offices.with_history([o for o in kept["offices"] if not o.get("dated")], past, conv)
            if rows != kept["offices"]:
                path.write_text(offices.dumps(kept["fetched"], rows, kept["parts_read"], kept.get("listed"),
                                              kept.get("unread"), kept.get("lost")), encoding="utf-8")

    conv = NEWEST
    path = common.ROOT / conv / "offices.json"
    old = jsonfile.load(path, {"offices": [], "parts_read": ""})
    sources = {"speaker": offices.SPEAKER, "vice": offices.VICE, "group": offices.GROUP_CHAIRS}
    speaker = offices.person(get(offices.SPEAKER))
    vice, chairs = offices.blocks(get(offices.VICE)), offices.blocks(get(offices.GROUP_CHAIRS))
    bodies, said = read_lists({"committee": offices.COMMITTEES, "delegation": offices.DELEGATIONS})
    last = dt.datetime.fromisoformat(old["parts_read"]) if old.get("parts_read") else None
    missed = old.get("unread", {})
    # Once a day, and every few hours while a committee has no chair on its page (2 Dec 2026, the maintainer: "Napravi
    # da se proveravaju automatski i drugi odbori za info": the Fifteenth's committees elect theirs these days); with
    # --tela at once (the **odbori** workflow, started by the logging when a committee's sitting is over).
    chairless = offices.chairless(old["offices"])
    since = (now - last).total_seconds() if last else None
    again = (fresh or last is None or said != old.get("listed") or getattr(args, "tela", False)
             or since > (offices.CHAIRLESS if chairless else offices.DAY))
    if again:
        parts = {k: read_parts(bodies[k]) for k in bodies}
        missed = fewer(parts, said)
        parts = {k: offices.keep_unread(old["offices"], said, parts[k], k) for k in parts}
        read_at = now.isoformat()
    else:  # the committees and delegations as last read
        parts = {k: [] for k in bodies}
        for o in old["offices"]:
            if o["kind"] in parts:
                body = next((p for p in parts[o["kind"]] if p[1] == o["source"]), None)
                if not body:
                    body = (o["body"], o["source"], [])
                    parts[o["kind"]].append(body)
                body[2].append({k: o[k] for k in ("name", "role", "group") if k in o})
        read_at = old["parts_read"]
    if again:
        _government(get)
    found = offices.offices_of(speaker=speaker, vice=vice, chairs=chairs, committees=parts["committee"],
                               delegations=parts["delegation"], sources=sources)
    if again:
        left = offices.chairless(found)
        print(f"offices: {len({o['body'] for o in found if o['kind'] == 'committee'}) - len(left)} committees with a chair, "
              f"{len(left)} without" + (": " + "; ".join(left) if left else ""))
    if not found and old["offices"]:
        print(f"offices: none read, {len(old['offices'])} kept; the file stays")
        return 1
    found = offices.with_history(offices.keep_since(old["offices"], found, today), past, conv)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(offices.dumps(now.isoformat(), found, read_at, said, missed), encoding="utf-8")
    by = {}
    for o in found:
        by[o["kind"]] = by.get(o["kind"], 0) + 1
    print(f"offices: convocation {conv}: " + ", ".join(f"{k} {n}" for k, n in by.items())
          + ("" if again else " (committees and delegations as last read)"))
    return 0


def mp_years_cmd(args) -> int:
    """The year of birth of every MP from the Assembly's archive of convocations → data/mp_years.json, and the check:
    a name whose year differs between convocations is two people (split by hand in data/mp_splits.json)."""
    from zailiprotiv import mp_years, mps
    mps.load_aliases(common.ROOT / "mp_aliases.json")
    pages, todo, listed = {}, [mp_years.START], {}
    while todo:  # the start page links the archive's other pages
        url = todo.pop()
        if url in pages:
            continue
        rows, links = mp_years.parse(skupstina.fetch(url).decode("utf-8", "replace"))
        pages[url] = rows
        todo += [u for u in links if u not in pages and mp_years.convocation(u)]
    for url, rows in pages.items():
        conv = mp_years.convocation(url)
        if conv and rows:
            listed[conv] = rows
            print(f"convocation {conv}: {len(rows)} MPs listed ({url})")
    if not listed:
        print("no archive page read")
        return 1
    seated = {}
    for conv in listed:
        keys = set()
        for f in sorted((common.ROOT / conv / "votes").glob("*.json")):
            for v in json.loads(f.read_text(encoding="utf-8"))["votes"].values():
                keys |= {mps.key(mps.split(r[1], conv)) for r in v["rows"]}
        seated[conv] = keys
    found = mp_years.check(listed, seated)
    jsonfile.save(common.ROOT / "mp_years.json", {"check": found, "listed": listed}, "listed")
    print(f"\nthe same name, another year of birth ({len(found['differ'])}):")
    for d in found["differ"]:
        print(f"  {d['key']}: " + ", ".join(f"{c}: {'/'.join(map(str, y))}" for c, y in d["years"].items()))
    print(f"\none name twice in one convocation ({len(found['twice'])}):")
    for t in found["twice"]:
        print(f"  {t['convocation']}: " + "; ".join(f"{r['name']} {r['party']} {r['place']} {r['year']}" for r in t["rows"]))
    print("\non the roll calls, not in the archive's list (left mid-term, or spelled otherwise):")
    for conv, keys in sorted(found["missing"].items(), key=lambda c: int(c[0])):
        print(f"  {conv}: {len(keys)}: " + ", ".join(keys[:40]) + (" …" if len(keys) > 40 else ""))
    return 0


def poslovnik_cmd(args) -> int:
    """The Rules of Procedure from the Assembly's consolidated text into data/poslovnik/ (poslovnik.py): a new version
    only when the articles' text changed. Asked at most once a day (index.json's "provereno")."""
    from zailiprotiv import poslovnik
    folder = common.ROOT / "poslovnik"
    today = dt.date.today().isoformat()
    index_path = folder / "index.json"
    index = json.loads(index_path.read_text(encoding="utf-8")) if index_path.exists() else {}
    if index.get("provereno") == today and not args.again:
        print("poslovnik: checked today already")
        return 0
    doc = poslovnik.parse(skupstina.fetch(poslovnik.PAGE).decode("utf-8", "replace"))
    if len(doc["clanovi"]) < 250:  # a page that came out short: keep what is there
        print(f"::warning::poslovnik: only {len(doc['clanovi'])} articles read; nothing kept")
        return 0
    written = poslovnik.store(folder, doc, today)
    index = json.loads(index_path.read_text(encoding="utf-8"))
    index["provereno"] = today
    index_path.write_text(json.dumps(index, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"poslovnik: {len(doc['clanovi'])} articles, {len(doc['glave'])} chapters; " + (f"new version {written}" if written else "unchanged"))
    return 0


def photos_cmd(args) -> int:
    """MPs' portraits from the Assembly's list of MPs into data/photos/; only those not there yet are downloaded."""
    from zailiprotiv import photos
    found = photos.parse(skupstina.fetch(photos.PAGE).decode("utf-8", "replace"))
    folder = common.ROOT / "photos"
    folder.mkdir(parents=True, exist_ok=True)
    index_file = folder / "index.json"
    index = jsonfile.load(index_file, {})
    new = 0
    for number, mp in sorted(found.items()):
        k, name = photos.key(mp["name"]), f"{number}.jpg"
        if index.get(k, {}).get("source") == mp["src"] and (folder / name).exists():
            continue
        try:
            data = skupstina.fetch(mp["src"])
        except skupstina.FetchError as e:
            print(f"  {mp['name']}: {e}")
            continue
        if data[:2] != b"\xff\xd8":  # not a JPEG: a placeholder or an error page
            continue
        (folder / name).write_bytes(data)
        index[k] = {"file": name, "source": mp["src"], "page": mp["page"]}
        new += 1
    index_file.write_text(json.dumps(index, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(f"portraits listed: {len(found)}, new: {new}, kept: {len(index)}")
    return 0


def _iso(day: str) -> bool:
    """Whether a day is empty or one the calendar has."""
    try:
        return not day or bool(dt.date.fromisoformat(day))
    except ValueError:
        return False


def odbori_cmd(args) -> int:
    """The committees' sittings of a convocation → data/<N>/odbori.json (odbori.py): the listing's pages until one
    brings nothing new, each new sitting's page, and again those of the last --recent days (the Assembly attaches
    minutes and reports later). Our bills are joined again to every sitting kept, from the bills' titles it names,
    so a bill that comes later joins with no page asked. --count only reads the listing and says how many sittings
    would be read."""
    from zailiprotiv import odbori
    conv = common.CONVOCATION
    if conv not in odbori.LISTINGS:
        print(f"odbori: no listing known for convocation {conv}")
        return 1
    path = common.DATA / "odbori.json"
    kept = json.loads(json.dumps((jsonfile.load(path, {}) or {}).get("sittings") or {}))
    found = odbori.listed(odbori.LISTINGS[conv], known=frozenset() if args.count else set(kept))
    today = dt.date.today()
    # an impossible day kept before ("2025-06-31") is read again, and is no day after it
    recent = {sid for sid, s in kept.items() if not _iso(s.get("day", ""))}
    recent |= {sid for sid, s in kept.items() if s.get("day") and sid not in recent
               and (today - dt.date.fromisoformat(s["day"])).days <= args.recent}
    recent |= {sid for sid in (args.again or "").replace(",", " ").split() if sid in kept}  # read again by hand
    todo = [(u, t) for u, t in found if odbori.page_id(u) not in kept] + \
           [(s["url"], s["title"]) for sid, s in kept.items() if sid in recent]
    print(f"odbori {conv}: listed {len(found)}, kept {len(kept)}, to read {len(todo)} "
          f"({sum(1 for u, _ in found if odbori.page_id(u) not in kept)} new, {len(recent)} of the last {args.recent} days)")
    if args.count:
        return 0
    bills_ = odbori.bills_of(common.DATA)
    failed = 0
    for url, _ in todo:
        try:
            kept[odbori.page_id(url)] = odbori.read(skupstina.fetch(url).decode("utf-8", "replace"), url, bills_)
        except skupstina.FetchError as e:
            failed += 1
            print(f"odbori: not read {url}: {e}")
    # A listing may show another convocation's sittings beside its own (the Fourteenth's archive showed the
    # Fifteenth's first): each convocation keeps the sittings of its own dates.
    for sid in [sid for sid, s in kept.items() if s.get("day") and not skupstina.within(s["day"], CONVOCATIONS[conv])]:
        del kept[sid]
    for s in kept.values():  # bills that came later join too
        s["bills"] = odbori.join_bills("; ".join(s.get("named") or []), bills_, s.get("day", ""))
    before = jsonfile.load(path, {}) or {}
    store = {"listing": odbori.LISTINGS[conv], "sittings": kept}
    # "fetched" moves only with what was read, so a run that found nothing new commits nothing
    if kept != before.get("sittings") or "fetched" not in before:
        store["fetched"] = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()
    else:
        store["fetched"] = before["fetched"]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(jsonfile.dumps(store, "sittings"), encoding="utf-8", newline="\n")
    joined = sum(1 for s in kept.values() if s["bills"])
    print(f"odbori {conv}: {len(kept)} sittings kept, {joined} naming one of our bills, {failed} not read")
    return 1 if failed and failed == len(todo) else 0


def kalendar_cmd(args) -> int:
    """The Assembly's calendar for a span (kalendar.py) → data/<N>/kalendar.json, each event in the convocation of its
    day: from --from to --to, a month an answer (by default from a week back to three weeks ahead). An event keeps the
    day and hour it was first seen; a press conference its groups named word for word, its archive file and its YouTube
    video where exactly one has its title. --count says how many answers the span would ask."""
    from zailiprotiv import kalendar
    today = dt.date.today()
    start = dt.date.fromisoformat(args.start) if args.start else today - dt.timedelta(days=7)
    end = dt.date.fromisoformat(args.end) if args.end else today + dt.timedelta(days=21)
    spans, s = [], start
    while s <= end:
        e = min(end, (s.replace(day=28) + dt.timedelta(days=4)).replace(day=1) - dt.timedelta(days=1))
        spans.append((s, e))
        s = e + dt.timedelta(days=1)
    print(f"kalendar: {start} to {end}, {len(spans)} answers of the Assembly")
    if args.count:
        return 0
    events = []
    for s, e in spans:
        events += kalendar.parse(skupstina.fetch(kalendar.url(s.isoformat(), e.isoformat())).decode("utf-8", "replace"),
                                 s.isoformat())
    now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()
    by_conv: dict[str, list[dict]] = {}
    for ev in events:
        conv = next((n for n, c in CONVOCATIONS.items() if ev["day"] and skupstina.within(ev["day"], c)), "")
        if conv:
            by_conv.setdefault(conv, []).append(ev)
    try:
        videos = kalendar.feed_videos(kalendar.fetch_generic(kalendar.YOUTUBE_FEED).decode("utf-8", "replace"))
    except OSError as e:
        videos = []
        print(f"kalendar: the YouTube feed not read: {e}")
    for conv, found in sorted(by_conv.items()):
        files = []
        if any(ev["kind"] == "konferencija" for ev in found):
            try:
                files = kalendar.archive_files(kalendar.fetch_generic(f"{kalendar.VIDEONET}nsrsArhiva{conv}K.htm")
                                               .decode("utf-8", "replace"))
            except OSError as e:
                print(f"kalendar: the broadcaster's archive of {conv} not read: {e}")
        members_ = (jsonfile.load(common.ROOT / conv / "members.json", {}) or {}).get("members") or []
        groups = sorted({m.get("group", "") for m in members_ if m.get("group")})
        path = common.ROOT / conv / "kalendar.json"
        before = jsonfile.load(path, {}) or {}
        kept = json.loads(json.dumps(before.get("events") or {}))
        for row in kept.values():  # each kind by the rule as it is now, also for days no longer asked (2 Dec 2026)
            row["kind"] = kalendar.kind(row["title"])
        for ev in found:
            k = kalendar.key(ev)
            old = kept.get(k, {})
            row = {**ev, "seen": old.get("seen") or now}
            if ev["kind"] == "konferencija":
                row["groups"] = kalendar.groups_named(ev["title"], groups)
                tied = kalendar.tie(ev, files, videos)
                for f in ("recording", "youtube"):  # a tie once made stays, the feed keeps only the last 15
                    if tied.get(f) or old.get(f):
                        row[f] = tied.get(f) or old[f]
            kept[k] = row
        store = {"source": kalendar.AJAX, "events": kept}
        store["fetched"] = now if kept != before.get("events") or "fetched" not in before else before["fetched"]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(jsonfile.dumps(store, "events"), encoding="utf-8", newline="\n")
        conf = [r for r in kept.values() if r["kind"] == "konferencija"]
        print(f"kalendar {conv}: {len(kept)} events kept ({len(conf)} press conferences, "
              f"{sum(1 for r in conf if r.get('recording'))} with their archive file, "
              f"{sum(1 for r in conf if r.get('youtube'))} with a YouTube video)")
    return 0


def pozivi_cmd(args) -> int:
    """The agenda of each committee sitting's notice not read yet (pozivi.py) → data/<N>/pozivi.json, once a notice; at
    most --most in a run. A notice the Assembly did not give (a network error) is asked again in a later run."""
    import urllib.error

    from zailiprotiv import pozivi
    conv = common.CONVOCATION
    path = common.ROOT / conv / pozivi.FILE
    store = jsonfile.load(path, {}) or {}
    kept = dict(store.get("pozivi") or {})
    todo = [u for u in pozivi.wanted(common.ROOT / conv) if u not in kept][:args.most]
    if args.todo:
        print(len(todo))
        return 0
    print(f"pozivi {conv}: {len(kept)} read before, {len(todo)} to read")
    for u in todo:
        try:
            body = skupstina.fetch(pozivi.address(u))
        except urllib.error.HTTPError as e:
            kept[u] = {"procitan": pozivi.now(), "nije": f"nije preuzet ({e.code})"}
            continue
        except OSError as e:
            print(f"  not fetched, asked again later: {u} ({e})")
            continue
        try:
            got = pozivi.read(body, u)
        except Exception as e:  # a file no reader takes: said, and not asked again
            got = {"nije": f"nije pročitan ({type(e).__name__})"}
        kept[u] = {"procitan": pozivi.now(), **got}
        print(f"  {got.get('izvor') or got.get('nije')}: {u}")
    clean = sum(1 for v in kept.values() if v.get("dnevni_red"))
    by = {k: sum(1 for v in kept.values() if v.get("izvor") == k) for k in ("tekst", "ocr")}
    print(f"pozivi {conv}: {clean} of {len(kept)} with an agenda read cleanly ({by['tekst']} from text, {by['ocr']} by OCR)")
    if todo:
        path.write_text(jsonfile.dumps({"pozivi": kept}, "pozivi"), encoding="utf-8", newline="\n")
    return 0

