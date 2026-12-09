# The data: sources, laws, debates, convocations

Decisions about where the data come from and how they are read, moved word for word from AGENTS.md on 20 Nov 2026
(the maintainer's decision, so that an agent reads the rules and only the decisions of the part it works on). **Keep
it current:** a decision made or changed is added here, at the end of the section it belongs to, in the same commit
as the change. The principles and the rules of work are in AGENTS.md.

## Source: the Assembly's site

- **Roll calls** are PDFs: under `/upload/rezultati_glasanja/` since autumn 2025 (`2026/20.pdf`,
  `2026/osma_sednica/1.pdf`), before that under `/upload/archive/files/cir/doc/Listinzi/<year>/`. Names are
  irregular, so a vote is known by its link, never by a name built from a pattern.
- **Only the Cyrillic sitting pages** (`….43.html`) link each agenda item to its roll call; the Latin ones (`.941`)
  don't. The current convocation's sittings are listed on two Cyrillic pages (regular `.34`, extraordinary `.35`)
  whose margins carry other news too: a sitting is a `.43.html` link naming a sitting or session. **Earlier
  convocations** are on Latin archive pages (`?offset=N`) linking each sitting's Latin page, whose Cyrillic twin has
  the next lower number. Everything is in `config.CONVOCATIONS`, each with its dates (`skupstina.within`).
- **The PDFs have a text layer**, read with `pdftotext -layout` (`rollcall.py`). Three layouts: since autumn 2025 one
  vote per file, sections ЗА/ПРОТИВ/УЗДРЖАНИ/НИСУ ГЛАСАЛИ/НИСУ ПРИСУТНИ, rows "SURNAME Given, vote, group", the
  absent listed; listinzi 2024 several votes per file, "Given Surname (list)", the absent **not** listed; listinzi
  2025 the same with the list in a column. A row's vote must agree with its section and numbers run from 1; anything
  else is a recorded problem. Latin look-alike letters in Cyrillic words are mapped before matching. A roll call
  outside the convocation's dates is not kept, nor are notes of such a sitting loaded (17 Nov 2026: the Eleventh's
  first sitting, listed without a day on the Tenth's archive page, had put its votes and speeches in the Tenth).
- `index` → `data/<N>/index.json`; `votes` reads every roll call not yet read into `data/<N>/votes/<sitting>.json`
  with each PDF's SHA-256.

- **The Rules of Procedure** (20 Nov 2026, the maintainer's decision: link the articles MPs and the chair invoke,
  explain the site's terms from them, check a sitting's order of steps against them, and follow amendments;
  `poslovnik.py`, `zailiprotiv poslovnik`, in **votes** once a day): from the Assembly's consolidated text, the page
  "Цео Пословник", 298 articles in 21 chapters, each chapter linked to its own page there. Kept in `data/poslovnik/`
  as the Assembly writes it (Cyrillic), one file per version, written only when the articles' text changes, with the
  day it was first seen (not the day it came into force; the consolidated text gives none) and `poslovnik.load(day)`
  for the version of a day. Quirks of the source: chapters IX and X numbered with a Cyrillic Х, the menu's "Уводнa
  одредбa" with a Latin a, article 261 one paragraph of lines broken by `<br/>`. Two proposals to amend it are in
  procedure in the Fifteenth (02-3333/26, 02-3761/26).
- **The articles invoked in the debates** (20 Nov 2026, the maintainer's choice; `poslovnik.cited`): in a speech
  pointing out a breach of the Rules, the articles named in its first 400 characters; anywhere, an article named
  with "Poslovnik"; one "of the Constitution" or "of the law" is not the Rules'. One count a speech an article.
  "Varnice u sali: svi sazivi" lists them, most first, each with its count per convocation, its text (folded) and
  its chapter at the Assembly (`pages_floor.invoked_articles`, `#clan-<n>`); in the notes' pages each such mention
  leads there. The text shown is the Rules as now consolidated (the page says an older sitting may have known
  another wording). Method: `kako-racunamo#poslovnik`.
  **On a page of their own** (20 Nov 2026, the same day): with every convocation's notes the list made the
  Cyrillic `varnice-svi` 1.1 MB, over the pages' limit, and no build was published for two hours. It is
  `poslovnik-clanovi` (`pages_floor.RULES`, `rules_cited.html`); "Varnice u sali: svi sazivi" names how many
  articles and the one invoked most, and links there; the notes' pages link `poslovnik-clanovi#clan-<n>`.
- **The site's terms explained from the Rules** (20 Nov 2026, the maintainer's choice, step 3): replika, the chair's
  three measures and their fines, ukazivanje na povredu Poslovnika, hitni postupak, načelni pretres, pretres u
  pojedinostima, amandman, Dan za glasanje. In `data/poslovnik/pojmovi.json`, written by hand: each term the
  articles it rests on, a short retelling of them checked against their text (only what the articles say, no view of
  whether they are kept), how the site itself counts it where it does (`na_sajtu`, `kako`: the method's section),
  and `verzija`, the Rules' version it was written against. Shown on `poslovnik-clanovi#pojam-<id>` (the page is now
  "Poslovnik Narodne skupštine", terms first, then the articles invoked), each with the articles' full text folded,
  so an article nobody invoked has a place too; an article also in the invoked list links there. Once an article of
  a term reads otherwise in a newer version (`poslovnik.terms`, `changed`), the retelling is dropped and only the
  articles' text is shown, open, until written again. The pages link a term where it appears
  (`macros.term`, only for terms the file has): the floor pages, a law's debate and measures, the convocation and
  numbers pages (hitni postupak), the method page.
- **The sitting's steps by the Rules** (20 Nov 2026, the maintainer's choice, step 4): four terms more, for what a
  sitting day goes through: otvaranje sednice i kvorum (88, 90), radno vreme, pauza i prekid (87, 101), dnevni red
  (92, 93), tok pretresa (96, 98); first in `pojmovi.json`, in the order a day takes them. Each kind of step on the
  live page leads to its term (`live-day.md`), and the order the live page keeps (`steps._in_order`) cites the
  articles it rests on. The site shows what the Rules say and when a step was heard; it does not say whether a
  sitting kept them (principle 3; a breach is for MPs to point out, art. 103).
- **The Rules shown where readers come** (20 Nov 2026, the maintainer: the new convocation's readers will want them):
  the home page's box of the new convocation has "Sednica po Poslovniku" (kvorum, replika, opomena, hitni postupak,
  and that the live page's steps lead to their articles), the footer's "Skupština" column links "Poslovnik", the
  page shown at mikrofon while the service is down links it, and the live page has a box of its own.
- **A way to the Rules of its own on the home page** (25 Nov 2026, the maintainer: "Trebamo na matičnoj zailiprotiv.rs
  negde staviti da se lakše dosta dolazi do poslovnika"). The page was the most read after the live page, and the home
  page's way to it stood last in the new convocation's box, two screens down on a phone. Now a strip of its own after
  the live page's and in its form: the page's name, and the box's sentence with its terms; it stands whichever
  convocation is on. The box's sentence on the live page's steps, which repeated the strip above, is gone.
- **The groups' time for debate** (22 Nov 2026): term `vreme-rasprave` (97, 99, 158), the rule behind the live
  page's estimate of each group's time left (`live-day.md`).
- **When a sitting already begun goes on** (25 Nov 2026, the maintainer: "Zašto automatski ne pripremamo stranicu prema
  skupštinskom kalendaru?"; that morning the live page said only "Ne zaseda"). Two reasons it was missed: the notice of a day was sought only in
  the preamble and only as "за среду, 25. …" (what convenes a sitting), while a continuation is the last sentence of
  the sitting's page ("Народна скупштина наставља рад у среду, 25. новембра 2026. године, са почетком у 10.00
  часова"); and a sitting with a roll call was taken as over, which the first sitting had since 19 Nov. Now
  `skupstina.continues` reads that sentence into the sitting's `continues`: the Assembly's own words only (the two forms
  it has used so far and their slips of "са почетком", "се", "наставиће"), with a date and a year, the named day of the
  week being the date's; the latest when there are several; a sentence worded otherwise is not guessed at and the notice by
  hand (`data/obavestenja.json`) still stands for it. `next_start` takes it beside a sitting convened, the nearest still to
  come first. **Not from the Assembly's calendar**: its page gives the entries of one chosen day only (today's), the
  rest by a script, and the calendar in the margin of every page the same; the sitting's page is read every hour anyway.
- **The Rules end with their last block** (25 Nov 2026, found by the worker on the Rules' page). The reading took
  every paragraph of the page after the first chapter began, so the margin's calendar and news and the foot of the page were
  kept as paragraphs of article 298, from the first version on; the margin changed, and 24 and 25 Nov each got a "version".
  `poslovnik._Parser` takes only what stands inside a `<div class="block">`: on the page of 25 Nov nothing of the Rules is
  outside one and nothing else inside, and read so it is the version of 20 Nov in 297 articles and all the chapters,
  298 being its one paragraph. The two files are removed (compared field by field, nothing but 298's tail differed),
  that tail is off 20 Nov's, and its fingerprint is counted again. No retelling had been hidden: no term rests on 298.
  But article 298 is among those invoked, so from 20 to 25 Nov `poslovnik-clanovi#clan-298` showed the margin as the
  Rules' text. A term resting on it would have lost its retelling at the first news item.
- **A sitting convened is read in every form the Assembly has used, and told of at once** (25 Nov 2026, the maintainer: "čim
  se objavi", before the Second sitting; tried on the Fourteenth's sittings whose agenda or day was not read, kept as
  fixtures). Read besides the list: lines numbered from 1 (the Eighth extraordinary session), the one item said in the line
  of "дневни ред … :" (the Ninth, the Third and Fourth special sittings), a notice with no year (the Fourth special one: the
  page's own date gives it, when the weekday fits), an hour with no minutes, a month in either case. A sitting is known by
  its title (`sitting_title`), so one whose agenda is not read is still announced (`pages_mikrofon._called`), with no items
  rather than another's. The agenda given to the live page is of the newest convocation whatever the current one is
  (it would have gone with the Fifteenth's first law), each sitting with the day it was convened for; the home page
  names the sitting by its title, not "Prva sednica". Bills in procedure are tied to the newest convocation's agenda too.
  **The alert:** a sitting newly listed, or a day or agenda that came or changed before a vote at it, opens an issue in the
  repository (`news_of`, `index --tell`, the first step of **votes**), which GitHub mails the maintainer; it says also when
  the day or the agenda could not be read. No secret and nothing on the site.
- **peek waits a second between pages** (30 Nov 2026, the conductor, from the committees' analysis, which asked 66 pages
  of the Assembly through it): it read the addresses one after another with no pause, against "ask the Assembly little".
  It now sleeps a second before every page but the first.
- **Only the Assembly's plenary sittings are sittings** (30 Nov 2026, the conductor, found in the committees' analysis).
  A listed link was a sitting when its words had "седниц" or "заседањ"; the listings' margins carry news, so a committee's
  sitting ("Прва седница Одбора за уставна питања…", 54125, and 54128, 54131 the same day) came into the Fifteenth's
  index, and a delegation's news ("…учествовали на заседању Поткомитета…", 54092) into every convocation's from the
  Ninth to the Fourteenth. `skupstina.plenary` now refuses a title naming another body or about one (одбор, комисиј,
  поткомитет, делегациј, консултациј, слушањ, колегијум; in either script), for the listings and the archives alike; no
  real sitting in `data/` has such a word, and a test keeps it so. "Сазвано" is not refused: an extraordinary session's
  title may say it. The entries are out of every index and the Fifteenth's four empty notes (54092, 54095, 54110,
  54125, written by **transcripts** `--all` from the index) are gone. They had shown as four rows with no name and 0 days
  in "Po sednicama" of `replike`; a record with no speeches is no row there now (`pages_floor.count`). Committees
  themselves are not read yet (the maintainer, 30 Nov 2026: "nene nemoj jos nista menjati za odbore").
- **The committees' sittings, as data and nothing more yet** (30 Nov 2026, the maintainer: "idemo polako, napravi mi
  skice za fazu 1 i uradi bilo koji posao koji nam postavlja temelj (informacije, belezenje itd) ali nista na
  interfejsu"; `odbori.py`, `zailiprotiv odbori`, the **odbori** workflow on weekday evenings). Each sitting of a working
  body has a Cyrillic page of a plenary sitting's shape; the current convocation's are listed on `.82.html`, an earlier
  one's in its archive of activities (`?offset=N`). Kept in `data/<N>/odbori.json`, by the Assembly's id: the page, the
  day, the title and the number as written ("59.", "Прва", "15, 16. и 17."), the bodies as "Одбори везани за ову
  активност" names them (joined to `offices.json` by the body's name exactly, one rule for all), the recordings the page
  itself plays (so a file is tied to its sitting by the Assembly, never guessed from the broadcaster's archive by day),
  and the documents of "Повезана документа" with their kind by folder (`saziv_odbori` poziv, `izvestaj_odbori`
  izvestaj, `zapisnik_odbori` zapisnik, else dokument). Of the press service's text only the titles of bills it names
  ("named", from "Predlog(a) zakona o/za" to where a title ends), and our bills among them word for word ("bills", with
  the string matched; a shorter title inside a longer one, or a title two of our bills share, joins nothing), joined
  again at every run from "named", so a bill listed later joins with no page asked. The listing is read until a page
  brings nothing new, and the sittings of the last two weeks again (minutes and reports are attached later).
  **Not taken: who chaired, who came, who was absent**, nor the text (the maintainer, 30 Nov 2026: "nemoj raditi to sa
  prisustvom"). The Fifteenth first, the Fourteenth once by hand. No page reads the file.
  **Measured on the Fourteenth, then mended** (30 Nov 2026, the first reading: 541 sittings, none failed). Its archive
  also showed the Fifteenth's three newest: a convocation keeps only the sittings of its own dates. Of its 395 laws, 209
  had a committee step by the word-for-word join; 35 titles are shared by two or more of our bills across the years
  ("…Zakona o akcizama"), so such a title now joins the one bill in procedure on the sitting's day (submitted by then, not
  passed before), and none when that is not one; dashes and quotation marks are compared as one; a title is no longer cut at
  "br.", "tzv.", "čl." or a full stop before a number (12 sittings had one cut, read again by hand with `--again`). 252
  laws join so, before that reading. Then 105 of the 138 laws still not joined proved titles with a comma or a bracket
  ("…za 2026. godinu, sa Predlogom odluke …", "(Faza 1)"), which a named title had ended at: it now ends only at "koji …",
  a semicolon, a colon or a full stop, and the join finds a title inside it; the 214 sittings that name a bill were read
  again.
- **The Assembly's calendar, press conferences first, as data** (30 Nov 2026, the maintainer, asked whether press
  conferences should go in beside the committees: "Obavezno, ovo nam je bitno i za glavna zasedanja parlamentarna koja sad
  obrađujemo"; `kalendar.py`, `zailiprotiv kalendar`, the **kalendar** workflow on weekday evenings). The calendar's page
  shows one day, but the script behind it (`/php/calendar/calendar_ajax.php?display=list&startDate=…&endDate=…`) gives any
  span, past or to come, in one answer: a month an answer, so the whole Fourteenth is 34. Every event is kept by one rule,
  by day and hour as written ("10.30", or "30 минута након завршетка Прве седнице …"), with its title and place as
  written, its notice or convening document, the kind read from its title alone (konferencija, odbor, sala, slusanje,
  ostalo) and the day and hour it was first seen (how far ahead the Assembly announces). A press conference names a group
  only where one of the convocation's groups' names stands in its title word for word; an MP stands there in the genitive,
  never the list's name, so none is named. Its recording is the broadcaster's archive file of the same title and day
  (`nsrsArhiva<N>K.htm`), its YouTube video the channel's feed entry of the same title and day; one that two fit is tied to
  neither, and a tie once made stays (the feed keeps only the last 15). The broadcaster and YouTube are asked as a browser
  asks. Nothing is chosen by who holds a conference; no summary, no transcript, no model. No page reads the files.
- **A month by its whole word** (30 Nov 2026, found in the calendar's back-fill: 73 of the Fifteenth's events dated June
  2027). Both readers matched a month by its first letters, and "јул" begins as "јун" does: every July's committee sitting
  was dated June, and the calendar's July events June of the next year. They take `skupstina._month` now (the whole word,
  as written or after a day). The 138 sittings of the Fourteenth dated June or with no day (51578's "31. јул 2025." had
  become an impossible "31 June") were read again, and both convocations' calendars removed and read again whole.
- **Logging the broadcaster's channels and the calendar for two weeks** (30 Nov 2026, the conductor, under the
  maintainer's word for groundwork: "uradi bilo koji posao koji nam postavlja temelj (informacije, belezenje itd) ali
  nista na interfejsu"; `tools/kanali.py`, the **kanali** workflow). Before anything is built on what
  `videonet.co.rs/nsrsSvi.htm` says is on each of its 24 channels, or on how far ahead the calendar announces: every ten
  minutes on weekdays (08–21 h Belgrade) the page is read (as a browser asks) and, where a channel shows a title, its
  stream asked for its list (200 or 404); the calendar for today and the next 14 days once a day (the project's
  User-Agent). A line is written only on a change, to `kanali.csv` and `kalendar.csv` on the branch `belezenje`, never
  main and never merged (its own commits, a few a day). It stops by itself after 14 Dec 2026 (`STOP` in the script and
  the workflow; renewing is changing both). `tools/kanali.py sažetak` says, by one rule for every committee sitting and
  press conference announced: how many days ahead it was listed, when a channel first showed it and how long after its
  hour, whether its stream answered 404 meanwhile; the conferences a channel showed that the calendar never listed; the
  events gone from the calendar. The workflow's token can write to every branch (GitHub gives no narrower one); it
  pushes only `belezenje`. `zailiprotiv status` counts each convocation's committee sittings and laws with a committee
  step.
- **The logging reads in one long run, not by GitHub's schedule** (1 Dec 2026, asked by the conductor before the 16
  committee sittings of 2 Dec): on 1 Dec GitHub started the ten-minute schedule once, at 06:08 UTC, ten hours after the
  slot it belonged to, and nothing in the window; this repository's hourly **health** and **votes** ran two or three
  times a day, and **kalendar** and **odbori** (19:37 and 19:47 UTC) the next morning. So one run of **kanali** reads
  every five minutes while the window is open (08:00–20:50 in Belgrade, weekdays), sends each change at once and the
  state (`stanje.json`, with the last reading's time, `read`) at least every half hour, so that a quiet day is seen to
  have been read; after five and a half hours (a job ends at six) it starts the next run itself (`gh workflow run`,
  the token's `actions: write`, as **notes** and **prepis** start **pages**), overnight and over a weekend too, until
  `STOP`. The schedule (every half hour) is left only to start the chain again should it break; a run that comes while
  another reads waits (one at a time). `gh workflow disable kanali` stops it. Still one page of the broadcaster's (6 KB)
  and, for each channel showing a title, its stream's list, a second apart: every five minutes instead of ten.
- **A committee's sitting summed up once it is over, by a model in a session, not yet shown** (2 Dec 2026; the maintainer,
  1 Dec: "dobro ali nam je potrebna obrada stvari koje ljudi govore i ko govori / voleo bih summary da radimo za sve
  odbore / voleo bih da imamo jedan summary koji bi bio - danas u skupstini se desilo ovo i onda lepo izlistamo vesti",
  and "za odbore ne bih radio preko placenog modela konstantu analizu nego samo na kraju rada odbora bi napravili summary
  iz whispera"; 2 Dec, after the concept: "Napravi za sutra sve te promene"; `tools/odbor_obrada.py`). The same steps
  for every committee sitting, public hearing and press conference: the recording's transcript and who speaks in it
  (`docs/decisions/recordings.md`), then one summary of two to four sentences, each marked with its source: what was
  decided, elected or voted only from what the Assembly published (the convening notice's agenda, the press service's
  text on the sitting's page, minutes), the topics of the debate from the automatic transcript, in general words. No
  quotation marks (an automatic transcript is no quote), no judging words, a name from the transcript only when the
  chair's words and the voice agree (step 1 below), a name from the Assembly's text as it writes it, nothing about who
  came (the lines of the press text on who attended are dropped before a model reads it). The rule is the tool's
  `PRAVILO`, written so that any model can follow it from `paket.md` alone; no paid API is called (that is the
  maintainer's decision apart); `proveri` checks a summary against it (sentences, length, source, quotation marks,
  judging words, every capitalised word and every figure found in its source). `danas` makes "Danas u Skupštini": the
  hall's day summary first, then each event by its hour in the Assembly's calendar, one line each with its summary and
  links (recording, the Assembly's page, the committee's page, the notice). **Proposed shape** (kept since, below, as `odbor-<id>.json` with "t" for each sentence):
  `data/<N>/odbori-sazeci/<sitting id>.json` = {"sednica", "dan", "automatski": true, "pisao" (the model), "recenice":
  [{"tekst", "izvor": "objava" | "prepis"}], "govori": {"ime", "uloga", "nista"} counts}; a new folder no reader of
  `data/<N>/` walks into. **Nothing of it goes on a page or into `data/` before the maintainer has read the first
  summaries** (the conductor's word, 2 Dec 2026).
  **A press conference has a rule of its own** (2 Dec 2026, the maintainer: "konferencije su nam isto dosta bitne da ih
  obradjujemo"; `PRAVILO_KONF`): no decisions, so from the announcement only who and when; the rest is what was said,
  attributed to the speaker, the speaker's hard words neither softened nor put in quotation marks (a judging word passes
  the check only in a sentence from the transcript that has it); names the speaker says stay; nothing on whether a claim
  is true; where the voice is not the announced MP's, the summary says only that the conference was announced as theirs.
  In "Danas u Skupštini" it is a line like any other, by the calendar's hour, with its recording, YouTube video and
  announcement.
- **"Sala" is only a plenary sitting** (2 Dec 2026, the conductor: the live page would have said the hall sits on 3 and 4
  Dec, for three Deputy Speakers' meetings with the ambassador of Italy). The calendar's kind was "sala" for any title with
  "sednic" or "zasedanj" and "Narodne skupštine" in it, and "sednic" stands in "potpredsednice" and "predsednice": 278 of
  the 406 "sala" events of the Fourteenth and Fifteenth were the Speaker's or a Deputy Speaker's meetings, statements,
  oaths of judges, consultations "o daljem toku Prve sednice", a sitting's simulation for students. Now a title is "sala"
  only where it begins with the sitting itself, its continuation ("nastavak") or its day for voting ("Dan za glasanje o …
  dnevnog reda"), the sitting named by ordinals and kinds only (prva, deveto vanredno, posebna, konstitutivna, svečana),
  and `skupstina.plenary()` lets it through (no consultations, committees, delegations). Over both files every one of the
  128 plenary titles stayed "sala" and nothing else became one; the 278 are "ostalo". Each reading gives every kept event
  its kind by the rule as it is then, so days no longer asked are put right too.
- **The calendar read every ten minutes, and main written on a change** (2 Dec 2026, the maintainer: "moramo praviti
  redovna citanja da bi uhvatili konferencije"; the press conference of 2 Dec at 12.00, announced after the last
  reading of 1 Dec at 09:07 UTC, was not on the live page, GitHub's schedule for **kalendar** having come late or not
  at all on 1 and 2 Dec). The logging's run (`tools/kanali.py`, every five minutes, by its own chain and not by the
  schedule) asks the calendar for today and the next 14 days every ten minutes, from 07:00 in Belgrade (was once a day
  from 08:00): one answer, the project's User-Agent. Today's and tomorrow's events go into its state for the live page
  (`docs/decisions/live-service.md`), and when an event of today or later is added or gone the run starts **kalendar**
  (`gh workflow run`), which writes `kalendar.json` on main and builds the site only when something changed; on a day
  with no change, nothing is committed to main. The first reading of a run that finds the state empty starts nothing.
  **kalendar**'s own schedule stays (evening and morning) for the days further on. The lines of the logging stop after
  14 Dec as before; the reading and the state have no stop day (`kanali.STOP` is the lines' only).
- **A finished sitting's or conference's recording from the broadcaster's archive, within the logging's reading** (2 Dec
  2026, the maintainer at 12.08: "da li je izasao snimak za zastitnu zivotne sredine?", and "konferencije su nam isto dosta
  bitne da ih obradjujemo"). The file was in the archive at 12.10 (`odbor2026120209.mp4`), but `odbori.json`, which gives
  a sitting its recording from the Assembly's page, is read by **odbori** once in the evening. Measured on that day's
  pages: the archive of a convocation's committees (`nsrsArhiva<N>O.htm`, 9 KB) names each committee in full and links
  its own page (`nsrsArhiva<N>O-Zivotna.htm`, 2 KB), whose lines are "01.  02.12.2026. (MP4 … / MPEG …)"; the
  conferences' (`nsrsArhiva<N>K.htm`) a title and a day, as `kalendar.tie` already reads it. So at each reading of the
  calendar (every ten minutes) the logging asks the archive for today's committee sittings and press conferences from
  20 minutes after their hour, while no channel shows their name, for eight hours, until found (`kanali.archive`): a
  committee's page by its full name word for word (`kalendar.committee_pages`, `committee_recording`), and on it the
  day's one file; with more sittings of that committee that day (by the calendar), the one file whose name has the hour
  the sitting began ("odbor2026120209" for 9.30), and none where the hour is shared or two files fit
  (`kalendar.committee_file`); a conference by its title and day. Where it is not sure, no file and no button. The file
  goes into the live page's feed as the row's `snimak`, kept in the state for the feed's days (`snimci`). A committee's
  new file starts **odbori** (the sitting's page at the Assembly: the notice, the minutes), at most once an hour and
  later when an hour has not passed. The broadcaster is asked as a browser asks, a second between pages: the index and
  one page per committee due, every ten minutes, only while one is due. The same functions find a file for
  `tools/odbor_obrada.py`.
- **A committee sitting's summary kept, and shown with its row** (2 Dec 2026, the maintainer, having read the first,
  54134's, asked whether it may go on the page with its sources marked, and whether the second and third sentences' level
  (what the chair said, no names, no quotation marks) is right or only decisions: "moze na stranu - nek stoji / 2 u redu
  je ovako"). Kept in `data/<N>/odbori-sazeci/odbor-<the Assembly's sitting id>.json`: {"id", "dan", "napisano",
  "automatski": true, "recenice": [{"t", "izvor": "objava" | "prepis"}], "linkovi" (only a link the committees'
  listing does not have yet, the recording)}; never the transcript, who spoke or who came. Named by the Assembly's
  sitting id, not the calendar's key, which is a digest of the title and changes with it (the conductor agreed). Written
  only by `odbor_obrada.py upisi`, which refuses a summary its rule's check finds fault with (`proveri`); the rule and its
  check are the tool's `PRAVILO` and `check` (above). `dan_skupstine` gives the event of that sitting in
  `mikrofon-skupstina.json` its "sazetak" ([{"t", "izvor"}]) and a recording it lacked; how the live page draws it is the
  page's (`live/uzivo/odbori.py`). No reader of `data/<N>/` walks the new folder (`profiles`, `site`, `pages_floor`,
  `measures` each read their own). The first: 54125 and 54131 (30 Nov), 54134 (2 Dec). A press conference's summary is
  not kept until the maintainer has read the first two (the conductor's word).
- **A vote's outcome and count only from the Assembly's text** (2 Dec 2026, the conductor, reading #453: Whisper mishears
  figures and names, as it misheard 54146's chair's surname). A sentence from the transcript never gives a count of votes
  (for, against, abstaining) or "jednoglasno"; it may say there was no debate, what the proposers said of a candidate,
  what the elected chair said. `PRAVILO` 5 says so and `check` refuses such a sentence (`_TALLY`); the six summaries
  kept until then were written again by it (54125, 54131, 54146, 54148, 54152; 54134 had none).
- **A speaker named by no step carries no affiliation either** (2 Dec 2026, the conductor, reading #468: "identitet
  bez stepena 1 ne nosi ni ime ni pripadnost"). A transcript's sentence about a speaker the three steps did not name
  gives no group, list, party or side, but as the speaker's own words ("jedan poslanik je rekao da je izabran sa druge
  izborne liste"). `PRAVILO` 3 says so and `check` refuses it otherwise (`_AFFILIATION`, `_OWN_WORDS`).
- **A committee sitting's agenda from its notice, and each committee's members** (2 Dec 2026, the maintainer, of the
  live page's rows, through the conductor: "mozda pod time da se rasiri info o sednici cak i pre nego sto pocne mozemo
  staviti na primer ko su clanovi, ko je predsednik ako znamo koja je tema itd"). **The agenda:** the notice that
  convenes a sitting (its address in `kalendar.json` and `odbori.json`) is read once, on GitHub's runner, by
  `zailiprotiv pozivi` (`pozivi.py`) into `data/<N>/pozivi.json` {address: {"procitan", "izvor" ("tekst" | "ocr"),
  "dnevni_red": [items]} or {"procitan", "nije": why}}: a DOCX's paragraphs (Word's own numbering counted, as the text
  has no "1."), a PDF's text, or a scan read twice by OCR (`tesseract -l srp`, 300 and 400 dpi) where both readings
  must agree item for item. The items are the Assembly's words as written, in Cyrillic, each with its number taken off
  and never retold. There is no agenda where the reading is not sure: no "Дневни ред", numbers not 1, 2, 3 …, words
  before the first item, a group of items with its own numbering, an item that says where the sitting is, a wrapped
  item not ending as an item ends, from OCR a character no notice writes (a Latin letter) or a last item without its
  full stop, two readings that differ, an old Word `.doc`. Measured on the Fifteenth's 25 notices of 2 Dec: **15 read
  cleanly** (14 scans by OCR, one DOCX), 10 not (a notice that the sitting is put off; seven scans not clean; the first
  ABMI sitting's two copies, whose readings differ); on the Fourteenth's first 80 notices, 49 (all from a file's own
  text; the rest mostly `.doc`, and agendas grouped under headings, which are left out). `dan_skupstine` gives a
  committee's or hearing's event its "dnevni_red" by the notice's address, in `mikrofon-skupstina.json` and in the
  logging's feed alike (both by `dan_skupstine.load`). The **kalendar** and **odbori** workflows read the notices not read
  yet (poppler and tesseract installed only when there is one), at most 40 a run, a second apart (`skupstina.fetch`); a
  notice the Assembly did not give is asked again in a later run, one it answered with an error is not.
  **The members:** `mikrofon-skupstina.json` has once, beside "dani", "tela": {a committee's full name, as an event's
  "telo" names it: {"predsednik", "zamenik" (each only once the Assembly's page of its composition names one), "clanovi"
  (the members, "члан": not the chair, the deputy chair nor the deputy members, by surname in the Latin alphabet,
  `site.collate`)}}, each person {"ime" (given name first, in Cyrillic, as the site writes it), "adresa"
  ("poslanik/<slug>", only for a name exactly one sitting MP has), "grupa" (as `offices.json` has it)}. From
  `offices.json`, the Assembly's pages of each committee's composition: membership, never who came, and a chair's name
  never from our summary or a transcript. Some 23 KB for the Fifteenth's 20 committees (185 members, every one matched
  to one MP). Not in the logging's feed: the live page takes it from the site (the names agreed with the worker of the
  live page).
- **Who sits on each committee, read again on its own** (2 Dec 2026, the maintainer, told that the Fifteenth had a chair
  in the data for three committees only: "Napravi da se proveravaju automatski i drugi odbori za info"). The committees'
  and delegations' pages were read once a week (and on a relevant news item, or a list's change); the Fifteenth's
  committees elect their chairs these days and the page of a committee's composition changes after its first sitting.
  Now `zailiprotiv offices` (in **votes**, every hour) reads them once a day, and every three hours while a committee's
  page names no chair (`offices.CHAIRLESS`, `offices.chairless`); `offices --tela` reads them at once (by hand; each
  **odbori** run did so until the entry below). Some 35 pages a reading, a second apart. A run says how many committees
  have a chair and which have none.
  The first reading by these rules (2 Dec, 13:08): **8 of 20** with a chair (in the data before it: 3); none yet: Kosovo
  and Metohija, the diaspora, European integration, the security services, culture, education, defence, the economy,
  labour, foreign affairs, finance, human and minority rights (several of them sat for the first time that day). A chair
  is taken from the page of the composition only; the notice or the Assembly's news of a sitting was not read for it (until the entry below).
- **On a committee's day, its members every quarter of an hour, and a chair from the Assembly's notice** (2 Dec 2026,
  the maintainer, looking at the live page: "Ne vidim info o predsednicima itd / Proveravaj automatski cesto za odbore kad
  je dan zakazanih odbora"; and "ne samo predsednika, nego i potpredsednika treba zabeleziti"). At 13.28 the live page
  had three chairs and no agenda: the site built with main's ten chairs and the agendas (12.23 UTC) was not out yet, and
  the site's file is read every 30 minutes. Now: **the logging** (`tools/kanali.py`, every ten minutes) brings main's
  data of the newest convocation into its checkout before each feed (`_fresh`: a run lasts five hours), so an agenda, a
  sitting's page or a member written to main is in the feed some ten minutes later; and it gives the feed
  `kalendar.tela` (`kanali.bodies`), the site's `tela` for the committees of today's and tomorrow's events and those it
  read itself, which the live page takes in place of the site's while the feed is fresh (`live/uzivo/skupstina.py`,
  #452). On a committee's day, once its sitting began 20 minutes ago, while the page of its composition names no chair
  or no deputy chair, the logging asks that page and the sitting's page every 15 minutes (`BODY_EVERY`, one request each,
  a second apart, the project named), until the day ends; what it read stays in its state until main has caught up.
  **The Assembly's notice of a sitting** (its page, `.43.html`) is a source of a chair and a deputy chair where the page
  of the composition names none yet: `offices.elected_names` takes the name only where the notice says the role once,
  in the wordings of the Fifteenth's first sittings ("… су за председника Одбора изабрали др Имреа Кризманића из …, док
  је за заменика председника Одбора изабрана др Гордана Стефановић …", "изабрали су за председницу Одбора народну
  посланицу …", "за заменицу председника …"), and `offices.elected` joins it to a member of that committee only where
  every word of the name is that one member's (in any grammatical case) and no other's. **odbori** keeps the words in
  `odbori.json` ("izabran"; an office, not who came), and `dan_skupstine.chosen` joins them for the site. A chair and a
  deputy chair say where from: "izvor" "sastav" or "obavestenje", and "dan"; the page of the composition comes first.
  Never from our summary or a transcript. Measured on the ten sittings' pages of the Fifteenth from 26 Nov to 2 Dec:
  the nine that elected say both roles, and all 18 names read join the member the page of the composition names
  (where it names one; for 54157's deputy it named none yet). **odbori** is started every 20 minutes (it was an hour)
  while a sitting of the day has begun and has no page yet, and no longer reads `offices --tela` (some 35 pages a run);
  every committee is still read once a day by **votes**. On main at 13.34 (cabe6586), with the notices read as **odbori** will:
  a chair for 10 of the 20 committees (all from the page of the composition), a deputy chair for 9 (8 from it, one,
  culture's, from the notice); of the day's 17 sittings, 10 with an agenda and 6 with their page in the listing yet.
  Each person in "tela" also has "foto" and "lista" where the site has them (the portrait's file and the electoral list in
  Latin, as `mikrofon-poslanici.json` gives them), for the live page's faces in their list's ring (asked by the worker
  of the live page). Checked against the Assembly's page of the environment committee (одбори.163.13.html, 2 Dec): it
  lists 9 members and 9 deputy members, all of „Студентска листа“, and its list of committees says 9; of the 375 places
  in committees `offices.json` has, 371 are of that group and 4 of MPs in none: the other group has no one on the
  committees' pages yet. That is the source as it stands, not a reading's fault.
- **The logging every minute on a busy day** (2 Dec 2026, the conductor's measure: the finance committee ended at
  14.12.30 and the feed had the channel's next title at 14.18; the maintainer: "mozemo sa svim tim promenama"). The
  broadcaster's page of channels (`nsrsSvi.htm`, some 6 KB) is read every minute (`BUSY_STEP`) while today's calendar
  has an event or a channel's stream answers (`kanali.busy`), otherwise every five minutes as before. A channel's
  stream is asked at most every five minutes (`STREAM_EVERY`), and at once when its title changes. Lines and commits
  only on a change, as before; on 2 Dec the branch had at most 8 commits an hour and 32 changes in the day. The live
  service still reads the state every two minutes (30 an hour, GitHub's limit for it), so a new title reaches the page
  within about three minutes instead of seven. Where the delay was: the 5-minute reading alone; on 2 Dec the reading
  at 13.53.24 still had the economy committee, closed at 13.53.13, and the one at 13.58.40 had finance.
  **Measured afterwards** (2 Dec, the page of channels read every 30 s from 14.39 to 16.29 by a probe; the sittings'
  hours from their transcripts, by the worker of the committees' summaries): the broadcaster's page is late, and its title
  is not the sitting on air. The foreign affairs committee sat on Odbori 2 from 15.25.27 to 15.37.45 and the page never
  named it: Odbori 2 said "европске интеграције" (whose sitting was 15.03.06–15.08.01) from before 14.39 until between
  15.39.26 and 15.39.56, and then the children's rights committee, the next one. So after a sitting ends the page took
  **some two minutes** (1 min 41 s to 2 min 11 s) to change the title, and gave the next sitting's, not the one that had
  sat. Odbori 1 kept the education committee's title for **41 minutes** after it closed (14.58.23; its stream stopped at
  14.59.09), until the same change at 15.39.56. **Our reading**, already every minute: the logging wrote that change to
  the branch at 15.41.10, **1 min 14 s to 1 min 44 s** after the page; the live page showed it at 15.43.29 (the service
  reads the state every two minutes). A channel's title is therefore a hint of what is on air, never proof of it: the
  stream's answer and the calendar's hour say more, and a title alone must not name the sitting on the live page.

## Laws

- **The adopted laws** come from "Донети закони" (`laws.py`): title and PDF, the bill (title, PDF, day submitted),
  the day passed, the Gazette issue, "(MU)" for treaties. `index` and `laws` keep the file when a reading has far
  fewer entries (`cli._shrunk`), so an empty page can't wipe a convocation's data; `laws` keeps what `link` and
  `bills` added to a law whose bill is unchanged (`laws.carry`, 17 Nov 2026: a **votes** run for the Eleventh that
  failed after `laws` committed its laws without a single final vote, and the site showed none).
- **Two sortings, both from the documents** (12 Nov 2026): the kind of act (treaty; budget and public finance; a law
  or changes to one; elections and dismissals; the Assembly's own work; declarations) from the title and the Gazette's
  mark; the area, from the point of Article 97 of the Constitution the bill's "Уставни основ" names. No area of our
  own choosing.
- **Linking laws and votes** (`link.py`): an act is named by its roll call's PDF, never the sitting page's link text
  (sometimes out of step). A vote is on a law when its name is the law's (or starts with it) between submission and
  passing; the final vote is the one on the day passed, on the act as a whole. Otherwise that day's vote sharing 90 %
  of the words or 95 % of the letters, when unambiguous (`"matched": "close"`); or by hand in `data/<N>/links.json`
  (`{law title: {"vote", "why", "item"}}`, `"matched": "manual"`).
- **Short names** for lists and headlines (`data/<N>/short_titles.json`), written by a model from the title and the
  summary, reviewed: the subject, then the main change after a colon; neutral, no nicknames, persons or claimed
  benefits; unique within a convocation. The official title is always on the law's page. **Public names** of a law
  (`data/aliases.json`, each with a press link) are searched and shown as "U javnosti i: …".
- **Summaries of the memoranda** (12 Nov 2026; `summaries.py`): from the memorandum's sections, each cut to a limit
  (8,000 characters: in large laws the article-by-article part is cut). Rules in the system prompt: only what the
  memorandum says, attributed; no judgement, parties or persons; plain words; the proposer's charged terms quoted,
  never softened; the proposer's political reasons given as theirs; figures only as stated (a malformed one quoted as
  written). JSON (`ukratko`, `razlozi`, `promene`, `sredstva`), kept in `data/<N>/summaries/<bill file>.json` with
  the model and a fingerprint of prompt and material (written again only when one changes). The page names the model
  and links the bill. A bill PDF holding another act's memorandum is listed in `data/<N>/wrong_bills.json`.
- **Bills in procedure** (13 Nov 2026; `procedure.py`): "Zakoni u proceduri" into `data/<N>/procedure.json` (current
  convocation), remembering when each was first and last listed; read and summarised like adopted laws, a page each
  (`predlog/<slug>.html`); one no longer listed and not adopted is "no longer listed", with no reason given.
  Convened sittings: a sitting with an agenda and no roll calls yet (`u-proceduri.html`, `u-proceduri.xml`).
- **The bills in procedure are read into the newest convocation's folder** (28 Nov 2026, the conductor, as the first
  step of following an area of laws by mail). Since 17 Nov the Assembly's page lists the Fifteenth's bills only, and
  **votes** read it for the current convocation: a bill of the Fifteenth would have been filed in `data/14/` (its
  memorandum and summary there too), and when the Fifteenth became the current one its bills would have started
  again in an empty `data/15/procedure.json`, first seen that day. The reading of 27 Nov found none listed ("Trenutno
  nema dokumenata"). Now `procedure` and `bills` run for `config.NEWEST`, beside the current one while it has no
  law: the same one request to the page an hour, a bill's PDF once. `procedure.shown` gives the site the current
  convocation's bills and the newer one's together ("U proceduri", a bill's page, the weeks), waiting when listed at
  the newest reading; the Fourteenth's stay as they were, no longer listed. The newer one's memoranda and summaries are
  loaded from its own folder while the build shows no laws of it.

## Debates and the notes

- **Stenographic notes** are Word files per day of work (provisional, unauthorised); `transcripts` reads them into
  `data/<N>/transcripts/<sitting>.json`. Each speech starts with the speaker in capitals and a colon; the chair is
  ПРЕДСЕДНИК or ПРЕДСЕДАВАЈУЋИ (typos included); page marks are skipped; the part of the debate comes from the
  chair's words (joint debate in principle, then each bill's amendments; MPs' questions pause it).
- **Every sitting since 2012 is read** (14 Nov 2026; `transcripts --all`, about 350 sittings, 194,000 speeches). As
  read they are about 560 MB: kept whole in the notes' bucket under `sirovo/` (gzipped); the repository keeps those of
  the contested laws; **pages** and **notes** bring the rest first (`notes-raw --pull`, when `notes_all` is set).
- **Speakers' names are mended** (`debates.mend`): a rare spelling close to a name on the roll calls is that name.
- **The notes as pages** (14 Nov 2026; `notes_site.py`): every speech with its own address, in the R2 bucket behind
  `beleske.zailiprotiv.rs` (too much for GitHub Pages). `notes-site` builds them (Latin at the root, Cyrillic under
  `cir/`, each with canonical and language links, a sitemap and robots.txt), `notes-upload` sends only what changed
  (`data/notes_manifest.json`); the **notes** workflow runs both after each transcripts run. The site links to a
  speech only when its page is in the bucket.
- **A law's debate** (12 Nov 2026; `debates.py`): a model's summary from the notes only (the law's amendments, and
  the debate in principle, or in a joint one the paragraphs naming the law's subject), in three parts (the proposer
  and the Government, those for, those against), each point with the speaker's group (the roll call nearest in
  time); verbatim quotes, at most one per group per side, each checked word for word and linked to the speech.
- **What an MP says** (12 Nov 2026; `data/profiles/`): three to five points from a selection of the MP's speeches,
  under `data/profiles/RULES.md`: only what recurs in two or more speeches, as the MP's claim, content not tone, no
  labels, one checked quote per point. Labels for MPs ("populist") were rejected as judgements. **Distinctive
  words** (`profiles.distinctive`, no model): a smoothed log-odds ratio over stems against all MPs.
- **Every measure read again, the rules in `measures.py`** (23 Nov 2026, the maintainer: "skeniraj ponovo kome su date
  opomene i ispravi gde treba"). Each measure the rules found in the notes of every convocation was read with its
  context by an agent (a model; the rules themselves stay without one, and the method page says both), and the chair's other mentions of a warning looked through for what they missed. Published and wrong: a
  warning put "by context" to Nikola Selaković (the chair said "Изричем опомену Добрици Веселиновићу") and a removal
  to Radomir Lazović (an earlier measure recalled); both are the first entries of `data/ispravke.json`. Missed: every
  measure of an address but its first, a list of names, "имате / добијате (другу) опомену", "Колега Божићу, друга
  опомена", "морам да вам изрекнем опомену", a name before the verb ("Бошку Обрадовићу изричем"). Not measures:
  a condition or a threat, "него да вам изричем", a rule quoted, an earlier one recalled, the same one told again in
  one address. To whom: those who only heckled count too; a name misspelt by a letter is one person; someone named and
  not found is never replaced by whoever spoke before; the likely ones by the order in `by_context`. Before: 100
  measures, 42 with a name, 36 likely, 22 nobody's; after: 139, 70, 66 and 3. Counts per MP change with it.
- **The measures of 19 Nov 2026 read from its notes** (24 Nov 2026, the maintainer; the notes came that day): the six the
  rules found read with their context, all to whom the notes show. One missed: "Изричем вам и сад опомену и вама, пришли
  сте без позива", taken for the one before told again; a measure that says it goes to another too ("и вама", `_ALSO`) is its
  own, by context Ana Brnabić's (her heckle right before; the chair said after the break that he had warned her and
  Milenko Jovanov, and that both would be taken back if he had called the break first, which the notes do not settle).
  Of the 145 measures of all convocations it changes only this. Jovanov's is not put to him: nothing in the measure's
  own sentence names him, and a rule taking names from the chair's later account is not made yet.
- **A measure to more than one, named by the chair's own account** (24 Nov 2026, the maintainer: "da i da"; `_account`): a measure
  that says it goes to another too and names nobody takes its names from the chair's account in the next 30 speeches of
  that day ("Ја сам дао опомене посланици Ани Брнабић и посланику Миленку Јованову"): one each. Of the 146 measures of
  every convocation it changes this one alone (Brnabić by name instead of by context, and Jovanov's). A short first name in
  another case is the same person ("Ани" is Ана). The chair said both would be taken back had he called the break first;
  the notes do not settle it, and the measures stand as pronounced.
- **A sentence of the model's summary of 19 Nov corrected by hand against the notes** (24 Nov 2026, the maintainer): it said the
  chair asked whether the two had got warnings, and a break of ten minutes; he gave them, and the break was of fifteen.
  In `data/ispravke.json`. The service's own copy (`/sazetak/2026-11-19.json`) is as it was.
- **Varnice** (13 Nov 2026; `pages_floor.py`, no model): the chair's measures (warning, taking the floor away,
  removal; `MEASURES`, with talk about measures left out), exchanges of replies (two speakers taking turns four times
  or more, no speech over 400 words), points of order, harsh words (a fixed list), who speaks most. A measure goes to
  an MP only when the chair's sentence names a speaker of the sitting: addressed ("господине …", "посланику …") or
  right after the measure ("изричем опомену Стефану Јовановићу", 17 Nov 2026); a first name said must fit; several
  named at once count for none (since 23 Nov 2026 a measure each: below). Otherwise the context may make it "likely", said so. The rule can't tell whether an
  exchange is personal and the page doesn't claim it. Rankings count only MPs of that convocation (`as_mp`), not
  ministers or guests.
- **A heading inside a line, and a roll call glued onto an answer, split off** (25 Nov 2026, the conductor, from the
  maintainer's reading of the doubtful cases; `transcripts.mended`, run as the notes are read). The notes sometimes run a
  speaker's heading on after a sentence's end in the same line ("… која је повреда Пословника.АНА БРНАБИЋ: …", 24 Nov):
  the parser starts a speech only at a paragraph's beginning, so her words stood as the chair's. And on 19 Nov the rest of
  the vote by name, after a page's mark, was glued onto Ana Brnabić's answer when her name was called ("Нећу да
  учествујем у овој фарси."), so the list counted as her words and `govor.roll_call` dropped her answer with it. Now a
  heading of two words or more, or the chair's role, after a sentence's end, begins that speech; and a list glued onto a
  member's speech, on a day a roll call was read before it, is split off and given **no speaker**: the notes give it no
  heading, and the site states only what the source states (the conductor, 26 Nov 2026, rather than the reader of the
  roll call around it by inference). It carries `"no_heading": "roll call"`, counts for nobody's words or speeches (the
  tally, the notes' count of speeches, the measures' neighbours and the exchanges skip a speech with no speaker), and
  the notes' page heads it "Bez imena govornika u beleškama (deo prozivke)". Every word is kept in order;
  only a boundary or an attribution moves (principle 6). A speech split off keeps the key of the one it was in with a
  letter after it ("54098/00647a"), so no key that a page, a link or a model's text names moves; it takes the day, part
  and items of that one (the chair's words split off an MP's speech so do not move the debate's parts on, as a fresh
  reading would; none such in the Fifteenth). Run again, it changes nothing.
  - **Counted in every convocation's notes before the mend**, for the maintainer to decide on rewriting the earlier ones:

    | Convocation | 9th | 10th | 11th | 12th | 13th | 14th | 15th |
    |---|---|---|---|---|---|---|---|
    | speeches split off | 96 | 160 | 2 | 1 | 14 | 13 | 2 |
    | words that change speaker | 44,580 | 61,544 | 391 | 8 | 1,592 | 2,620 | 293 |

    All are headings inside a line but one: the roll call glued onto an answer occurs once in all the notes (19 Nov).
    The names of those not heading any speech of their sitting (21) were all looked at: real headings, some misspelt by
    the notes. Only the Fifteenth's stored notes are mended; the earlier ones wait for a decision of their own.
  - **The Fifteenth:** Ana Brnabić 20 to 21 speeches, 6,930 to 6,691 words (the roll call's 266 leave her for nobody,
    her own 27 come in from the chair's); Srđan Smiljanić, who read the roll call, 3 speeches and 3,380 words as before;
    the chair 29 words less; the chair's 12 measures the same. The days from the recording: 19 Nov a turn of hers at 22:33:20 (19 s), 24 Nov her turn of 12:52:11 to
    12:53:03 for 12:52:45.
  - **Known, not mended:** 8 headings at a line's beginning the parser did not take (a space before the colon,
    "ЛАВ – ГРИГОРИЈЕ ПАЈКИЋ:", the chair's role twice); one in the Fifteenth, the chair's own (54098/00492). A parser
    mend for a later pull request, by the same proof: every word kept, counts before and after per convocation. The 25 words
    after the roll call of 19 Nov 23:50 ("Молим вас да сачекате резултате … Десет минута пауза.") stand under the reader
    with no heading of their own: the chair's, by their sense, but the notes do not say so.
  - `govor.roll_call` counts semicolons and dashes, so a long chair's speech of the Thirteenth with an agenda and vote
    counts in it would be a roll call too: it matters only where `govor` runs (the Fifteenth's days).
- **A sentence up to 25 words, a paragraph up to 5 sentences** (29 Nov 2026, the maintainer: "2 može", of a rule for every
  model-written text). The rule (`duzina.RULE`, `RULE_CYR`) goes to the model beside each kind's rules: bill
  summaries, debate summaries (both in batches, a call and the `RULES.txt` of writing by hand), MP overviews
  (`profiles.system` and `data/profiles/RULES.md`) and a sitting's summary (`tools/sazetak_sednice.py`). It is its own
  part of the prompt, not in a text's fingerprint, so no existing text is marked stale or written again for it (a
  rewrite is a paid run and his word). When a text is written, `duzina.over` names each sentence over 25 words and
  each paragraph over 5 sentences, a verbatim quote counting as one word and never shortened (principle 6); a batch's
  reply over it is refused once, so the next run asks again with those notes (`batch.messages`), and a second reply
  still long is kept with a warning in the run's log; a sitting's summary is asked again at once; texts written by hand
  get the warning. The day's summary is written by the live service (`live/uzivo/sudija.py`) and waits for the work
  on the live page with the maintainer. Existing texts over the rule (29 Nov 2026): bill summaries 1,817 of 2,055
  (5,746 sentences), debate summaries 103 of 103 (731 sentences, 1 paragraph), MP overviews 179 of 299 (328
  sentences), day summaries 5 of 5 (4 sentences, 5 paragraphs), the sitting's 1 of 1 (2 sentences, 1 paragraph).
- **A name the notes misspell in brackets, joined to its MP when the slip is plain** (29 Nov 2026, the maintainer: "Ako ima
  greška tog tipa u kucanju a stvarno je veoma očigledna greška, nema rizika od spajanja"; `debates.misspelt`). On the
  Fifteenth's first sitting the notes write "(Ана Брбанић: …)" twice, and a warning put to her by context stood with no MP
  beside one with her portrait. The order of the words was not the cause (a name's key sorts its words, so "Ана Брнабић"
  and "Брнабић Ана" are one); the spelling was: н and б change places across a letter, which is not an adjacent
  transposition. The speeches' headings were already mended (`mend`); a name in brackets was not. Now a name that
  matches nobody is the MP it plainly is when: it is a first name and a surname; the first name is exactly an MP's; the
  surname is one slip from that MP's (one letter changed, dropped or added, or two letters exchanged, `one_edit`) and
  five letters or more; that is exactly one MP of the convocation on that day (on a roll call on or before it and on one
  on or after it, or any before its first and after its last; a new convocation's new members are all members); it fits
  nobody else who spoke or called out at the sitting; and the surname as written is no word of any MP's name (Vojislav
  Mihajlović of the Thirteenth stays unjoined: Mihajlović is a real surname). Used where a measure is put to someone
  (`pages_floor.count`), so the sitting's measures, "Varnice", the MP's page and a law's floor block agree; the notes'
  words and the asides stay as written (principle 6), and the row's reason says "ime je u beleškama zapisano „Ana
  Brbanić“". Over every convocation's notes it joins one measure (that one: Ana Brnabić's measures in the Fifteenth 1
  named and 1 likely to 1 and 2; the Fifteenth's speakers on "Varnice" 76 to 75, the row "Ana Brbanić" gone) and, of the
  heckles in brackets matching no MP, 10 names, all read and right (Šutanova, Živkovi, Filipoviću, Kozmo, Jovanovića,
  Dragičević, Zečvić, Parandilovć, Erković, Brbanić); 24 stay unjoined (ministers, a chair, first names misspelt, a
  surname two letters off, three words). The row's words and the method page's three sentences on it approved by the
  maintainer (29 Nov 2026: "2 može oba").
- **The Fourteenth's bill summaries split by hand to 25 words a sentence** (29 Nov 2026, the maintainer: "2 da", of
  doing it in the session with no paid run, the Fourteenth only). Each sentence over the rule is cut into two or three:
  the same words, a word's form changed to fit, the subject or verb repeated, a short joiner ("То је", "То важи");
  every number, name, title, gazette reference and quote as it was; a claim of the proposer's keeps "Предлагач наводи"
  or "према образложењу" in each sentence that carries it. A check refuses a split that drops a word of the old (but
  joining words), changes a number or a quote, or leaves a sentence over 25 words; each split was read besides. The
  fingerprints are unchanged, so nothing is written again; a summary written again later loses the split. In batches by
  file: the first, 206 files, 632 sentences (the files 011-1054 to 213-25 in name order).
- **The Fourteenth's bill summaries, the second and last batch** (29 Nov 2026): the other 207 files, 551 sentences
  (`2133` to `972-25` in name order), split by the same rules and checks. No bill summary of the Fourteenth has a
  sentence over 25 words now. The other convocations' summaries are not split (the maintainer: the Fourteenth only).
- **Latin letters in the model's Cyrillic texts, made Cyrillic** (29 Nov 2026, the maintainer: "Popravi te greške").
  Over every convocation's bill summaries, debate summaries and MP overviews (`tools/popravi_slova.py`): a Latin letter
  inside a Cyrillic word ("подignu", "накнade") and a Serbian word written whole in Latin among Cyrillic ones ("Traži
  да", "неregularnoj situaciji") made Cyrillic; 681 words in 360 files. Kept: a Roman numeral before a case mark (IУз,
  IБ, IМ), names and phrases in Latin (a run of Latin words: "Banca Intesa", "UniCredit Bank Srbija a.d. Beograd"),
  acronyms and units, anything in quotation marks, and an MP's quote from the notes as the notes have it. Nine words
  are not letter slips but wrong words ("Бcertain", "терország", "правобранthemu"): left, their right form a guess.
  Besides, a bad conversion of "nj" ("објединјује" → "обједињује", 9), one word broken in two ("неприм ерених"), a
  doubled letter ("Стступање") and a missing space. Fingerprints are untouched, so nothing is written again.
- **The model's texts in Latin script, made Cyrillic, and the garbled words mended from their sources** (29 Nov 2026,
  under the maintainer's "Popravi te greške"). `tools/latinica.py` over every convocation's bill and debate summaries
  and MP overviews: a text written mostly in Latin, word by word by the site's converter, and in a Cyrillic text a run
  of Latin words that are all Serbian ones ("Zamera што…", "Visoki savet sudstva"); 1,644 texts in 392 files. Latin on
  purpose stays: acronyms the Cyrillic texts write in Latin (EURIBOR, ODIHR, FATF), a single capital (Roman numerals,
  marks), names (a run with a word unknown in Cyrillic: UniCredit Bank Srbija a.d. Beograd, Banca Intesa, Air Serbia),
  the converter's own exceptions, and the notes' words in debates and overviews. Ten words that were no slip but a
  wrong word are put as their bill or the notes have it (након уступања, плурализам, правобраниоцу, успоставио,
  наменским, тероризма, вреднован, приступ, риболовних, наврши …; "Бcertain" before an MP's name dropped), and two
  slips of grammar ("нови пропис", "података"). Fingerprints untouched.
- **One "dž" read as two letters, and the last Serbian Latin runs** (29 Nov 2026, the conductor's check of #400):
  "уджбеника" → "уџбеника" (a Cyrillic д before a Latin ž, now merged by `tools/latinica.py`). By rule, no other
  "дж" stands for "џ", and no word that must not merge was merged (коњунктура, ињекција, наџивети, поџупан: none; the
  one "Танјуг" is in an MP's quote and the notes write it so). 29 runs of lowercase Serbian Latin words inside
  Cyrillic texts, left by #400 because one word of each was unknown in Cyrillic, made Cyrillic ("udžbenici i nastavna
  sredstva"), and one English slip put as its memorandum has it ("after stupanja na snagu" → "након ступања на снагу":
  "koji su usvojeni nakon stupanja na snagu Zakona o pomorskoj plovidbi"). English and list marks stay ("design and
  build", "A, B, C").
- **The other convocations' texts split too** (29 Nov 2026, the maintainer: "Nastavi sa ostalim"): the bill summaries
  of the Thirteenth to the Ninth, then the debate summaries, then the MP overviews, by the rules and checks of the
  Fourteenth's, a pull request a convocation or kind. The Thirteenth: 188 summaries, 825 sentences. With it, "велици
  порезни обвезници" → "велики" (9/2710-12; the maintainer: "Treba veliki").
- **The Twelfth's bill summaries split** (29 Nov 2026): 240 summaries, 924 sentences, by the same rules and checks.
  A split may not make a claim firmer: a hedge ("очекивано") goes with every part it covered.
- **The Eleventh's bill summaries split** (29 Nov 2026): 432 summaries, 921 sentences, by the same rules and checks.
- **The Tenth's bill summaries split** (29 Nov 2026): 348 summaries, 1,207 sentences, by the same rules and checks.
  A split may not drop an "али" or "или" that carries a contrast or an alternative.
- **The Ninth's bill summaries split** (29 Nov 2026): 196 summaries, 687 sentences, by the same rules and checks. Every
  convocation's bill summaries now keep to 25 words a sentence.
- **Names in Latin that #400 had cut in two, put back** (29 Nov 2026): "End User Certificate" (×2), "ex situ",
  "Amsterdam Trade Bank Netherlands", "Deutsche bank AG London". Found by rule: every word #399–#401 made Cyrillic
  beside a Latin word that stayed Latin, whose Cyrillic form is found nowhere in the texts but where it made it; the
  rule gives these and two Serbian words rightly converted (скраћеницом, цевовода). "ex situ" a split's reader found.
- **A model's leftover note in a debate summary, mended from the notes** (29 Nov 2026): 14/2733-25, an objection read
  "Ђорђе Комленски (ПГ ЗС-ПС) и Наталија? — није релевантно; заменити: Стефан Јањић (ПГ СЦ-СРЦЕ) наводи…", putting it
  to two who did not make it. The notes (52501, speech 00042) give the speaker: Стефан Јањић. The note is gone and the
  objection is his, split to 25 words. No other text of the model's holds such a note ("заменити:", "није
  релевантно", "TODO" and the like, over every summary, debate and overview).
- **The debate summaries split** (29 Nov 2026): 103 summaries, 730 sentences, by the same checks and, for what MPs
  say, principle 6 besides: every sentence that carries a claim keeps its speaker (name and group, or "Наводи и да…",
  "Према њему…"), the speech verb as written, nothing softened or sharpened, quotes as the notes have them. Every
  split that moved or added an attribution was read by hand.
- **The MP overviews split** (29 Nov 2026): 179 overviews, 328 points' sentences, by the debates' rules: the MP the
  subject of every new sentence, the speech verb as written ("Тражи и да…", "Замера и што…"), no impersonal "наводи
  се", the quotes under each point untouched. With it every model-written text of the site keeps to 25 words a
  sentence.
- **Splits that chose a reading about a person, settled or put back** (29 Nov 2026, the conductor's check of
  #396–#412): a split that had to choose who says, asks or warns what is a statement about a person. Two were read in
  the notes and stand (Понош, 14/2147-25: "затражили сте малу помоћ пријатеља… Послали сте то ЦеСИД-у и ЦРТА";
  Влаховић, overview: the committee "су се залетели" in calling the amendments unconstitutional). Seventeen are put
  back as the model wrote them, over 25 words: their list is in the pull request (#413 or the next). Nothing marks them
  in code: `duzina` checks a text only when it is written, so an old sentence left long is no warning; a summary
  written again will be split by the model itself.
- **Typos and stray letters found while splitting, mended** (29 Nov 2026, under the maintainer's "Popravi te
  greške"; `tools/greske_sazetaka.py`): only where the right word is certain from the sentence or the source (a
  verb's letters, a name as the roll calls spell it, a term as the bill has it); letters of other alphabets to the
  Serbian one meant (Devanagari ा, Ukrainian є, Macedonian ѓ, soft hyphens); annex letters as the bill writes them
  (Aneks A, B, V, G, D → А, Б, В, Г, Д); the last Latin words in Cyrillic text. Never in an MP's quote from the notes,
  a law's title or a fingerprint. Left where the right word is a guess (e.g. "Заявни захтев", "раслодом",
  "неприходним условима", "делаборацију", ijekavian forms that may be the source's).

## The data runs

- **A chain** (13 Nov 2026): **votes** → **transcripts** → **summaries** → **pages**; a run by hand of any link goes
  on from there. Pushes by the workflows' own token start no workflow, so each link starts the next.
- **The clock is the counter's worker** (13 Nov 2026; GitHub's schedule never started the workflows): a Cloudflare
  cron dispatches **votes** every hour of the working day (`scheduled: true`: nothing new stops the chain) and
  **summaries** every six hours. **worker** publishes `worker/` with CLOUDFLARE_API_TOKEN, CLOUDFLARE_ACCOUNT_ID and
  DISPATCH_TOKEN.
- **The model's writing runs in Actions** (13 Nov 2026), not by hand.
  `summaries --batch`, `debates-batch` and `profiles-batch` send Message Batches, check every reply (quotes word for
  word) and keep running batches and refused replies in `data/batches.json`; a refused reply is sent once more with
  what was wrong, then left for a person. The first pass is always the cheapest model (Haiku); a stronger one only by
  hand. The `export`/`import` commands (and `*-export`/`*-import`) stay for work by hand.
- **Signing in to the Anthropic API without a key** (13 Nov 2026, `federated.py`): **summaries** asks GitHub for the
  repository's identity token (`id-token: write`) and exchanges it, under a federation rule for this repository's
  main branch, for a short-lived token. The rule's ids are repository variables (`vars.ANTHROPIC_*`) and grant nothing by themselves. A secret
  `ANTHROPIC_API_KEY`, if set, is used instead.
- **One pending run per workflow** (concurrency groups). A failed **votes**, **transcripts** or **summaries** run
  opens (or comments on) one issue.
- **Two slow steps made faster, their output unchanged** (20 Nov 2026, measured on the runs of 19-20 Nov). In
  **votes**, `arhiva` spent some 14 minutes on a file whose captions name nobody (120 frames, one ffmpeg at a time):
  `arhiva.samples` reads six frames at once and takes them in order as one at a time would (the same stop at
  `ENOUGH`, an error raised only where that reading would meet it; a test compares the two). Caching the apt
  packages was left out: they take 10-40 s, once 13 minutes (a slow mirror). In **notes**, of some 900 s Pagefind
  took 470 and wrote a new index from the same pages each time (its files' names change), so every run sent and
  removed some 630 files (the removals one at a time, 4 minutes; now as many at once as are sent) and emptied the
  bucket's cache. The index is kept with `actions/cache` under a key that is the SHA-256 of every Latin page it is
  made of, with Pagefind's version and pattern: the same pages take the index made of them, any page changed makes
  a new one, so a stale index can't be published. The pages are still built whole (some 65 s; `notes-site` reads
  each convocation's roll calls once), so they stay exactly what a full build makes.
- **What reads the older notes is installed when the first such file comes** (20 Nov 2026): **transcripts**
  installed LibreOffice (for .doc and RTF) and poppler (for the PDFs of 2016-2017) on every run, though today's
  notes are .docx and most hourly runs find nothing new. It cost some 20 s a run, and at 10:49 UTC on 20 Nov, 21
  minutes: 92 MB from a slow mirror, for a run with nothing to read, while the notes' pages and the summaries
  waited behind it. Now `transcripts.tool` runs the workflow's `NOTES_TOOLS_INSTALL` the first time a program is
  asked for and missing; where the variable isn't set (a developer's computer) nothing is installed and a missing
  program fails as before.
- **When the Assembly sits next is read first, and a run begins from the branch as it is** (25 Nov 2026). On the evening
  of a sitting a **votes** run takes 80 to 95 minutes (`arhiva`, the day's recordings) and all it read was committed at its end, so
  the sitting's page saying when the Assembly goes on would have waited for that. Now the newest convocation's `index`
  is the run's first reading, and when anything in it is new it is committed and **pages** started at once; the same
  requests to the Assembly as before, in another order. And a run that waited behind another checked out the state of when it was
  asked for: on 24 Nov the one of 20:47 UTC met the conflict in `index.json` and seven files more, the rebase stopped
  half way, `git status -sb` had no "ahead" to show, and the run was green with its hour's reading lost. It checks out
  `github.ref` now, takes an unfinished rebase back before it tries again, and is red when the push did not go. The
  other data workflows share the loop without the check and are as they were.
- **The roll calls before the recordings, with their own commit** (25 Nov 2026, the maintainer: "Može 1 2 i 5"). Measured
  on the runs of 24 and 25 Nov: everything but the recordings took 2 to 4 minutes, and `arhiva` of the newest
  convocation 59 to 97 in nine runs; nothing was committed before its end. `votes`, `link` and `bills` read nothing it
  writes (`arhiva.json`, `snimak/`). So: the sittings, then the newest convocation's and the current one's laws, roll calls and
  links, the bills; a commit and **pages**; then the recordings, offices, portraits, the Rules and the live records, with
  a commit of their own. The chain (notes, the model's writing) is started once, at the end, as before. A roll call listed
  when a run begins is committed about two minutes later (an estimate), not 61 to 97 as it was; one listed just after a run read the page waits for
  the next run, which queued behind the recordings (mended below).
- **The Fifteenth's roll calls were not read from 17 to 25 Nov 2026**, five of them. The line was `laws && votes && link ||
  true`, and `laws` ends with 1 while the page of passed laws is empty. Nobody saw it: the run was green, and a
  convocation newer than the current one is read and not shown (`site.convocations`). Now `laws` takes an empty page as
  no fault there, each command runs by itself, a test forbids such a line, and the run's step "Every roll call listed is read"
  compares the index with the files (`zailiprotiv unread`) and opens an issue, one while it is open.
- **The live records alone were never committed** (found the same day): beside the changed times of reading `git pull
  --rebase` refuses to run, and the loop ended in silence.
- **One way to send what a workflow read, `tools/predaj.sh`** (25 Nov 2026, the maintainer: "Može 1 2 i 5"). Eight workflows
  commit to `main`; the mend of 24 Nov's lost hour was in **votes** only: three of the others had the check that let it pass
  (`git status -sb | grep ahead`), and three none. The script commits what is staged, rebases on the server's branch beside whatever is not staged, pushes, and then
  asks the server whether the commit is there: 0 only if it is, otherwise 1 and the run is red. `tests/test_predaj.py` takes each
  workflow's own commit steps and runs them against a server where another has changed the same files: the run must end red and
  start nothing; and no workflow may push any other way (but **osnova**, one push that fails aloud). The checkout is of
  `github.ref` in all of them. Written with nothing of this project in it, to go to `javni-uvid/osnova`'s tools.
- **The recordings are placed by a workflow of their own, snimci** (25 Nov 2026, the maintainer, to the conductor's
  recommendation with its cost: "Možemo sa tvojom preporukom"). While `arhiva` ran inside **votes**, the next hour's run waited for
  it, so a roll call listed just after a run had read the page waited 59 to 97 minutes more; with a new run every hour, of the
  thirteen asked for on the evening of 24 Nov (12:47 to 00:44 UTC) nine ran. **What it costs:** all thirteen would run now,
  about 22 requests to the Assembly each (counted from the code: the listings and sittings, the laws, the bills, the
  portraits, the offices, the members), so some 290 in the evening where there were some 200, a second apart as before and no
  more than the clock says. **The broadcaster's archive** is asked no more than it was: the same files, each tried at most
  three times, at most 120 frames a file; that evening 18 readings of five files, as the stale checkouts (mended that
  day) lost the count of tries, and it would have been 11 at most. **One writer a file:** snimci writes `arhiva.json` and
  `snimak/`, votes the rest (`videos.json`, `uzivo/`, which snimci reads); a day read by hand comes by a pull request. One snimci
  at a time; of those that wait the newest stays, the one that runs is never stopped. votes starts it after its commit,
  when a file waits to be placed (`arhiva --waiting`, nothing asked of anyone) or a day's record grew in that run. It starts
  **pages** only when a day's file changed.

## Changing convocation

The Fifteenth convocation was constituted on 17 November 2026. `config.CONVOCATIONS["15"]` (from 2026-11-17) and
the Fourteenth's end; both read the same listings and keep only their own dates. `config.CURRENT` is the newest
convocation with a law that has its final vote, so the Fifteenth becomes the current one by itself with its first
law, and the site never opens on a convocation with no MPs (17 Nov). Until then **votes** reads `config.NEWEST`
beside the current one each hour (its bills in procedure from 28 Nov 2026, no notes), and the "no roll calls" check applies to the
current one only. On 17 Nov the Assembly's listings of sittings and laws and its page of bills in procedure began
showing the Fifteenth only (the Fourteenth's 91 waiting bills are no longer listed); the files keep the Fourteenth's
data. **Its MPs before its first roll call** (18 Nov 2026, the maintainer's request; `members.py`, `pages_members.py`):
**votes** reads the Assembly's list of sitting MPs ("Aktuelni saziv", the Cyrillic page: the Latin one misspells some
names) into `data/<N>/members.json` for the newest convocation (`zailiprotiv members`; a page with far fewer rows keeps
the file). The site lists them on `poslanici-<N>.html` (party that put them forward, place, year of birth, the
convocations they were on a roll call of), linked from `poslanici.html`. One already on the site by roll calls is the
same MP unless the archive gives another year of birth (mp_years; one year off counts as a typo): their page says
they sit in the new convocation. A new one gets a page of their own (noindex, as any MP's page with no vote) under
the name written as the roll calls write names, a namesake's address getting the year after it; their search entry
is in `podaci.json`, so "Ko sada govori" matches them too. **Groups** (18 Nov 2026): not in the list's table, but its
form filters it by group (`?submitted=true&group=<value>`), so `members` reads each group's page and keeps the group
on each MP ("" for the form's "not members of a group"). The list goes group by group, largest first, then by name;
the pages and `podaci.json` (so the live page too) give an MP of the newest convocation their group there.
Left to do: give the Fourteenth its "archive" and archived "laws" pages once the Assembly publishes them; close
issue #7 once the Fifteenth is current.

- **The home page for a new convocation** (19 Nov 2026, shown to the maintainer before it went out). The headline is
  "Svaki glas i svaka reč iz Skupštine" (his choice of four). Since 23 Nov 2026 "Za ili Protiv:
  svaki glas i svaka reč iz Skupštine" (the maintainer's decision): Google titles the page by its h1, which had no name in it. While the newest convocation has passed no law
  (`newer` in `site.py`), a block right under the search, across the page (first on a phone): how many MPs and how
  many with no vote since 2012, the seats by group in the groups' colours (`site.GROUP_COLOURS`, the live page's
  hues: the second place the exception to "colour only for za and protiv" holds), the five longest on the floor by
  the recordings (three on a phone), the first sitting's agenda as the Assembly lists it, the ways to the MPs' list
  and the live page. What is the earlier convocation's wears "prethodni saziv" (the law that divided the chamber,
  the last adopted, the picked votes, "Varnice u sali", which moved below them), and a dashed box holds the place of
  the new one's first laws and of its replies and measures. All by rule; the block goes when the new convocation
  becomes the current one. Since 28 Nov 2026 the home page has no such block and its h1 is "Za ili Protiv: Skupština
  Srbije iz prve ruke" (`site.md`, "The home page as Skupština danas").
- **The new convocation on every page with a place for it** (19 Nov 2026, the maintainer's request). `newer15` in
  `site.py` (computed before any of these pages is rendered, and a global): the groups with seats, new MPs and time
  on the floor, the sittings as the Assembly lists them with their agenda, the days read from the recordings and the
  quick exchanges on them. The MPs' pages have its **tab first** (`macros.tabs`; a template that uses it imports it
  `with context`, since a macro imported without sees the globals as they were when first imported), the new
  convocation's list page wears the section's head and tabs, and **the menu's "Poslanici" leads to it** while it is
  the sitting one. `macros.newer_panel(part)`: on "Grupe" the groups' table and seats bar, on "Sednice" the agenda
  and the days, on "Varnice" the quick exchanges by the order of turns (the notes' replies, measures and harsh words
  come when the notes are counted for it: `pages_floor` still counts only convocations with laws), elsewhere in the
  Assembly's pages and on "Prisustvo" a line (with links until 25 Nov 2026, when its form was made lighter: `site.md`). It rides in `assembly_tabs`, so every page of that
  section has it. Gone when the convocation becomes the current one.
- **The new convocation's notes are counted before it has a law** (19 Nov 2026). `site.build` gives `pages_floor`
  the newest convocation's notes (brought from the bucket at build) ahead of the others', so "Varnice" opens on it
  once its notes hold a reply or a measure; its new MPs, on no roll call yet, get their names and pages from the
  Assembly's list (`extra`). The home page shows its counts in place of the dashed box, and a new MP's "Ukratko"
  has a tile of speeches in the notes. The newest convocation's notes are kept in the repository whole while it is not
  the current one (`transcripts.yml`), so the counts can be checked against them: the first sitting's two days hold
  no measure and no exchange of replies (read through: the reprimands in them are spoken of, none pronounced), so
  "Varnice" has no page of its own for it yet, and its panel there and the home page give what the notes do count
  (speeches, points of order, harsh words, who leads in each; `newer15.counted`, put into the panel's mark after
  the counting, since those pages are made during it).
- **The newest convocation's notes are asked for three times a day** (24 Nov 2026, the maintainer): the hourly **votes**
  asks **transcripts** only for `config.CURRENT` (14), so the notes of 19 November, up on the Assembly's page, were never
  read. **votes** now starts **transcripts** for `config.NEWEST` too, over every sitting with `--more`: the page is asked,
  and the notes read again only when it links a day the record lacks. No model's writing follows (a run over every
  sitting starts none).
- **The clock's runs read the current convocation, whatever number the clock names** (25 Nov 2026, found before the Second
  sitting). The counter's worker starts **votes** with convocation "14": with the Fifteenth's first law `config.CURRENT` is 15,
  and such a run would have read the Fourteenth alone, every hour, with nobody told. `scheduled` now means the current
  one; a run by hand is for the convocation it names. The first step (the sittings, the alert, the early commit) goes on when
  the newest is the current one, and its listing is not asked for twice.
- **What leads to "the MPs" leads to the sitting ones** (27 Nov 2026, the maintainer: "Dodatno pomeraj stvari da ukazuju na
  najnoviji saziv polako"; the places that still lead to the Fourteenth as if it were the present one were listed first, each
  with what it would show for the Fifteenth). The crumb "Poslanici" on an MP's page, their votes and their speeches (and so the
  BreadcrumbList search engines read from it), and the home page's "Nađi svog poslanika", led to `poslanici` (the Fourteenth by
  roll calls) while the menu led to the Fifteenth's list: now where the menu leads (`newer15.mps_page`), and back to
  `poslanici` by themselves when the Fifteenth becomes the current one. A new MP's page keeps "Poslanici › Petnaesti saziv".
  No words changed and no address; the built pages differ in these links only.
- **Two sentences made true again** (27 Nov 2026, the maintainer: "Idi sa tvojim predlozima", of the worker's proposals). The
  Fifteenth's list said "Glasanja i govori ovog saziva biće na stranicama poslanika od prve sednice na kojoj se glasa": its
  first sitting had five roll calls, none on a law, and the pages show votes on laws only. Now "Glasanja o zakonima ovog saziva
  biće na stranicama poslanika od prvog zakona." The quizzes' description and the areas' way to their quiz said "iz ovog
  saziva" of the Fourteenth's laws: now by rule (`pages_quiz`, `of_words`) "ovog" while the quiz's convocation is the newest
  (`common["newest"]`: the newest with a list of MPs, else `config.NEWEST`), "prethodnog" while it is the one before it, the
  words the home page already uses, else its name ("trinaestog").
- **The search box suggests the sitting MPs first** (27 Nov 2026, the same request). `podaci.json` listed every MP since 2012
  by name and the newest convocation's new MPs after them, and the box shows the first six names that match: 30 of the 250
  sitting MPs were not among them when their own surname was typed (five Jovanovićs, Nikolić Marko). Now the sitting ones
  (the Assembly's list, `member_rows`) first, then the rest, each part by name; no entry added or changed. The live page reads
  the same file and matches by name: with both orders over the real data its `Roster` gives the same groups and the same MP
  for every name, reversed name, surname and first two words of every MP.
- **Ostala glasanja: the roll calls that are not on an adopted law** (27 Nov 2026, the maintainer, of the conductor's
  proposal and its words: "Možemo sa tvojim predlozima"). The Fifteenth's first sitting had five roll calls, none on a law, and
  the site showed none: no convocation's roll calls but the final votes on adopted laws were shown anywhere. Now, by one rule
  for every convocation (`other_votes.py`): every roll call no adopted law lists among its votes, 1,336 of them (9th 139,
  10th 260, 11th 366, 12th 205, 13th 129, 14th 232, 15th 5), under the heading "Ostala glasanja" and the line "Sva glasanja
  osim konačnih o usvojenim zakonima: izbori i imenovanja, odluke, zaključci, autentična tumačenja i predlozi zakona koji
  nisu usvojeni, kako ih Skupština naziva." (some 64 of them are on bills not adopted or on interpretations of laws, so
  "not on laws" would be untrue). The subject is written once, on the sitting's page, with its counts and the Assembly's
  PDF; 172 sittings' pages gain the part and 57 sittings that adopted no law get a page (the 15th's first among them,
  linked from its panel on "Sednice"; the list of sittings names them by their count; a thin one stays out of the sitemap
  by the rule of 26 Nov). An MP's page has their latest ten with the subject, the rest on their "-glasovi" page, a row per
  sitting with the same vote in a row written once ("4, 5, 6.1: Za"), linked to the sitting's part: the subject on every
  row would have been 114 MB more of pages with the Cyrillic twins, this some 40 MB (MP pages 10.4, "-glasovi" 26.8,
  sittings 3.0, measured by rendering the parts over the real data), the largest "-glasovi" part 60 KB. They enter no
  count: presence, a group's line, agreement, the quiz, the numbers, rankings, feeds and the share picture stay on final
  votes on laws, and their "nije prisutan" is summed nowhere. The newest convocation's roll calls are read for this
  before its first law (`Sources.newest_votes`), a new MP's rows going to their own page (a name two members share, to
  neither).
- **An MP's page is open to search engines when it has something of the MP's own** (27 Nov 2026, the same proposal): a vote
  shown (on a law or another), a speech in the notes or a turn read from the recording; the same rule for every MP's page,
  the new MPs' too, which were all `noindex`. Of the Fifteenth's 193 new MPs, 42 had a turn in the recordings; with
  their roll calls shown, all 193. Sentences the first roll calls made untrue were changed with it: a new MP's page
  ("Glasanja o zakonima biće ovde od prvog zakona"; "nije ni na jednom poimeničnom glasanju ranijih saziva"), the
  groups' note ("Kako grupe glasaju o zakonima biće ovde od prvog zakona."), the sittings' note ("Ostala glasanja su na
  strani sednice; glasanja o zakonima biće ovde od prvog zakona."), the sittings' list's description ("na kojima se
  glasalo") and a sitting's foot when it has such roll calls ("… o amandmanima Skupština ne objavljuje poimenična
  glasanja").

- **9 Dec 2026, a bill scanned twice (the maintainer: "može A i B, i C kao sledeći korak").** The amnesty bill
  (011-4634/26) was filed as one scan with the bill twice: in Cyrillic, then in Latin ijekavian. The reader took the
  Latin memorandum whole as "reasons", with the statement of compliance, and found no constitutional basis; the batch's
  summary then had Latin inside the Cyrillic ("Javni tužilac i sud primjenjuju zakon"), ijekavian words and the
  students' call turned around. A: a summary in the wrong script or dialect is refused and asked again, then left for a
  person after `batch.TRIES` (`summaries.script_errors`: a word in two scripts, a Latin run of our own language, an
  ijekavian form; foreign names, Latin terms, quotes and "IУз"-like codes pass; 9 of 2,056 summaries had such a fault).
  The refusals are now saved, so the second request carries them (they were lost before). B (`READER = 5`): OCR's
  numerals are mended before a section's own words in small letters ("П. Разлози за доношење", "1. Уставни основ");
  the memorandum ends at the statement of compliance even in mixed scripts; the bill read a second time in the other
  script is not read again; "OBRAZLOŽENJE" is no longer taken for "razlozi". A scanned bill read as "reasons" alone
  by an older reader is read again. C, next: the chain's own reader and map (`lancanje/citanje`, layout-aware) in place
  of `pdftotext` and the rules over its text, once the map passes more scans.

- **9 Dec 2026, the chain's reader reads the bills (C; the maintainer: "uradi oba"; PyMuPDF's AGPL accepted).**
  `READER = 6`: `bills.read` first asks `zailiprotiv.citac`, the reader and map from the chaining trials
  (`lancanje/citanje`: `procitaj`, `redovi`, `sken`, `mapa`, kept under their Serbian names so the two can be compared).
  It reads each word with its look (bold, capitals, italics, a numeral before it, centred, its place in the line), from
  the PDF by PyMuPDF or, on a scanned page, from Tesseract's reading and the image (stroke width, slant, a line through
  it), and takes a heading only by its words and the line's look together. A section keeps its text without its
  heading; the first of each kind is kept, and a second document in the same PDF (the amnesty bill again in Latin)
  ends the reading. The older reader on `pdftotext`'s text stays, for a bill where the new one finds nothing.
  Measured before the change, section by section against the older reader: on the 54 bills of the trials the new one
  found every section the older did and 34 more (18 bills); on 25 bills of the Fourteenth drawn at random, none of them
  seen while the map was made, it first missed 5 sections the older found (headings "RAZLOZI ZBOG KOJIH SE PREDLAŽE
  POTVRĐIVANJE", "ОБЈАШЊЕЊЕ ПОЈЕДИНАЧИХ" misspelled, "Stvaranje finansijskih obaveza", "Procena potrebnih
  finansijskih sredstava", "РАЗЛОЗИ ЗА ДОНЕШЕЊЕ"); with the map's words widened it found all of them and 9 more. A
  second draw, 15 bills of the Ninth to the Thirteenth, also unseen: 8 sections more, one fewer after "Оцена потребе
  финансијских средстава" was added; the one left is the 2021 budget law's "funds", where the older reader had taken
  the funds' legal basis for the section.
  Scans take about twice as long (934 s against 413 s for 10 scans). Tesseract's more accurate models (tessdata_best
  4.1.0: srp, srp_latn, eng) are fetched in CI by `tools/tessdata.sh`, checked by fingerprint, and given in
  `ZAILIPROTIV_TESSDATA`; without them the reader uses the models Tesseract came with. Only bills not read yet, and
  those an older reader read poorly (`cli/assembly.py`), are read by it, so the summaries already written stay.
