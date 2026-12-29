# The site

Decisions about the site's pages, design, visitors' votes and search engines, moved word for word from AGENTS.md on
20 Nov 2026 (the maintainer's decision, so that an agent reads the rules and only the decisions of the part it works
on). **Keep it current:** a decision made or changed is added here, at the end of the section it belongs to, in the
same commit as the change. The principles and the rules of work are in AGENTS.md.

## The site

- **Static pages** (`site.py`, Jinja2), Latin script; Cyrillic from the documents is transliterated (a test checks
  none is left). **The Cyrillic edition** (13 Nov 2026; `cyrillic.py`) writes every page again under `cir/`, letter by
  letter back from Latin except what is Latin by nature (`KEEP`) and words where nj, lj, dž are two sounds
  (`_APART`: add to it when one is found); scripts' output is converted by `site.js`; share pictures and feeds stay
  Latin (the Rules' picture has a Cyrillic twin since 25 Nov 2026, below).
- **Design** (12 Nov 2026, chosen from three mock-ups): newspaper look, white page, Literata headlines (served from
  the site), colour only for "za" (blue) and "protiv" (orange), never for a group. The mark is the chamber as one arc.
  Neutral order everywhere: groups by seats then alphabet; names in Serbian order (`collate`). MPs are written
  "Surname Given" in lists and given name first where people search or say it (titles, the quiz, 17 Nov 2026).
- **One script of our own** (`static/site.js`): search and filters over `podaci.json`, stems for case endings,
  the Cyrillic observer, an MP's speech links. Pages work without it.
- **Pages:** laws by convocation (`zakoni.html`, `zakoni-<N>.html`), a page per law (`zakon/<slug>`), per bill in
  procedure, per area (`oblast/`), per sitting (`sednica/`), per week (`nedelja/`, `digest.py`, by rule), per
  convocation (`saziv-<N>`), per group and convocation (`grupa/<N>-<slug>`; a renamed group is followed by rule,
  `renamed`), MPs (`poslanici.html`, `poslanik/<slug>`), presence (`prisustvo`), Varnice (`replike`, `razmene`,
  `ko-najvise`, `varnice-svi`), "Skupština u brojkama" (`brojke`), downloads (`podaci.html`), method (`kako-racunamo`,
  a section per figure, linked from each label: keep it in step with any change to how a figure is computed).
  Feeds: new laws, bills, per area, per MP, weeks. A law's address is its title, current convocation first, so it
  never changes when an older one is added.
- **An MP's page:** opens with a card ("Ukratko", `mp_card.py`, 17 Nov 2026): a few facts, each one sentence with
  its number first and a link to where it comes from (presence, votes unlike the group's majority, speeches and
  hours at 130 words a minute, the longest speech, the busiest day, the three most frequent exchange partners,
  measures, harsh words, the most alike other group, distinctive words); a fact the data can't support is left out,
  not shown as zero. Then key votes (a rule: laws with a public name, then the most divided), votes against the
  group's majority, activity on the floor, what they say, quotes from debates, who they vote with. Every vote (for
  and against, by area and kind, by period and convocation) is on `poslanik/<slug>-glasovi` (`mp_votes.html`, the
  lists shared through `mp_macros.html`): those lists grow with every sitting and made the page 300 KB. **Speeches** (17 Nov 2026): the
  latest six sittings on the MP's page, every one on `poslanik/<slug>-govori` (by sitting and day, each speech a
  numbered link to its page in the notes; the links are kept short in the page and made whole by `site.js`). An MP
  with no vote on any list gets `noindex` and is left out of the sitemap. Same-person spellings are joined by hand
  in `data/mp_aliases.json` (candidates: names one letter or word apart that never appear in one vote).
- **One name, two people** (17 Nov 2026): an MP is known by the words of the name, so namesakes in different
  convocations became one MP (Aleksandar Jovanović of PUPS, 2020, and Aleksandar Jovanović Ćuta; two Nenad
  Mitrović). `data/mp_splits.json` (by hand, with the reason) renames the name in the convocations listed: to the
  name that person has elsewhere in the roll calls (`"as"`: "Ненад А. Митровић", "Наташа Ст. Јовановић"), or else
  with a mark, the year of birth the Assembly gives ("Александар Јовановић (1968)"); applied where roll calls and
  notes are loaded (`mps.split` in `site.load` and `site.load_transcripts`). The person of the newest convocation
  keeps the plain name and its address. Candidates come from **mp-years** (`mp_years.py`): every MP's year of birth
  (and town) in the Assembly's archive of convocations, compared across convocations (`data/mp_years.json`); a year
  off by one counts only with another town; two namesakes in one convocation are listed apart (the archive gives no
  father's initial, the roll calls do). Six names split on 17 Nov 2026; the check then found none left.
- **A father's initial stays with the given name** (17 Nov 2026): "Nenad A. Mitrović" is "Mitrović Nenad A."
  (`mitrovic-nenad-a`); until then the initial came first ("A. Mitrović Nenad"). An MP's earlier addresses (that
  order, and spellings joined by hand in `data/mp_moved.json`) are small pages that send on to the MP's, with its
  canonical address and `noindex`, as a bill's page does to its law's; `publish` keeps a canonical address a page
  names itself.
- **Downloads and share pictures in a bucket** (14 Nov 2026): every law's CSV, JSON and picture, MPs' pictures and
  `podaci/` would be thousands of files on the host; **pages** moves them out of the built site (`files-split`),
  makes the bucket behind `podaci.zailiprotiv.rs` hold exactly them (`files-upload`) and only then publishes the
  pages, which link there. Data are CC BY 4.0 (17 Nov 2026), said on the data page; code is MIT.
- **Hosting:** GitHub Pages at zailiprotiv.rs, behind Cloudflare's proxy; **pages** purges the cache after publishing.
  DNS is the maintainer's; DNS changes only with the maintainer's confirmation.
- **Read and worked without sight or a pointer** (20 Nov 2026, after a look at the site against WCAG 2.2 and NN/g):
  white text stands only on colours kept dark in both themes (`--za-on`, `--protiv-on`, `--uzdrzan-on`: the vote
  buttons and the chips of a vote cast; in the dark theme `--za` and `--protiv` are light, and white on them was
  2:1), and "uzdržan" as text has a grey of its own (`--uzdrzan-text`, 4.5:1 or more). On a phone the heading of
  a folded section of an MP's page is a button that says whether it is open (`site.js`, `.fold-btn`), so a keyboard
  and a screen reader open it too. Every page begins with "Preskoči na sadržaj" (`.skip`, seen when it has the
  focus). A new colour under text is checked for 4.5:1 in both themes.
- **The phone's menu and things to press** (20 Nov 2026; of a week's visits 83% were on phones, most on the
  Cyrillic pages): the menu's row is one line that fits, so its letters are as large as the row lets them be. On
  a phone the button reads "Glasaj" ("i ti" is `.wide-only`), which lets the letters grow from 13 to 15.5 px at
  360 px in Latin and from 11 to 13 px in Cyrillic (`4.3vw` and `3.55vw`, measured to fit from 320 px up: a new
  word in the menu means measuring again). The numbered links to speeches, the turns on the floor, the parts of a
  recording, the new convocation's links and the foot's links are 44 px high there (WCAG 2.5.5).
- **The search field never ends in nothing** (20 Nov 2026): the field on the home page and on "Poslanici" finds
  names and titles only, the search page the whole text, and of a week's visits almost none opened the search
  page. So the field's list always ends with "Traži u celom tekstu sajta" (the words go to `pretraga.html?q=`),
  Enter with nothing chosen does the same, and "nothing found" says what was looked through. The field is a
  combobox (arrows, Enter, `aria-activedescendant`). The two searches stay two until visits say otherwise.
- **Smaller things from the same look** (20 Nov 2026): the quiz's clock is stopped by a swipe or the wheel anywhere
  on the page, not only by a touch of the result (a time limit the reader can turn off, WCAG 2.2.1); on a phone a
  row of an MP's counts by convocation is a card with each count under its column's name (`.mp-floor`, `.th`),
  not a table dragged sideways; text is at most 42rem wide (about 88 letters; it was 46rem); a table's column
  that holds only a bar has a name for a screen reader. Left as they are, on purpose: the pale greys for "did
  not vote" and "not present" in a vote's bar (the numbers stand beside it in words), law titles as links with
  no underline in lists, and the home page's order on a phone (its parts stand on their own, so either order reads).
- **Offices in the Assembly, and its news** (20 Nov 2026, the maintainer's request: "the election of committee
  members, deputy Speakers and so on", each on the MP's profile; `offices.py`, `zailiprotiv offices`, run by
  **votes** each hour). Read from the Assembly's pages of its composition, not from the wording of its news: the
  Speaker (the biography, an MP's page with "Функција"), the deputy Speakers, the groups' chairs, every committee's
  table (председник, заменик председника, члан, заменик члана) and every standing delegation's (шеф, члан…), into
  `data/<N>/offices.json` for the newest convocation, each office with its page and the day first seen there (the
  pages give no day of election, and the site says so); the Fourteenth's committees and delegations once from its
  archive (`offices.ARCHIVE`). Committees' and delegations' own pages are read when their lists change, when a
  relevant news item is new, or weekly; the rest (five pages) every run. The news: the list on "Активности" (one
  page) into `data/vesti.json`, every item kept with the day first seen, `relevant` by a fixed rule on the title
  (elections, appointments, resignations, mandates, plenary sittings); new relevant ones are named in the run's log
  and summary. Shown: "Funkcije u Skupštini" on every MP's page, new or returning, by convocation, each linked to
  its page at the Assembly, in one order for all (the Assembly's own offices, groups, committees, delegations;
  chairs first); on the live page, the first line about the speaker. A name two MPs of the newest convocation share
  gets no office. The Assembly's own words, its masculine titles included ("predsednik"), as for every MP.
- **Offices of every convocation, with the convocation and the days where the Assembly gives them** (23 Nov 2026, the
  maintainer: "pozicije koje je poslanik držao … u kom sazivu"). The committees and delegations of convocations 9 to
  13 are read once from the Assembly's archive (`offices.ARCHIVE`, the same pages' shape as the Fourteenth's), and the
  Speakers and deputy Speakers of every convocation since 1991, with the days they took office and left it, from its
  own table (`offices.HISTORY`; a name matched by the MPs' key, titles taken off). The MP's page shows each office
  under its convocation; only the Speaker's and deputies' rows have days ("od … do …"), because only that table gives
  them, and the end only when it says it.
- **An MP's offices as small cards beside the portrait, the Government's too** (23 Nov 2026, the maintainer's choice of
  the look: "sitne kartice negde oko portreta", every office and not only the leading ones, the link on the office's
  own words). `office_cards.py`: one card an office however many convocations it was held in, with the convocations;
  the Assembly, the Government, the groups' chairs, then committees and delegations, chairs first; four shown, the
  rest folded with where it is from (the section "Funkcije u Skupštini" lower on the page went; `#funkcije` is the
  cards). The Government is from the Assembly's own decisions (`vlada.py`, `data/vlada.json`: every election of a
  Government, a member or a minister, and dismissals, 2012-2025; a list that can't be read whole is refused; the
  newest convocation's read weekly). The card says the year of each election; an end only when a decision dismisses
  (never the next Government's election: Ana Brnabić left before it). **A minister is an MP only when confirmed**, not
  for the name: the MP's mandate ended within 10 days of the election (32), or the year of birth is the same, looked
  up by hand in `data/vlada_isti.json` (20; another site only checks who is who, principle 2); Marko Blagojević is
  two people. The President of the Republic waits for a primary source.
- **The chair's measures, twenty to a page** (23 Nov 2026): read again (#133), the Eleventh's with the words around
  them came to 1.3 MB in Cyrillic, over `publish.check`'s limit, and nothing was published for an hour and a half.
  They are paged as the exchanges are (`replike-11-s2.html`), a measure linked on the page it stands on, the table by
  sitting on the first.
- **The page "Podrži" counted as the other uses** (23 Nov 2026, the maintainer: "dodaj trekere na donacije stranu da
  znamo ko kad klikće"): the way to it (the menu, the footer, the home page), opened, opened from the live page, the
  codes in view, a code's picture saved, the account copied, PayPal opened, each a sum per day (`podrzi.*`,
  worker/README.md). Who, and the hour, are not kept: principle 5 and the privacy page. The link in the day's mail
  stays one address for all and uncounted, as the privacy page promises.
- **One scale of letter sizes; a number beside what it is compared with** (20 Nov 2026, the maintainer's choice of
  points 1–5 of a look at the design against portals of this kind: TheyWorkForYou, ProPublica's Represent and its
  principles for news graphics, Stanford's credibility guidelines, GOV.UK, NN/g). A page had 16–24 sizes of
  letters, eight of them between 12.8 and 15.7 px; every `font-size` in `style.css` is now one of eight steps
  (`--t-1` … `--t-8`: 12.8, 14, 16, 18, 20, 24, 30, 36 px) or of three for titles and big numbers (`--t-h1`,
  `--t-d1`, `--t-d2`), and a test refuses any other (the menu's and the tabs' letters, sized to fit a phone's row,
  are the exceptions): a new size is a step added to the scale, not a number in a rule. "Skupština u brojkama"
  opens with its four numbers each beside the convocation before and over every convocation as columns from zero
  (`pages_groups.trends`), and the earlier convocations' group tables are folded. On an MP's card "no vote unlike
  the group's" says for how many MPs that holds (of those with ten such votes or more since 2012), and the count
  of votes for and against is a headline's size, no longer the largest thing on the page: for most MPs it tells
  them apart least. The home page's card of the law that divided the chamber has no quotes (they are on the
  law's page), so it is as tall as the headline beside it; on a phone the first sitting's agenda, the box that
  repeats "no laws yet", the earlier convocation's "Varnice" and the list of laws that divided the chamber are
  left to their own pages, and two picked votes follow the card's one (9.3 screens became 7.2).
- **Labels are black; blue and orange mean a vote** (20 Nov 2026, the maintainer's "sort out the rest" of the look
  at the design). The small labels over a block ("Novi saziv", "Novo"), the mark of the new convocation and the
  accent of "Varnice" on a law's page wore the orange of "protiv"; they are black. Left: a link under the pointer
  turns blue and the live dot is orange, and the groups keep their colours on the home page and the live page
  (the maintainer's exception of 19 Nov), where the blue of one list stands near the blue of "za".
- **The laws' list sooner on a phone** (20 Nov 2026): the convocations are one row that scrolls sideways (the
  page's own brought into sight by `site.js`), and the line to the quiz follows the laws that divided the
  convocation, so the list no longer begins at the foot of the first screen.
- **Who stands behind the site, and its corrections** (20 Nov 2026, after Stanford's credibility guidelines and
  the Trust Project's indicators): "O projektu" says who makes the site as far as is public (the organisation,
  the open code and data, no advertising) and lists corrections from `data/ispravke.json` (by hand: `date`,
  `text`, `url`, `where`; newest first; empty until the first). Who pays for it and the names of people are the
  maintainer's to write.
- **The groups keep their colours, the first list's moved from blue to indigo** (20 Nov 2026, the maintainer:
  the colours may be fitted to the rest, and the pages are better with what moves a reader). On the home page the
  blue of "Aleksandar Vučić - Srbija pobeđuje" stood a few degrees of hue from the blue of "za" right under it;
  it is now indigo (`--g-av`: #3730a3, #818cf8 in the dark theme), as far from "za" as the red of "Studentska
  lista" is from the orange of "protiv", and the three still differ in lightness for colour-blind readers. The
  live page wears the same (`--c-av`, `page.HEX`). "O projektu" says the project is independent (the
  maintainer's words); the names of the people behind it waited until 23 Nov.
- **The new pages looked at against the rules** (20 Nov 2026: `poslovnik-clanovi`, `u-proceduri`, a day of
  "Ko koliko govori", `varnice-svi`, the quiz; 320, 390 and 1280 px, both scripts and both themes). None is wider
  than its screen, each has six to eight letter sizes of the scale, no text is under 4.5:1. One page was changed,
  `poslovnik-clanovi`: each row's summary was underlined whole (three lines of underlined text a row on a phone)
  and the list opened on how the count is made. It now opens on its main fact (how many articles, which one
  most; rule 3), each count has a grey bar from zero against the most invoked (rules 4 and 5; grey, as a count
  is no vote), only the article's name is underlined, and an opened row doesn't say its first sentence twice.
  Left as found: on a phone the menu's links are 37-41 px high, the quiz's strip of numbers 34 px and a turn's
  "podeli" 16 px, under rule 7's 44 px.
- **The search page's use is counted, never its words** (20 Nov 2026, the maintainer's decision, before deciding
  on a search by meaning over the laws: Pagefind runs in the browser and nobody knew whether the search is used).
  `pretraga.js` adds to the counter's sums per day, each once per page: `pretraga.trazi` (a search run),
  `pretraga.prazno` (still no result two seconds after the last letter) and `pretraga.klik` (a result opened).
  The words searched for never leave the browser; the method page says so. Read in `GET /pregled` (`uses`).
- **More uses counted, each to answer one question** (20 Nov 2026, the maintainer's choice of four): the field on the
  home page and "Poslanici" (`pretraga.polje`, `-nema`, `-izbor`, `-ceo`: is the name-and-title search enough, or
  do people leave it for the whole text), a recording played on a day page (`sajt.snimak`: is "who spoke when" with
  the recording worth going on with), and a link from the site to the live page (`sajt.mikrofon`). Sums per day,
  once per page, never the words; the method page lists them.
- **The live page has its way on the site** (22 Nov 2026, the maintainer's decision; links from the site to it were
  taken 2 or 3 times a day, the other way 26 to 177). "Uživo" in the menu of every page, its dot red while a sitting
  is on (the same reading as the live bar, at the build). On the home page a strip in the live bar's place, under the
  search on a phone: while a sitting is on, who speaks now (read from the live page's state, as the bar); before
  one, its day and hour; after, the last day with its recording. On every other page, from the day before a
  sitting until it starts, the live bar with its dot grey: "Sutra (Danas) u 10 h: sednica Skupštine". The next
  sitting's start is the Assembly's listing of a sitting convened, or, for the next day of one going on, the
  notice's `pocinje` in `data/obavestenja.json`, written by hand from the Assembly's site
  (`pages_mikrofon.next_start`; since 25 Nov 2026 the sitting's own page says it, `continues`, `data.md`); the pages carry the hours and the script shows each part only in them
  (`data-show`). Each way counted by where it was taken (`sajt.mikrofon-meni`, `-pocetna`, `-najava`, `-traka`,
  `-poslanik`), to see after the 24 Nov sitting what brings people.
- **The phone's menu is a bar at the bottom, and "Uživo" is its middle** (23 Nov 2026, the maintainer's choice of three:
  "Uživo" was the fifth of six words in a row, 11 px high in Cyrillic at 360 px). Zakoni, Poslanici, the microphone
  (red, `--live`, while a sitting is on: as at the build, and, as that is hourly, the live page asked once a page from
  ten minutes before an announced start to 16 hours after it), Glasaj, and "Još" with the
  rest (a `details`, so it works without the script). It goes away whole while the page is read down and comes back at
  the first move up (tried on a page on the phone, against keeping the microphone and against standing always); 52 px,
  where the old row held 46 px at all times. The head is one row that scrolls away, so a page's own menu (`.page-menu`)
  sticks to the top. In the quiz there is no
  bar until it is answered: its answers stand there. Counted as before (`data-mik="meni"`). On a wide screen
  the menu stays on top, with "Uživo" as a button. The notes' pages keep their own head.
- **The family's look and links** (20 Nov 2026, the maintainer's decision: every site of Javni uvid has the same
  font and base colours, and links the others). The font, the page's base colours in both themes and the scale
  of letter sizes are no longer declared here: they come from `osnova/design/osnova.css` (the copy of
  javni-uvid/osnova's), and `style.css` only gives them this site's names (`--bg: var(--ju-bg)` and the like).
  They were this site's own values before, which the family took as its base, so no page looks different.
  The build serves the two as one `style.css`, the family's first (`family.stylesheet`), so a page still asks
  for one stylesheet; the version in `?v=` counts both. Every page begins with the family's bar (Javni uvid,
  then its sites, this one marked) and its footer has the family's block (the promise, a line on each site),
  written by `family.py` from `osnova/design/sites.json`; the notes' pages have the bar. On a Cyrillic page the
  links lead to the other sites' Cyrillic editions (`data-cir-href`, as for the live page). The live page
  (`live/`) is not changed here. A new site of the family shows after the next copy of `osnova/` and build.
- **The page of the Rules in a new form** (25 Nov 2026, the maintainer: "ulepšaj mnogo stranicu za poslovnik i vizuelno i
  po formi"; some 650 visits in the day of 24 to 25 Nov, mostly from phones, by links from the live page's steps).
  `poslovnik-clanovi` was one column of 16 grey blocks, 26.6 screens of a phone, with no way to find a term. Now: a
  field that looks through the terms and the articles (a number finds that article, not its mentions; `site.js`, one
  finder over several lists, `data-n`); an index of the terms in three parts (`deo` in `pojmovi.json`,
  `pages_floor.RULE_PARTS`; the file's own order), each with a mark drawn for it (`rules_icons.html`, lines in the
  text's colour); a retelling as a paragraph a sentence, the first larger, its numbers with a unit in bold, by one
  rule for every term (`pages_floor.retold`; a test joins the pieces back into the file's words); beside it, under it
  on a phone, each article as a row of its own that says how it begins and opens to its whole text. **Two voices, told
  apart by form:** the retelling in the page's letters, the Assembly's text in the serif behind a line, here only.
  An invoked article's row and the terms that rest on it lead to each other; twelve invoked articles stand first and a
  button shows the rest (a link to a row shows all, as before). The addresses `#pojmovi`, `#clanovi`, `#pojam-<id>`,
  `#clan-<n>` are as they were; a link to a part of the page no longer opens its first row. 19 screens of a
  phone, no new colour, no new size of letters. The first sentence says the article's text is "uz njega", not "ispod
  njega" (the maintainer left it to the conductor, the same day), as on a wide screen it is beside.
- **A finder's list hides what it leaves out, and says only what is true of it** (25 Nov 2026, the maintainer: "Daj ih",
  of two faults seen while the page of the Rules was made). On a phone "Prisustvo" laid its rows out by a rule
  stronger than `hidden`, so a search counted four and showed all 252: one rule now hides them in every such list.
  With nothing found every list said "Niko pod tim imenom među govornicima ovog saziva.", the sentence of the one
  finder of 13 Nov: it stays there (a convocation's "Varnice"; not "svi sazivi"), the laws say "Nema zakona za ovaj
  izbor." (as the home page's list of laws does), and a list with no sentence of its own (`data-none`) says the count, "Prikazano
  0 od 252".
- **A page opened anywhere but on the project's own hosts sends nothing** (25 Nov 2026, the maintainer: "Daj to
  lokalno"). In some seven hours Cloudflare counted 606 views at 127.0.0.1, agents' looks at built pages, more than
  zailiprotiv.rs itself had (512). The visits' script, the uses, the votes and the live page's sums ask
  `location.hostname` first, for `zailiprotiv.rs` and `mikrofon.zailiprotiv.rs` (the only hosts that answer with these
  pages: `www` and GitHub's address redirect). In the page and not in the build: a build that leaves them out has to
  be told which one is published, the published form is opened locally too (a comparison, the artifact), a saved copy
  would still send, and a local page would lack what they draw (the vote's box, the sentences on counting). The
  counter already refused what came from other origins; now it is not asked either. `publish.check` lets the visits'
  script through in that one form only (`publish.ANALYTICS`). A translating proxy's copy (`*.translate.goog`) isn't
  counted either.
- **The Rules' page has a share picture of its own, in each script** (25 Nov 2026, the maintainer: "Treba mi mnogo lepša
  slika kada podelim link poslovnika - koja je vezana za poslovnik"; of three he chose the book: "B / Može ćirilična
  slika / Ne smeta što je presečen samo ulepšaj i unapredi da bude vidljivije da je knjiga/poslovnik"). Until then a
  link showed the site's general picture, Latin on both editions. `rules_card.py` draws the Rules as an open book at the
  article on the reply (the term's first article and the one before it, word for word, going out of sight at the
  page's foot), with a question and our retelling beside the book, so that the two voices stay apart. It is drawn at
  build time from `data/poslovnik/`; its only numbers are the articles'. When an article the retelling rests on
  changes, the page has the site's own picture until it is written again. The mark's two colours are lightened for the
  dark ground; blue and orange are nowhere else. The Cyrillic page takes its own by `data-cir-content`
  (`cyrillic.py`): the first share picture in Cyrillic, the others stay Latin.
- **Lighter tops of the main pages, the first round** (25 Nov 2026, the maintainer: "Generalno trebamo očistiti dizajn
  matičnih strana od nepotrebnog cluttera isto kao npr u varnice koje su prepune samo na vrhu dosta zbijenih i nebitnih
  informacija"; after the proposal with pictures: "1 mozemo za pocetak izgraditi sva ova poboljsanja / 2 ide na dno / 3
  moze"). "Varnice" had become the new convocation's own page once its notes were read, and still had that convocation's
  panel on top (2,200 px of a phone) and it twice among the tabs. The panel stands there only until the notes are read;
  then its four numbers are tiles under the field, its quick exchanges (by the order of turns, with their rule) fold at
  the foot, and `#saziv-15` is the row of tabs. On the Assembly's other pages and "Prisustvo" the panel is one line that
  leads to the convocation's MPs (the sentence that it has no law yet is gone); on "Sednice" and "Grupe" it keeps its
  days and table. Its six buttons repeated the menu and are gone everywhere. Notes, RSS and the quiz's line stand after
  the lists; the caveat on absences stays whole above its list; "Ko koliko govori" says at the foot, with its rule and a
  link to the method, that the automatic reading may err (the maintainer's choice). On a phone: numbers two to a row, a
  face beside its name, a law's chamber beside its name, three faces to a list where five were ("Prva tri" in the rule).
  From the home page went the line under the field and two links of the new convocation's box, which repeated the menu.
  Where the content begins at 375 px: Varnice 3,012 -> 845, an earlier convocation's 2,739 -> 421, Zakoni's field 1,309 ->
  717, Nedelje 616 -> 337.
- **Lighter on a phone, the second round: the pages visits begin on** (25 Nov 2026, the maintainer: "mislim da jos dosta
  poraditi na lakoci dizajna i smanjiti visual overload sa tekstom i dugmadima itd", "treba vise se posvetiti
  optimizacijama za telefon"; of the proposal's five questions: "1 moze po predlogu / 2 moze / 3 sklopljen / 4 dobro / 5
  moze"). Fourteen days of visits: 82% on phones, a fifth or more in an app's own browser, so each page was measured at
  360 by 600 px in Cyrillic, and the pages where visits begin came first. An MP's page: no crumbs on a phone, the offices
  as rows (two, the rest and the earlier convocations' groups under "odakle je"), the quote whole and full width, the
  first four tiles and the rest under "Cele rečenice i kako je izračunato"; the same four and the same two for every MP,
  in the order they had (principle 1); a new MP's year, occupation and place are a line under the name. Its speeches: the
  last day open, an earlier day a row that opens. A day: the first sentence, the rule and "Automatsko čitanje može da
  pogreši" at the foot; the day's decisions stay, the summary's text is folded (the maintainer's choice, on a wide
  screen too) and the note that a model wrote it stays in sight under it. Speakers: a row each, time and share (a number
  never alone), ten and a button. The Rules: the row of parts that scrolled sideways is one row that opens and stays on
  top (the only way back on a page of 27 screens; the conductor, within "4 dobro"). Home: the live page's and the Rules'
  strips without their lines. What opens is a <details>: it works without the script. A wide screen is as it was but for
  the day's page; what is on a page twice, once for each width, is `.phone-list` / `.wide-li`, and `data-wide` folds
  stand open there (`site.js`).
- **Lighter on a phone, the second round: the menu's pages** (25 Nov 2026, the same answers; "4 dobro" for the convocations).
  On a phone the convocations are one row that opens, the convocation shown in it (`macros.conv_row`, the same links as the
  tabs, which a wide screen keeps), in place of a row of 700 to 1,350 px that scrolled without a sign; `#saziv-15` is the
  block of both. "Zakoni": the field before the laws, its chips and choices under "Prikaži", one chamber (the other two
  are in the list). The fifteenth's MPs: the table of groups after the list, "prvi put" not at each of 193 names.
  "Varnice": the lead at the foot, its four numbers without boxes. "Nedelje": four numbers in a row, the newest year
  open. "Sednice": the new convocation's days without a box. Buttons of 44 px. A wide screen is as it was (pixel by
  pixel); what opens is a <details> and works without the script.
- **What the second round moved on a phone stands so in the document** (25 Nov 2026, the conductor: sight and order must
  agree, rule 9). "Zakoni", the fifteenth's MPs and an MP's quote had been moved by the stylesheet's `order`, so the keyboard
  went another way than the eye; each now stands twice in the page, once for each width (`.wide-li`, `.phone-list`), in its
  place. The home page's parts are still put in order by the stylesheet on a phone, as since 13 Nov.
- **The Fifteenth's committees and delegations are read, and a body nobody was read of is said** (25 Nov 2026; the
  maintainer asked "Da li povlačiš nove informacije o tome ko će biti član kog odbora i delegacija itd", and the answer
  was no). The names on the bodies' pages are links to the MPs' pages since the Fifteenth; the reader wanted a bare name,
  kept nobody, and asked for every page again each hour. `offices.py` reads a cell by its lines of text now, whatever
  stands around a name. The name stays what an office is matched by: the link's number of the MP's page would need a
  list of numbers we do not keep, and no two of the Fifteenth's 250 share a name (two that do get no office, as before). A double surname
  is matched as the list of MPs is read ("ПЕТРОВИЋ - РОПРЕТ", `members.clean`), the archives' rows too.
  - **The list's "Број чланова" is the check.** A body whose page gives fewer members than listed is kept under
    `unread` in `data/<N>/offices.json` with how many are missing (one that gives nobody keeps the members read before), the
    pages are asked for again once a day, and **votes** opens an issue
    (one while it is open, as for an unread roll call; not a red step, which would hide the run's other faults under an
    hourly comment). The first run showed why fewer and not
    only none: Aleksandar Čupić was missing from "Одбор за права детета", whose cell of a member without a deputy the page
    never closes (the last one's ran to the table's end). More than listed is in the run's log only. Nothing read of the bodies for eight
    days is said too.
  - The bodies' pages are read when the lists change (a body, or a number), when a relevant news item is new, weekly
    otherwise. What was listed and when it was read are on lines of their own in the file: the workflow's commit passes
    over a change of "fetched" alone, and an uncommitted reading was made again every hour.
  - **The archives are read once more, one a run** (the conductor, the same evening). The old reader also passed over a row the archive breaks (a second `<tr>` inside
    the cell): a committee of the Twelfth listed with 17 members has 14 in our file, one of the Ninth one fewer than its
    page. The reader takes them now. A file without "listed" is read again (some 30 pages a convocation, a second apart); what
    was added is in the run's log. Rows are only added: were one to be lost, the file keeps its own, names it under
    `lost`, the run warns, and no other archive is read until that is looked at.
- **The phone's bar stays, larger, and turns to icons while the page is read** (27 Nov 2026; the maintainer: "Ne znam
  dodatno da li poboljšamo navigaciju na glavnom telefonu ako stalno držimo i uvećamo donji tab i damo drugu opciju za
  spuštanje tog bara?", then "Napravi nacrte / Ne bih zadrzavao izmenu, pustio bih je"; of the five drafts he named none,
  the conductor took the one they recommended, variant 4). The bar of 23 Nov went away whole while the page was read
  down. Now it is 60 px with its words (icons 24 px, words `--t-2`, `--t-1` under 360 px), always there; read down,
  it becomes a 44 px row of the same icons and the microphone sits in it, the words kept as the links' names; it is
  full again at the first move up, within 80 px of the top or 40 px of the end, with the focus in it or "Još" open.
  The page's room at the bottom stays that of the full bar, so nothing on the page moves when the bar changes
  (layout shift), and the foot is never under it. Where the reader's system asks for less motion it stays full and
  never changes; without the script it is full. No new words. The quiz keeps it away while its answers stand there,
  as before; the live page (`mikrofon`) has its own page and no bar, so nothing there changed. What was looked at:
  the drafts' pictures (`donja-traka/galerija.html`, the conductor's folder) and the built bar's at 360, 390 and 430 px
  in both scripts.
- **A law's groups read on a phone without a sideways swipe** (27 Nov 2026, the conductor, on a picture of the new bar:
  in "Kako su glasale poslaničke grupe" only Grupa, the bar and "Za" fitted 360-390 px; "Protiv", "Uzdržan" and
  "Nije glasao" were off the right edge of the table's sideways scroll, so a group that voted against seemed to have no
  number). On a phone each group is now a block: its name, its bar, then its numbers in a row, in the columns' order for
  every group, each with the column's own word ("Protiv 6  Nije glasao 1"); a column with nothing in it says nothing,
  as the cell was empty before. The words are hidden from screen readers (`aria-hidden`), which still hear the table's
  header, kept but not seen on a phone; the table's roles are written out (`role="table"`, `row`,
  `cell`, …), as some browsers forget a table whose cells are laid out as blocks. On a wide screen the table is as it was. Only this table (`group-votes`):
  an MP's votes by area and kind have the same columns and are left for a look of their own.
- **An MP's votes by area and by kind, the same on a phone** (27 Nov 2026, the conductor, after a law's groups): the two
  tables on an MP's page of votes had the same columns and the same fault, "Protiv" and the rest out of sight. They
  take the same form (`group-votes`, roles written out, the columns' words `aria-hidden`); by area, the words
  "Glasao" and "Njegova grupa" go before theirs too, in a row under the area's name, the area's "od toga … ugovora"
  stays on the name's line and the fold of laws voted against follows right under it, without the gap of its margin.
- **A section's pages as one switch, and the section marked** (27 Nov 2026, the maintainer, of three drafts: "Može 2
  prekidač za grupe/jezičke"; he had asked whether Poslanici, Grupe and Prisustvo, and Zakoni, U proceduri and Oblasti,
  could be under one address, and was answered that the addresses stay, as GitHub Pages has no redirect and the domain is
  young, and that the pages show the grouping instead). Those pages already shared their section's heading and a row of
  boxed buttons; the row is now one rounded switch with the page's own part filled, each part a finger high, on one
  line at every width, and Skupština's row (Nedelje, Sednice, Sazivi, U brojkama) is the same component. The names are
  the buttons' own; nothing else moves. The section a page belongs to (its template's `section`: zakoni, poslanici,
  skupstina, also on a law's, a bill's, an area's, a group's and an MP's pages, a sitting and a week) is marked with
  `aria-current="true"` in the top bar on a wide screen (underlined) and in the phone's bar, written into the page:
  the script marked the bar by the address, so Grupe, Prisustvo, U proceduri and Oblasti marked nothing and the top bar
  never did. Drafts and pictures: `zailiprotiv-dirigent\jezicci\`.
- **The phone's bar counted** (27 Nov 2026, the maintainer: "Stavi svakako tracker"). Before the bar changed only
  "Uživo" from it (`sajt.mikrofon-meni`, which the wide screen's menu sends too) and "Podrži sajt" from "Još"
  (`podrzi.klik-meni`, as the header's heart) were counted. Now each of its ways, as the other uses, a sum per day and
  at most once per page opened, nothing of who: `meni.zakoni`, `meni.poslanici`, `meni.uzivo`, `meni.glasaj`,
  `meni.jos` ("Još" opened), `meni.jos-izbor` (a row of it taken). The bar is only on screens up to 640 px, so these
  are taps on phones, with nothing about the device. **visits** prints them by day (`tools/uses.py`); read beside the
  phones' page views from Cloudflare (taps per 1,000 views). "Kako računamo" says so. A name the counter does not take
  is refused (400) and costs the bar nothing.
- **"Još" holds one row for the Assembly** (28 Nov 2026, the maintainer: "Pod tri tačke još je jako loše sortirano /
  Stvari za skupštinu trebaju biti vezane (u brojkama, nedelje, sednice, sazivi) isto kao zakoni što sadrže tri
  prekidača, tako i ovde / Glavni link nek se zove skupština"; "poslanicke grupe skloni iz jos, već postoje u
  poslanici"). The sheet had "Nedelja u Skupštini", "Sednice", "Poslaničke grupe" and "Skupština u brojkama" as rows
  of their own between Varnice and Pretraga. Now: Skupština (to "Nedelje", whose switch leads to Sednice, Sazivi and
  U brojkama, as the top bar's "Skupština"), Varnice, Pretraga, Podrži sajt, O projektu. The groups are a button of
  "Poslanici". The footer keeps its full list.
- **"Skupština" opens on the sittings** (28 Nov 2026, the maintainer: "Stavi da sednice budu početno obeleženo"): the
  top bar's and the sheet's "Skupština" lead to `sednice` (they led to `nedelje`), and the switch begins with it:
  Sednice, Nedelje, Sazivi, U brojkama.
- **"Sednice", the front of the Assembly's section** (28 Nov 2026, the maintainer: "Dodatno celu tu stranicu sednica
  ulepšaj"; of three drafts the conductor's worker built the one it recommended, B, as the maintainer wants no work held
  for a pick; drafts and pictures: `zailiprotiv-dirigent\sednice-lepse\`). The page was a line, the convocations, then
  hundreds of rows of the Assembly's full titles, with its three numbers at the foot. Now: on top the latest sitting, by
  one rule for any convocation (`pages_lists.lead`: of the newest convocation's sittings as the Assembly lists them, the
  latest begun, a page that gives no day counting as begun; else the newest with roll calls), with its convocation, its
  short name (`pages_mikrofon.label`: "Deseto vanredno zasedanje"), its span and tallies, its days read from the recording
  (a day page each; the day summary's title where one was written, with the day pages' own sentences that a model wrote
  it, by source) and its agenda folded. It takes the place of the newest convocation's panel on this page when it is that
  convocation's sitting, and carries its `#saziv-N`. Then each convocation: its three numbers under its heading (the same
  three for every convocation; they were the current one's alone, at the foot), and its sittings folded by year as
  "Nedelje" folds weeks (the newest year of the newest convocation open; on a wide screen all open), each a row of its
  short name and "date · zakona · protiv". The full title stays on the sitting's page. No new sentence.
- **"Sednice" as cards: the latest sitting's card, its days folded in it** (28 Nov 2026; the maintainer, of the first
  look: "I dalje mise uopšte ne sviđa / Samo tekst je tu i skloni taj velik opis o AI"; of three directions, "kartice mi
  se dopada"; of three ways of them: "Voleo bih da npr možemo info kao A i onda da proširimo da vidimo sve dane iz te
  sednice"; galleries in `zailiprotiv-dirigent\sednice-lepse\runda2`, `runda3`). The latest sitting (`pages_lists.lead`,
  the rule of the first round) is one dark card, as the day page's "Sažetak dana": its own summary where its days have
  summaries (`tools/sazetak_sednice.py`, `summary_of`): title, the short text, the paragraph folded under "Ukratko"; its
  numbers as pills (days, speakers, time at the lectern, laws with for and against summed over them, or other roll
  calls); its five longest speakers with their portraits and time; its time by list as one bar in the live page's
  lists' colours, the lists with no colour of their own one part, "ostali", and a key naming each; for a sitting with
  laws the chamber of the one most voted against, as on the sitting's page; and its agenda folded. Model-written text is
  marked "Napisao AI model" beside the site's "Kako računamo" link to the day summary's section (the long sentences went:
  "skloni taj velik opis o AI"; a sentence of its own on the method page was refused: "Ne, stavi samo kako računamo i
  link"). At the card's foot "Dani sednice" with their count and a small column per day folds the days (`floor_card`):
  each its date, its summary's title, its time by list as long as the day was against the sitting's longest, its three
  longest speakers, and a way to its day page; open beside the card on a wide screen (`data-wide`), open on a phone
  while the sitting is on, since a reader comes then for today. Any other sitting whose days were read from the recording
  (`own_days`: the Assembly's listing, each from its start to the next) opens its days the same way under its row; the
  rest are rows of their short name, date and pills. A link to a day (`#dan-<date>`) opens its fold: `site.js` opens
  every fold around a link's target, not only a target that is a fold. The sitting's page shows its summary too. No
  "decisions" count: a day summary's decisions include each ruling on a point of order (22 on 25 Nov).
- **A fold a link leads to opens as the page is read** (29 Nov 2026, the conductor, the maintainer: "Uradi"; **visits**:
  an area's page on a wide screen good in layout shift in 70% of 43 loads, its list of laws in 52%). A law's and a bill's
  "prati oblast mejlom" lead to the area's `#prati`, and `site.js` opened that fold after the first paint, so the list
  below it moved down 244 px: measured on the published page, 0.151 at 1280 px and 0.120 at 1440 in nearly every load
  (one in five escaped the race). A small script right after the fold (`opens_on_target`) opens it while the page is
  read, when the address's target is the fold or inside it, before anything below it is drawn: 0.004 and 0.003, all of
  it the font settling. The same on every page with "Prati mejlom" (an area, a law, a bill, a sitting MP) and on the
  sittings page's days (`#dan-<date>`); `site.js` still opens a fold on a later change of the address. Without the script
  the fold stays closed, as before. Not the cause, measured: the font arriving late (the fallback's measures match, 0.004
  with it held back 3 s), and the folds that stand open on a wide screen (`data-wide`; "Sednice", "Nedelje", at most 0.002).
- **The home page as "Skupština danas"** (28 Nov 2026; the maintainer, of the analysis and three proposals in
  `zailiprotiv-dirigent\pocetna\` (`ANALIZA.md`, `galerija.html`): "1 možemo sa tvojim predlogom / 2 A / 3 važi / 4
  dobro", that is proposal A with B's row of doors, A's title, A's new sentences, and the mail as a link). What was
  measured (**visits**, 30 days, and the counter's sums): the live page had 55,700 views and the site 21,100, the home
  page some 26% of the site's; a sitting's hour up to 5,590 views, a quiet one 10 to 70; the home page's live strip the
  most taken way to the live page (399 on 24 Nov); its search field used 18 times in 13 days; its support card once in
  six days; none of the 124 subscribers to the day's mail from the home page, which had no invitation; and the newest
  content (the sitting's and the days' summaries) not on it, its "latest adopted" from 31 Aug. It was 7.9 phone screens
  with four lists of laws and "Varnice" twice. Now, in this order: the live page's strip (on a phone without its two
  small lines, as since 25 Nov); the title, h1 and `<title>` "Za ili Protiv: Skupština Srbije iz prve ruke" with the
  line under it; the latest sitting as the card of "Sednice" (`pages_lists.lead`, its rule; its days open while a sitting
  is on); what comes next, each only when it has something to say (a sitting convened, the bills that wait with the
  vote, the quiz: no tile says "0"); the day's summary by mail in the live page's own words, a link to its form
  (`#mejl`), so the home page takes and keeps nothing; the site's parts as four doors, "Delovi sajta" (Poslanici with
  the convocation's MPs, Zakoni with the count since 2012, Varnice, Poslovnik, which takes the place of the Rules' strip
  of 25 Nov); support in one line. 4.5 phone screens (4.7 in Cyrillic). Gone to their own pages, a door or the menu
  away: the search field (the header's search stays), the law that divided the chamber, the lists of laws ("Zakoni"),
  the picked votes, "Varnice" twice, the new convocation's box (its seats and speakers are on "Sednice" and its MPs'
  page), the support card. **Between sittings** (`site.quiet`, `QUIET_DAYS`): more than 14 days after the latest
  sitting's last day (read from the recording, else the day it began) and none on, what comes next stands above the card,
  which is shorter (title, numbers, three faces, the bar; no summary's paragraph, lead law or days). Two weeks, as a
  sitting's own days can lie five days apart (the Fifteenth's first, 19 and 24 Nov) and its card must not shrink between
  them, and past two weeks it is no longer what is new; the same rule for every convocation. The counted uses stay: the
  strip's `sajt.mikrofon-pocetna`, `podrzi.klik-pocetna`; the mail card and the convened sitting's tile lead to the live
  page and count as any other link there (`sajt.mikrofon`). The live service takes nothing from the home page (its
  footer links to it). The stylesheet's rules for the old page's parts went, with the order rules of 13 and 20 Nov that
  rearranged it on a phone (the document's order is the order seen, rule 9); with them went one that hid every
  `.hc-agenda` on a phone, so "Sednice"'s "Dnevni red" no longer opens to nothing there. No new sentence but those
  approved: "Kviz", "{n} poslanika, {convocation} saziv", "{N} zakona od 2012.", "Šta znače kvorum, replika, opomena
  i hitni postupak.", "Delovi sajta".
- **The home page has no note at its foot** (28 Nov 2026, the maintainer: "Izbaci ovaj višak teksta", of the paragraph
  "Glasovi su iz poimeničnih rezultata… sažetke i preglede rasprave piše AI model i tako su označeni."). What it said is on
  "Kako računamo" and by each thing itself (a law's source, the summary's mark "Napisao AI model").
- **Nothing the keyboard reaches under the phone's bar; no field that makes iOS zoom** (29 Nov 2026, the conductor, of
  the phone checklist, `zailiprotiv-dirigent\slicni-sajtovi\PRAKSE.md`; plain failures of a rule, no look changed).
  Tabbing at 390 px through ten published pages (home, Zakoni in both scripts, Sednice, a day, an MP, a law, the
  Fifteenth's MPs, Oblasti, Nedelje) left 6 to 20 links a page wholly under the bottom bar (WCAG 2.4.11); on a phone
  the page's `scroll-padding-bottom` is now the bar's height and the microphone's circle over it, and none is (the same
  ten pages from **pregled**). The selects of Zakoni, the MPs' list and a law's roll call were 13 to 14 px, and iOS
  zooms a page when a field under 16 px is touched; on a phone every select is 16 px (`--t-3`), the inputs were already.
- **Reading text 18 px on a phone, side lines 14, nothing under 14** (29 Nov 2026, the maintainer: "2 da", of the phone
  checklist, `zailiprotiv-dirigent\slicni-sajtovi\PRAKSE.md`: Apple 17 pt, GOV.UK 19 px; the site's running text was 16
  and much of what carries data 12.8). Up to 640 px the scale's steps are remapped, so every rule keeps its step: 16
  becomes 18 (`--t-3`, and the body), 12.8 becomes 14 (`--t-1`); 14 stays for side lines, the larger steps stay. The
  same in the live page's own scale (`live.css`), and on a phone a speech's subject, a step of the day and a chip's
  text, read rather than side lines, are a step up. A field keeps the family's 16 px (`--ju-t-3`): over iOS's line,
  and its hint still fits. Measured at 390 px in Cyrillic on the pages **pregled** built: characters under 14 px from
  1–32% of a page to 0 on all seven (home, Sednice, a day, an MP, a law, Zakoni, the live page); running text at 18 px
  (a law's page 20,457 characters at 18, none at 16); what is still under 16 is the 14 px of side lines (pills, a
  row's meta line, the doors' lines). Pages grow 3–7% (home 4.4 → 4.5 screens, a day 9.7 → 10.1), the texts' pages
  more (a law 16.6 → 19.3, "Kako računamo" 24.6 → 29.8). Twenty-one page types looked at in both scripts: nothing wider
  than the screen, nothing wrapping badly. The mail is not changed.
- **Direction A: the numbers first** (29 Nov 2026, the maintainer: "1 može tvoja preporuka", of the analysis of similar
  sites, `zailiprotiv-dirigent\slicni-sajtovi\`; learned from the UK Parliament's votes, 102 / 291 at the top, and C-SPAN's
  bar of the Senate). The latest sitting's card, on the home page and on "Sednice", begins with its numbers, its time by
  list and its faces, then its title and summary: in the document, so sight and order agree (rule 9). On the home page
  its title is smaller than the page's (24 px against 30 on a wide screen, 20 against 24 on a phone), and on a phone the
  h1 is two lines in either script and the line under it is not shown. A law's page has its result right under the
  title ("130 za · 40 protiv"), then who voted against, then the chamber, then the official title, the other names, the
  summary, "Prati mejlom" and the facts (adopted, procedure, debate, share against, area); a law with no roll call says
  so there, as before. Nothing is left out. The same order for every law and every sitting: one with no law (the
  Fifteenth's first) shows its other roll calls among the numbers, as before. Pictures:
  `zailiprotiv-dirigent\slicni-sajtovi\gradjeno\b-posle`.
- **A sitting's days as rows of results** (29 Nov 2026, the maintainer: "1 može tvoja preporuka", with C's day rows from the
  analysis of similar sites; learned from Flashscore and Abgeordnetenwatch's list of votes). Each day of a sitting is a
  row: the date as a block in front (the day's number large, the month under it; a screen reader hears the whole date),
  then the day summary's title, its time by list as long as the day was against the longest, its three longest
  speakers' faces, its time and how many spoke; the whole row leads to the day page. One macro (`macros.day_rows`) on
  "Sednice" (in a sitting's fold), in the home page card's fold, and on "Ko koliko govori", whose list of days was dates
  and counts in a line (it now has the cards' styles and, under the titles, "Napisao AI model"). The day page has no
  list of days. No new words: the month is the date's own. The home page's next tiles and doors no longer widen the
  page with a larger browser text (`minmax(min(100%, 15rem), 1fr)`, `minmax(0, 1fr)`). Pictures:
  `zailiprotiv-dirigent\slicni-sajtovi\gradjeno\c-pre`, `c-posle`.
- **A law's chamber is one picture and one link** (29 Nov 2026, the maintainer: "3 može", of the phone checklist: WCAG
  2.5.8). `site.js` made each of its 250 seats a link of 8 by 8 px to its MP (250 tab stops; on a phone a finger could
  not hit one, so a tap opened the list instead). Now the chamber and the words under it ("Kako je glasao svaki
  poslanik", the roll call's own title) are one link to that roll call (`#glasovi`), which it opens: one tab stop, 222 px
  high; a screen reader hears the picture's text ("130 za, 40 protiv, od 250 poslanika") and the words. The seats keep
  their colours by vote and, under a mouse, the MP's name, group and vote above the key ("Svako sedište je jedan
  poslanik: pređi mišem."); every MP's vote and page are in the roll call, as before. Without the script the link still
  leads to the roll call. Gone: the sentence "Dodirni salu za spisak poslanika po glasu.", which the link replaces.
- **The reader's theme** (29 Nov 2026, the maintainer: "4 može"; the words his to see after, as he let this build's go in:
  "Može bez mog odobrenja za rečenice"). The page follows the device as before; in the footer of every page "Tema:
  Svetla · Tamna · Kao na uređaju", three buttons a finger high, the chosen one pressed (`aria-pressed`). The choice is
  kept in this browser only (`localStorage` "zip.tema", as the ballot keeps its own), sent nowhere, and set on the
  root before the first paint by one line in the head (`data-theme`), so nothing flashes or shifts (measured: the
  first frame's background is the chosen one, layout shift 0). Every dark rule of the site is written for it: the
  system's dark unless the reader chose light, and dark whenever they chose dark (the family's pattern in `osnova.css`),
  also in the cards the day pages take from the live page (`pages_govornici.themed`, the site's copy only). Without the
  script the control is not shown and the page follows the device. **The live page is not changed** (the maintainer:
  "Za mikrofon se suzdrži"): it follows the device, it is another host, so a choice made here does not reach it, and
  the site's copy of it (`mikrofon`) follows the device too. "Politika o privatnosti" says the choice stays in the
  browser.
- **No sentence about AI beside a text, only the link** (28 Nov 2026, the maintainer: "Skloni 'napisao AI model' od svugde i
  ostavi samo kako računamo", then "Skloni od svugde duge rečenice gde pominješ AI i samo stavi link taj"). The mark
  "Napisao AI model" went from the sittings' and the home page's cards, a sitting's page and "Ko koliko govori"; only the
  "Kako računamo" link stays there (`#sazetak-dana`). Beside a law's and a bill's summary, a law's debate, an MP's
  overview and quotes, the quiz, the bills in procedure, a day page's summary and a speech's automatic transcript the
  words that said a model wrote it (and which) went, and the rest of each note stays: whose assessment it is, that it
  may err, that it is no quote and what the official text is (principle 6), each with its "Kako računamo" link
  (`#sazetak`, `#rasprava`, `#iznosi`, `#drugi`, `#glasaj`, `#sazetak-dana`). Two notes that said a rule, not a model,
  found something lost "ne AI model" / "bez AI modela". The outside voices' note says when they were gathered
  ("Prikupljeno …"). Unchanged, as they are the explanation: "Kako računamo" (which model writes what), "Podrži" (what
  the money pays for), the downloads' line. The live page and the mail are not changed (the maintainer does them
  later); the day pages still show what the live page's own words say of a step or a speech's subject.
- **The home page's blocks have headings** (29 Nov 2026, the conductor, from the phone worker's look at the page with a
  screen reader). After the h1 every block has an h2 in the look it had: the sitting card's title; "Sazvano", "U
  proceduri", "Kviz" and "Sažetak dana na mejl", their kickers until now; "Delovi sajta" and "Podrži sajt" for the
  doors and the support line, for screen readers only. Read with the accessibility tree in both scripts: one h1 first,
  then h2s in the order seen. No new words.
- **The quiz waits for the reader** (29 Nov 2026, the maintainer: "5 Može", asked whether what moves by itself should
  wait). After a vote the law's result was shown and the quiz moved on after 4 s, with a running line, unless the
  reader touched, scrolled or asked for less motion (13 and 20 Nov 2026); arriving with a vote from the home page's
  buttons started the same clock. Now nothing moves by itself: the result stays, the focus is on "Sledeći zakon" (or
  "Vidi rezultat"), and that button or a law's number in the strip moves on. The counts of the steps (`kviz.*`) are as
  before. The live page's own moving parts wait for the work on it with the maintainer.
- **"Kako računamo" written short** (29 Nov 2026, the maintainer: "Pravi skraćivanje u našem klaudu ovde", written by hand
  in the session, no model run). The page held 34 paragraphs over 8 lines and 78 sentences over 25 words at 390 px; now
  1 and 10 (the word list of "teške reči", its own line now, and a few enumerations the counter takes for one sentence).
  The same rule as for the model's texts (`duzina`): a sentence up to 25 words, a paragraph up to 5 sentences, lists
  where a sentence enumerated. Nothing added or dropped; every anchor, link and number as it was. A paragraph that
  repeated its own opening ("Reči kao što su …" twice) is mended.
- **The time pills say what they measure** (29 Nov 2026, the maintainer: "2 važi za oznake vremena"). A sitting's time at
  the lectern, a speaker's time under a face, a day's row and the count of other roll calls carry a `title` and the same
  words for a screen reader, nothing more on the page: "Vreme dok je ime govornika u potpisu prenosa, zbir za celu
  sednicu.", "Vreme dok je ime govornika u potpisu prenosa.", "Glasanja koja nisu o zakonu: izbori, imenovanja,
  odluke." (Cyrillic by the converter). "… govornika" and "… dana" are left as they are.
- **The row of faces fits a phone; the keys of vote words in plain numbers** (29 Nov 2026, the maintainer: "1 moze po
  preporuci", and of "uglavnom isto: od 75%": "ovo mi je svakako nejasno"). Under 640 px the faces of a sitting's card
  (home, Sednice) are a list: a face with its name and time beside it, two columns where a name fits (the columns in
  rem, so one at larger text), names breaking only between words, the fifth face left out; nothing scrolls sideways.
  The keys of "Sa kim glasa isto" and of the areas' words (method page, an MP's page and votes page) say "od svakih
  100" with both ends of each step, as the code computes them (`leaning`; the agreement table's thresholds).
- **Groups' full names** (29 Nov 2026, the maintainer: "Možemo sa punim imenima gde ima smisla i ne zauzima puno"). Read
  once from the Assembly's page of each convocation's groups (9th–15th; a page lists the groups as they were at the
  convocation's end) into `data/group_names.json`, with the source. A roll call's label is joined by hand to the
  name it abbreviates or begins: initials alone mislead (SPS and SDPS of the same words). The labels no name on the
  page fits are listed as `unread` and keep their label alone. A group's page has the full name as its title and
  the label beside the convocation under it; the list of groups and a law's table of groups give it as
  `<abbr title>`, and the first "PG" of that table as "Poslanička grupa": nothing grows wider on a phone.
- **The keys of vote words, simpler** (29 Nov 2026, the maintainer of the "od svakih 100" keys: "3 tek sad je
  komplikovanije"). The method page says in one sentence what is counted, then a two-column table of the word and its
  percent range, "do ispod" only where an edge would fall between two rows; the areas' key gives the steps toward
  "za" and one line "isto tako prema protiv". An MP's page and votes page keep a short note and the link.
- **"O projektu" and "Podrži", shorter** (29 Nov 2026, the maintainer: "Pravi skraćivanje u našem klaudu ovde").
  Sentences of 25 words or fewer, paragraphs of eight lines or fewer at 390 px; the players and recordings an item of
  their own. O projektu: 3 long paragraphs and 5 long sentences before, 1 and 0 after (the one left is a correction's
  record, kept as written). Podrži: the one long sentence split; its three "long paragraphs" are the payment codes.
- **The Rules' retellings, shorter** (29 Nov 2026, the maintainer: "Pravi skraćivanje u našem klaudu ovde"). Our own
  explanations in `data/poslovnik/pojmovi.json` have no sentence over 25 words (18 before), the meaning kept: a list
  split into sentences, never into examples (the warning's grounds stay all of them). The Assembly's articles beside
  them are word for word and stay as they are; they hold the 85 long sentences left on the page.
- **O projektu keeps "inače na klik"** (29 Nov 2026, the maintainer: "4 da"). The shortened item on the players had
  dropped it; a link to a shared speech starts by itself only where the browser lets it, and otherwise waits for a
  click. That is a promise under principle 5, so it stays said.
- **The warning's retelling follows Article 109 whole** (29 Nov 2026, the maintainer: "3 da"). It had left out
  "odnosno ometa govornika, ili na drugi način ugrožava slobodu govora"; that ground is now said in the Rules' own
  words, in a sentence of its own, and the next ground (addressing another MP directly) in the one after it.
- **Politika o privatnosti, shorter** (29 Nov 2026, the maintainer: "1 da", of the proposal paragraph by paragraph).
  No sentence over 25 words (13 before) and no paragraph over eight lines at 390 px (7 before): sentences split,
  long paragraphs made two. Nothing promised or kept changed; "Čita ih samo da bi poslao mejl." stays said of
  following, in a sentence of its own, as the maintainer asked.
- **No "Sa kim glasa isto"** (29 Nov 2026, the maintainer: "Iskreno šta i dobijamo tom tabelom ili informacijom samo
  neki random info, sklonimo to"). The MP's page has no table of how often the MP voted as each group's majority, nor
  its menu entry; the method page no section on it nor its key. The computation stays (`site.py`, `agree`): the card's
  fact "najsličnija od drugih grupa" uses it, on the MP's page and the live page's sheet; it now links nowhere, and
  the card's section on the method page says how it is counted. Whether that fact goes too is the maintainer's to say.
- **The MP card says only agreement with the MP's own group** (29 Nov 2026, the maintainer: "Može se skloniti / Bitno mi
  je samo koliko glasa isto kao svoja grupa"). The fact "N% glasova isto kao većina grupe X: od drugih grupa,
  najsličnije" is gone from the card and from the live page's speaker sheet, and so is its computation (`agree`) and
  its line on the method page. What stays is the card's existing fact on votes unlike the own group's majority
  ("N glasova drugačijih od većine svoje grupe, od M glasova za, protiv ili uzdržan"), the same rule for every MP; no
  new sentence.

## Design rules

What the pages keep to, from the looks at the site against WCAG 2.2, NN/g, GOV.UK, Stanford's credibility
guidelines, the Trust Project, ProPublica's principles for news graphics and TheyWorkForYou (20 Nov 2026, the
maintainer's request that they be written down "for now": they are working rules, changed as visits and readers
show otherwise, unlike the six principles above). A change to a page is checked against them.

1. **One scale of letter sizes.** A size is a step of the scale (`--t-*`); body text is 16 px; grey is for what is
   secondary. A test refuses a size outside the scale, on the site and on the live page.
2. **Colour means a vote.** Blue is "za", orange "protiv", and nothing else wears them (the exceptions are
   listed above). White text only on colours dark in both themes; any text 4.5:1 or more.
3. **The most important first.** A page says what it is and gives its main fact in the first screen; then the
   reasons, then the details and documents. The home page shows what the site holds by a few examples and
   leaves the lists to their own pages ("do less").
4. **A number never stands alone.** It has what it is counted of, something to compare it with (the convocation
   before, the half of MPs, how many others the same holds for), and a link to how it is computed. The largest
   thing on a page is what tells its subject apart, not what is the same for most.
5. **A trend is drawn, a table is kept.** Where the point is how something changed, columns or bars from zero
   come first, in black and grey, and the table follows (folded when long). No chart without its numbers.
6. **Asked after it is shown.** The visitor votes after what the law changes; a question never precedes what is
   needed to answer it.
7. **The phone first.** Four visits in five are on phones, most on the Cyrillic pages: every change is looked at
   at 320 and 390 px in both scripts, no page is wider than its screen, things to press are 44 px high, and a
   list shows its first rows and a way to the rest.
8. **Everything can be checked.** Each figure links its source and its rule; what a model wrote links to "Kako računamo",
   where how it is written is said (28 Nov 2026, below); what was
   corrected is listed. No rating of an MP and no ranking by preference (principle 1).
9. **For every reader.** Keyboard and screen reader reach everything; nothing moves by the clock that the reader
   cannot stop; the visitor is not addressed as a man or a woman.
10. **Measured, then changed.** Visits and the pages' speed are read before a change to how a page is laid out,
    and after it.
11. **What moves a reader stays** (20 Nov 2026, the maintainer: the pages are better with what draws a reader in).
    Faces, names, a speaker's clock, a sentence said in the hall and the groups' colours are kept where they
    lead into the page, and a tidier look is no reason to take them out. The groups' colours are an exception to
    rule 2 on the home page and the live page only: each hue stands apart from blue and orange (the first list's
    is indigo for that reason), the same hues on both pages, a key always names them, and they differ in
    lightness for colour-blind readers. They follow the same rules as everything else: the same for every group
    (principle 1), no judgement in the words beside them, and never the only way a fact is told. Widened on 28 Nov 2026 (the
    maintainer: "Širi ih generalno, nema potrebe da generalno toliko se bojimo boja"): the lists' colours are on
    "Sednice" too, and the site need not be so afraid of colour; the same rules hold wherever they go. Since 29 Nov 2026 (the
    maintainer: "Može B za boju", "Može prva") the lists' colours are a ladder of lightness by seats: the list with most
    seats in the newest convocation darkest, the next lighter, the rest ("ostali") lightest, each in its own hue (light
    #c80543 Studentska lista, #804cfd Aleksandar Vučić - Srbija pobeđuje, #0f9e8f the rest; dark #fd1d5a, #a491fe,
    #1bdbbc). Each holds 3:1 as a bar on the dark card and on the page (the first list's old indigo had 1.87:1 there), and
    they stay apart for protanopia, deuteranopia and tritanopia (at least 23.9 ΔE2000, simulated; the old ones fell to
    12.8). No list's colour is text. The order the colours were chosen for is `page.LADDER`; the build warns when the
    seats no longer follow it (`site.ladder_holds`), and the colours are then chosen again by the same rule. The same
    colours on the live page, its share pictures (`page.HEX`) and the mail (`mejl.LISTS`). Proposal and measures:
    `zailiprotiv-dirigent\slicni-sajtovi\boje\`.
12. **The phone's rules** (28 Nov 2026, the conductor, on the phone research of that day). A change to a page is
    checked against `docs/decisions/telefon.md` (twelve principles and the rules behind them, each with its source
    and how it is checked) and measured on the published pages with `tools/telefon_emulacija.py`; a large change is
    also tried on one Android and one iPhone by the checklist there.
- **A date after "od" and "do" takes the month's genitive** (27 Nov 2026, seen on the real pages of the Fifteenth's first
  sitting: "od 19. novembar 2026. do 25. novembar 2026."): a sitting's span and an MP's "Glasanja do …" use `day_of`
  ("od 19. novembra 2026 do 25. novembra 2026"), as the site's other sentences already did; a date standing alone keeps `day`.

## Visitors' votes ("Glasaj i ti")

- **The counter** (`worker/`, a Cloudflare Worker with D1; README there): a vote is one device's vote on one law or
  bill (`POST /z`), replacing its last; quotes can be marked convincing (`POST /c`); the quiz sends its laws at once.
  Kept: the vote, a hash of a random mark the browser made (with the secret `SALT`), the day, a daily hash of the
  network. No cookies, no addresses. Only items the site lists (`glasanje.json`). No robot check: **watch** opens an
  issue when one network sends most of a law's votes; removing is the maintainer's decision, written on the method
  page. **Uses** (17 Nov 2026, `POST /e`): a sum per day of the quiz's result reached and the share pictures opened,
  shared, copied, saved; nothing beside it. `GET /pregled` shows both. **The live page's uses** (19 Nov 2026,
  the maintainer's request, to see how long people stay and what keeps them): the same sums from
  `mikrofon.zailiprotiv.rs` beside the broadcast's ▶ (`mikrofon.pusti`, `live-page.md`): opened; in view 1, 5, 15, 30 min,
  time out of sight not counted; a recording of the archive played (`mikrofon.snimak`); the agenda, the speaker's
  lines, a share, the day in cards, a way to the site; each at most once per page opened. Same counter and switch
  as `mikrofon.pusti` (`config.VOTES_API`); the page's footer and the method page say so.
- **The page** (`glasaj.html`, `pages_ballot.py`, `listic.js`): the visitor's ballot ("Moj listić", kept in the
  browser only) beside the Assembly's results, the MPs and groups that voted alike, one law picked by a stated rule;
  the newest bill in procedure to vote on, and the next. **The quiz** (`kviz/podelili-salu`, `pages_quiz.py`,
  `glasaj.js`): the laws in `data/quiz.json` (chosen by the maintainer, 13 Nov 2026, each with a plain description;
  the page says so), or by rule without it. **Quizzes by theme** (17 Nov 2026, `kviz/<theme>`): per area of the
  current convocation with five or more laws with votes against, the most divided ten, by the same rule; areas get
  short names (`pages_quiz.THEMES`); Article 97's "other matters" gets none.
- **The quiz keeps a screen's height** (20 Nov 2026): the first reading of the pages' speed (`tools/vitals.py`)
  had the quiz as the one page under the line, its layout shift good in half of the loads. The cause: when one law
  gives way to the next by the clock (not on a tap, so the browser counts it), the note under the quiz jumped up,
  0.31 a time on a phone (0.1 is good). The list now holds the screen's height from the first paint and the strip
  of numbers is in its place before the script, so nothing under the quiz is in sight to jump (0.001 after).
- **The visitor is not addressed as a man** (20 Nov 2026; the MP's card lost its gender on 19 Nov). The question is
  "Kako ti glasaš?" (it was "Kako bi ti glasao?"), a vote cast is "Tvoj glas: za" ("Glasao si za"), and the
  counts speak in the present ("Kao većina u sali glasaš na 4 od 10 zakona") or of the vote ("tvoj glas", in the
  shared text "moj glas"). "Uzdržan" stays: it is the vote's name in the roll calls. New text for the visitor
  keeps to this: the present tense or "tvoj glas", no past participle.
- **The vote is asked after what the law changes** (20 Nov 2026, the maintainer's choice): on a law's page the box
  stood right under the result and asked the visitor to read first what was below it. It now follows "Šta zakon
  menja" and the voices from the debate. The result still stands above it: the page is the record of the vote
  first, and the visitors' sum is no poll, as the box says.
- **Listening counted, and four uses by the hour** (25 Nov 2026, the maintainer: "3 dobro", to the offer "the counter: add
  `mikrofon.slusaj` and hourly sums for `pusti`/`1min`/`5min`"). The live page sent `mikrofon.slusaj` from the button's
  first day (#120), but the counter's list had no such name and refused it (400, silent for the reader), so the sound
  of 24 Nov, its first open day, was not counted; a test now checks the names in `mikrofon.js` too. It is counted as
  `mikrofon.pusti` is, once per page opened. It and `pusti`, `1min`, `5min` are also summed per hour (UTC; the table
  `events_hours`: hour, use, how many, nothing of a reader), to be read beside `tools/watching.py`. **visits** prints
  them (`tools/uses.py`, from `/pregled`, `uses_by_hour`, two weeks); an hour's sum under three is left out by the
  counter itself, as both the overview and the run's log are public. The method page says it all (the maintainer, the
  same day, on the words: "Ništa ne stavljaj na dno stranice. Sve neka ide na metod pa linkuj na jednom mestu"): the
  live page's footer keeps its words, of which "Brojač sajta" is the one link to it; the privacy page no longer says
  "only per day" and points there.
- **The broadcast started after the sound is counted; the mail's card put away is not sent** (25 Nov 2026, the two things
  seen with the listening and left then; the maintainer: "Sve promene baš koje čekaju za posle"). After "Slušaj" the button
  "▶ Gledaj prenos" carried no name of a use, so a reader who went from the sound to the picture was not in `pusti`:
  it now counts as the first ▶ does, once per page opened whichever of the two was pressed, so `pusti` may rise
  with the release and is not to be read as more viewers. `live.js` sent `mikrofon.mejl-skloni`, which the counter never took: the cross on
  the mail's card is "kept in this browser only" (`live-page.md`, 24 Nov) and the code beside it says nothing is sent, so the sending
  is gone rather than the name added. Nothing asks for that sum. The words on the method page hold as they are.
  The test of the names sent missed it because it read `use("…")` only: it reads `mikrofonUse("…")` too.
- **How far a quiz is taken** (26 Nov 2026, the maintainer: "Ubaci tracker na kvizu"): the counter had the results
  reached (`kviz.kraj`: 208 in eleven days, 158 of them on 18-19 Nov) but not the starts, so no share. Now, each once
  per page opened and as a sum per day, as the other uses: an answer given (`kviz.pocetak`, also a vote brought from the
  home page's band), half the quiz's laws answered (`kviz.pola`, where the page says "Na pola si"), every law answered
  (`kviz.sve`), the result reached (as before). Half and all fit every quiz, of 6 to 10 laws, without a count per
  question. Each quiz use is also summed under the quiz's name, public anyway (`kviz.kraj:podelili-salu`), for a name the
  site lists in `glasanje.json` only: the same table, `/pregled` the same shape. Nothing about a reader, no mark, nothing
  more kept in the browser; never which answer or how many. The result opens after three answers, so a "finished" quiz
  is the result reached. **visits** (`tools/uses.py`) prints the steps by day and by quiz, with the results reached per
  quiz started. "Kako računamo" says so.
- **The counter also sums izbornipodaci.rs's uses** (30 Nov 2026, the maintainer, of that site's analytics: "Želim što
  detaljniju analizu kao na zailiprotiv", "Slobodno kači za ovo bez mog odobrenja"; in that project's session "Odobravam
  brojace"; javni-uvid/izborna-analiza #41). `POST /e` from `https://izbornipodaci.rs` takes only the 26 `izbori.` names,
  nobody else may send those, and nothing else of the counter is open to that origin. A sum per day in `events`, nothing
  about who; no new table, secret or address. That site's own page says what is counted; this site's method page is
  about this site's readers and is unchanged.

## Search engines

- **Allowed, AI training not** (16–17 Nov 2026): Cloudflare's AI Crawl Control blocks training crawlers and its
  managed robots.txt says so; Googlebot and Bingbot are let through by hand there (Cloudflare
  counts Googlebot as an AI crawler; blocked, Google could read nothing). Our `robots.txt` keeps `/pagefind/` out.
  `tools/blocked.py` (**visits**, `blocked`) shows what Cloudflare stopped and by which rule.
- **Each page:** a title of its own (a long one drops the site's name), a description of its own cut between words
  at 160 characters (`publish.fit_head`), a canonical address, its twin in the other script (`hreflang`, Latin the
  default), large image previews allowed, the place in the site as BreadcrumbList made from its crumbs; the home page
  names the site and its publisher (WebSite, Organization), the data page its downloads (Dataset). A 404 page of its
  own (`noindex`). Favicon also as PNG (Google shows no SVG).
- **An MP's result says what the page holds** (22 Nov 2026): searches for MPs' names showed the site 7th to 12th
  and were hardly ever clicked (in the week to 22 Nov "danijela nikolic" was shown 101 times, not clicked once),
  under a description that was one sentence for all. Now it is the MP's own counts, in the same words and order for
  everyone: the final votes on laws and how they went (za, protiv, then uzdržan, nije prisutan, nije glasao when
  any), the speeches in the hall, the latest group and convocation; what is past 160 characters is cut. The page
  also says who the MP is as schema.org `Person` (name, address, portrait; a sitting MP's office and the Assembly),
  only what the page shows. Read the clicks on MPs' names with **visits** `search` in December.
- **The sitemap** lists every indexed page in both scripts with the day its main text last changed and its pictures;
  **IndexNow** tells Bing and others which pages changed after each publishing (`tools/indexnow.py`; the hashes in
  the build's cache; `indexnow_all` sends all). Search Console and Bing Webmaster Tools are the maintainer's;
  `tools/search.py` (**visits**, `search`) reads Search Console with a service account key in `GSC_KEY`.
- **Which pages Google takes in, by kind** (20 Nov 2026): Search Console's first report counted 3,252 pages
  "crawled, currently not indexed" and names them only on its own pages. `search.py --inspect N` (**visits**,
  `inspect`) asks the URL Inspection API about N addresses of each kind of page (a law, an MP, an MP's votes, …) in
  each script, spread evenly over the sitemap, and sums what Google says of each kind, with the canonical address
  it chose where that is another page. 8 a kind is some 200 of the property's 2,000 a day. Each of **visits**'
  readings now runs when another failed (that day a key not set right stopped the rest).
- **The pages to find, the rest linked from them** (22 Nov 2026): the first `inspect` (8 a kind) found the home
  pages, MPs, laws, bills and sittings mostly indexed, and an MP's every vote (`-glasovi`) and every speech
  (`-govori`) and the weeks mostly "discovered, not crawled": 3,756 of the sitemap's 10,954 pages, a third of what
  Google was asked to read, for a domain ten days old that it reads slowly. The three get `noindex` and so leave
  the sitemap: the MP's page, which links them, is what a name is searched for; a week's laws and sittings have
  pages of their own. They stay linked and open; links on them are followed. Read the effect with `inspect` in
  December: whether the MPs' and laws' pages leave "discovered" sooner.

- **The site searched for by its name** (23 Nov 2026, the maintainer saw it for "zailiprotiv" and not for "za ili
  protiv"). Search Console to 20 Nov: "za ili protiv" 211 times shown, 163 clicks, position 2.2, the same place as
  "zailiprotiv" (140, 112, 2.2), 184 of the 211 in Serbia; 21-23 Nov had too few of either to tell. `search.py`
  (**visits**, `search`) now also gives the searches for the name day by day to the newest day, which page and from
  where. The home page's structured data names the other forms (`publish.NAMES`: Google takes a list, the preferred
  first) beside the domain. The rest is outside the pages: a phrase in common use, a domain two weeks old; links and
  mentions under the name (profiles in `sameAs`) are what tells Google it is a name.
  The maintainer's two pictures of 23 Nov said it the other way round: "za ili protiv" gave the Cyrillic home page
  first of the plain results, while "zailiprotiv" was corrected by Google to "za ili protiv" and then showed the
  live page 8th. The project's Instagram (its only profile) is in `sameAs` and in both footers (`rel="me"`, a plain link). All four home pages are in the index, read that morning (`search.py` `home_pages`). Google titles
  the home page by its h1, which has no name in it; the h1 is the maintainer's choice and waits for them. Chosen on 28 Nov
  2026: "Za ili Protiv: Skupština Srbije iz prve ruke" (below, "The home page as Skupština danas").
- **A sitemap date only when the page's text changed** (26 Nov 2026): on 26 Nov 7,066 of the sitemap's 7,254
  `<lastmod>` said 25 Nov, and Google ignores a sitemap's dates once they prove wrong. The rule was already the
  text of `<main>` (`tools/indexnow.py`, the hashes and days in the Actions cache `.cache/indexnow.json`, carried
  from build to build), but the notice of the next sitting (`macros.mic_soon`) stands inside every page's `<main>`
  from the day before a sitting until it begins: four builds of 24-25 Nov took all 7,252 pages for new. It is left
  out of the hash now (`HASH` "3": the change of rule dates no page). On the two sites published on 26 Nov (runs
  45823295955, 45834340000) 12 pages changed by both rules; with the notice put into each page of the second, 7,254
  by the old rule, 12 by the new. The days of 25 Nov stay until each page changes; no record holds the earlier
  ones. A lost cache makes every page new once (the first run's rule); the store is the cache, not the repository, so
  no commit follows from it.
- **The search page out of the index** (26 Nov 2026): in 18-24 Nov Google showed `/pretraga` 163 times for the
  project's name (10 clicks), a box with no text of its own beside the home page. It gets `noindex` (its links
  are followed, as on the other noindex pages) and so leaves the sitemap in both scripts; it works as before. The
  search's own files were already kept out (`Disallow: /pagefind/`).
- **The live page's title says what people search for** (26 Nov 2026, the maintainer: "Uradi sve po tvojim
  preporukama", of `PREDLOG.md` A): "skupstina uzivo" was shown 367 times in 18-24 Nov at place 10.2 and clicked once,
  under "Za ili Protiv: Jutrić, Kafica, Skupštinica · Skupština uživo". The tab's title is now "Skupština uživo: prenos
  i ko sada govori · Za ili Protiv", the description "Prenos Narodne skupštine uživo: ko je sada za govornicom i koliko
  dugo, prepis i snimak svakog govora. Deo sajta Za ili Protiv.", in Cyrillic by the service's converter
  (`live/uzivo/texts.py` `head_title`, `lead`). The h1 keeps the hook. What a pasted link and its picture say
  (`title`, the moment's words) was never this title and stays; a speech's tab keeps "· Skupština uživo"; the site's
  own `mikrofon.html`, shown while the service is down, says so and is noindex, and stays.
- **One address for a page named like a folder** (26 Nov 2026, technical, the conductor's under the maintainer's
  "Uradi sve po tvojim preporukama"): `govornici.html`, `cir/govornici.html` and `podaci.html` kept their ending in
  links, canonicals and the sitemap since 19 Nov, as the short address was taken to open the folder. It doesn't:
  **peek** of 26 Nov found `/govornici` and `/podaci` answering 200 with the page and only `/govornici/` the folder
  (404), and Google had both `/govornici` (59 shown, 5 clicks in 18-24 Nov) and `/govornici.html` (37, 7).
  `publish.clean_urls` makes no exception now: the short address everywhere, and the `.html` one, which still answers,
  names it as canonical. Run over the published site: no own `.html` link left, the sitemap's four entries short. A
  link's ending is no change of the page (`tools/indexnow.py`, HASH "4"), so the change dates no page.
- **Thin sittings wait outside the sitemap** (26 Nov 2026, the maintainer: "Uradi sve po tvojim preporukama"): of the
  pages Google was asked to read, the sittings were among the least indexed, and 141 of 229 say fewer than 300 words in
  their main part (mostly older convocations: a title and a list of laws). A sitting's page under 300 words
  (`downloads.THIN_WORDS`, `in_sitemap`) is left out of the sitemap, in both scripts, until the core is indexed; it
  stays open, indexable and linked as before. The rule is the page's own words only, the same for every sitting; the
  other kinds are not judged by it (their pages are long: a law's median some 1,660 words, an MP's 1,090). On the site
  of 26 Nov: sittings 229 to 88 in each script, the sitemap 7,254 to 6,972.
- **An MP's name both ways round** (26 Nov 2026, the maintainer: "Uradi sve po tvojim preporukama"): people search
  "aleksandrov andrijana" (63 shown, place 6.3) as much as "andrijana aleksandrov" (54, 7.4). The h1 and the crumbs
  already had the Assembly's form, surname first; `Person` now names it too (`alternateName`), the same for every MP;
  the title and the description stay. A woman MP's title keeps "poslanik": the form is built only from what the
  Assembly states for each person, and its members' list has no such field, while its notes name only some (of the 250
  sitting MPs, in the 14th and 15th convocations' notes: 14 only "narodna poslanica", 58 only "narodni poslanik", 6
  both, 172 neither). Never from the first name.
- **Not done, and why** (26 Nov 2026, of the same proposal): breadcrumbs as structured data alone on the lists that
  show none (`replike-N`, `zakoni-N`, `razmene-N`, a day of `govornici`, the quizzes): Google's general guidelines say
  "Don't mark up content that is not visible to readers of the page", and its breadcrumb guidelines link to them; a
  visible trail is more on a phone's screen, which the maintainer's direction keeps short. IndexNow for
  `mikrofon.zailiprotiv.rs`: the key must be served on that host, which only the live service could do (a route in
  `live/uzivo/main.py`), so it waits for the conductor. Not now, by the maintainer: Cyrillic pages out of the sitemap
  (they bring clicks), the LIVE badge, Bing Webmaster Tools.
- **A list's place in one short line** (26 Nov 2026, the maintainer: "Idemo sa B", of pictures of three lists at 360 px):
  Google takes breadcrumbs as structured data only when readers see the trail ("Don't mark up content that is not visible
  to readers of the page"), and it reads the phone's page. The lists that had none now have one line above the heading,
  on every screen, small and muted, no box: "Za ili Protiv › " and the list the page belongs to, by the names their
  pages have (`macros.trail`), and their BreadcrumbList is made of that line and the heading. On: every Varnice page
  but the list's own first (`replike.html`): "Varnice u sali"; an earlier convocation's laws (`zakoni-N`): "Zakoni";
  a day of speakers: "Ko koliko govori", in place of the link that stood above its heading on a wide screen and under
  it on a phone (one link, not two); the quizzes: "Glasaj i ti", in place of the row the wide screen had ("Glasaj i
  ti › Kviz", hidden on a phone, and without structured data). Some 26 px above the heading. An MP's page and the Rules
  keep their crumbs hidden on a phone, as round two decided, and keep their BreadcrumbList; that markup likely does
  not count where Google reads ("Only the content shown on the mobile site is used for indexing"). Since January 2025
  Google shows breadcrumbs only in desktop results, 27% of the times the site was shown in 18-24 Nov.

## Support

- **"Podrži": readers' support by bank transfer** (22 Nov 2026, the maintainer's decision, after readers asked for
  donations; ads ruled out by principle 5). `podrzi.html` (`pages_support.py`, `support.html`) from `settings.json`
  `support` (account, payee and place, payment code 289, purpose, amounts, an optional PayPal link): three NBS IPS
  QR codes (200, 500 and 1000 din since 23 Nov 2026, 300 before; the payer can change the amount; the amount is mandatory in the NBS's form),
  drawn as SVG in the page (nothing from elsewhere) and kept as PNG to load from a phone's gallery, and the payment
  order's fields. The codes' text checked with the NBS's validator (text and image) on 22 Nov 2026. The page says
  the account is the maintainer's own, that support buys nothing (principle 1) and that who paid is not published.
  Linked from the home page (a box before the laws), the footer's "Projekat" column, the page at mikrofon while the
  service is down, and the live page (`support_cta`). The Cyrillic edition leaves a payment code's SVG as drawn
  (`cyrillic.page`). Options weighed that day: Stripe does not serve Serbia; Ko-fi, Liberapay pay out through
  PayPal only.
- **"Podrži" on top, and a card worth a look** (22 Nov 2026, the maintainer): the header's tools have "Podrži" (a heart,
  its word on a wide screen) beside the search; the home page's card has the site's mark, the promise (free, no ads,
  nothing from others), a button and the amounts, with no colour but the mark's (design rule 2).
- **Support on a phone** (24 Dec 2026). Bring Marko and Časlav into the navy introduction and put the
  amount choice before costs. Select the matching existing QR and PNG together, including for links from mail.
  With scripting off every amount remains available. The optional clipboard button copies the displayed account.
- **"O projektu" names who makes the site** (23 Nov 2026, the maintainer: "ubaci o projektu i moje ime"): Marko
  Pomorišac, as "Podrži" and "Politika o privatnosti" already did; until then it named the organisation only.
- **Časlav in a heart beside "Podrži"** (23 Nov 2026, the maintainer: "stavi obavezno Časlava umesto crnog srca"): the
  live page's picture (`caslav-srce.webp`, 6 KB) in the head of every page, in place of the black heart. On a phone the
  script's switch is "Ћир" / "Lat", as on the live page: at 360 px in Cyrillic the heart stood over the site's name.
  The word "Podrži" beside it on a phone too where it fits (Latin from 360 px, Cyrillic from 400).
- **"Podrži": who makes the site, and what it costs** (23 Nov 2026, the maintainer's request and photos): the page
  names the maintainer with his photo and the cat Časlav's (part of every gift buys his food), and lists what the money
  pays for, with a figure only where it is known (Cloudflare's 5 $ a month). The photos are cut so that no screen's
  text shows (another person's name was on one) and saved anew, without their metadata (place, phone). Every mail of
  the day's summary ends with one line asking for support; nothing is locked behind it (the maintainer's decision).
- **"Prati mejlom" under a sitting MP's name** (25 Nov 2026, the maintainer, variant B of three; the decisions are in `live-mail.md`, "Following a
  sitting MP by mail"). A quiet row that opens in place: a `<details>` with a form to the counter, so it works without the script; the script
  (`prati.js`) only keeps the reader on the page. On a phone the box takes the page's width from under the portrait by a margin, as a `<details>`
  can't leave its column. It is no `section` with a heading, which a phone would fold. The hidden field says the script of the edition
  (`data-cir-value`, `cyrillic.page`). `prati-poslanici.json` names the sitting MPs for the counter, which takes nobody else.
- **"Prati mejlom" on every area's page** (27 Nov 2026, the maintainer, of the proposal for following an area of laws: "5 moze /
  6 vazi"). All 17 points of Article 97 have a page now, one with no law yet saying so, as each can be followed. The same
  `<details>` as an MP's (`follow_part(slug, "o")`, its hidden `vrsta`), under the line with the RSS feed, with the area's own
  words and the line that a law of no area is not told. A law's page and a waiting bill's link to it beside each area ("prati
  oblast mejlom"). The build writes `prati-oblasti.json` (the 17 areas, both scripts, for the counter) and
  `oblasti-dogadjaji.json` (`oblasti.py`: the events of the last 30 days, the same for everyone, for the live service's
  sender); what an event is and why: the module's docstring. On a year of the Fourteenth it gives the mails the proposal
  counted, per area (`test_oblasti.py`).
- **The day pages of who spoke when show the card of the speech playing** (26 Nov 2026, the maintainer, "4 da", of the
  live page's card that follows a recording; live-page.md). On `govornici/<day>`, under the player, while its recording
  plays: "Na snimku · <day> u <hour>", the name, the list, the time into the speech, a point of order's label with its
  articles (the page's own, `data-povreda`), "Između govora" where no speech holds the place. No portrait and no sheet
  (the rows have neither). The player stands far below a phone's first screen (some 4,300 px on 24 Nov), so the first
  screen is unchanged; while a recording plays the card (~136 px) pushes the list under it down.
- **"Prati mejlom" on a waiting bill's page and on every law's page** (28 Nov 2026, the maintainer: "Može se nekom i samo
  na taj zakon prijaviti" (27 Nov), and of the proposal's seven decisions "Možemo sa tvojim preporukama"). Variant A of three:
  the same `<details>` as an MP's and an area's, under the title (`follow_part(key, "b")`, `follow_part(key, "z")`), with the
  approved words and a second line (a bill: it goes on as its law once passed; a law: a change is a bill whose title names
  it). A bill's key is its page's address, a law's the law it changes or is (`oblasti.named`: "Zakon o izmenama Zakona o
  radu" follows "Zakon o radu", "Zakon o izmeni Krivičnog zakonika" "Krivični zakonik"), both through `oblasti.follow_key`,
  which keeps an address over the counter's 80 characters to its first words and a digest. The build writes
  `prati-predlozi.json` (the bills that wait) and `prati-zakoni/<key>.json` (every law of the site, one file each: the whole
  list would be over 600 KB, and the counter asks for one); `oblasti-dogadjaji.json` now has the events of every bill, with
  an area or none, two more kinds (no longer listed; published in the Gazette), each event's bill and laws, and `predlozi`
  (each bill's laws, its day passed) so that a bill's follower goes on with its law. An area's follower is told only the
  three kinds as before. On a year of the Fourteenth: 94 of 173 bills change a law their title names, 67 laws, at most 4 a
  law, at most 11 days with a mail for one law (`test_pracenje_zakona.py`).

- **9 Dec 2026, "Novo u proceduri" on the home page** (the maintainer: "želim da izrazimo na homepage-u kada se ovako
  novi zakon ubaci u proceduru"). A bill the site first saw on the Assembly's list in the last 7 days stands first on
  the home page, after the introduction (at most 2, newest first): its title, the proposer and the day it was filed, the
  short part of the memorandum's summary ("ukratko"), marked as such, and the way to its page (to vote before the MPs where the
  counter runs). After a week it is only in "U proceduri" (`site.new_bills`).

- **9 Dec 2026, bills in procedure as news pages (the maintainer: "skloni objašnjenja kako radi i ostavi link ka kako radi stranici", "lepša i preglednija u tom nekom newsroom fazonu", for the list and for each bill).** `u-proceduri.html`: the newest bill as the lead (kicker, headline, the summary as standfirst, byline, the call to vote), the next two beside it, the counts, then every bill by its day (a date stamp, kicker, headline, summary, byline). A bill's page: kicker, headline, standfirst and byline; the money in a box of its own. The explanations under each part are gone; one link, "Kako radi", goes to "Kako računamo", which now carries what they said (why a bill left the list, what waiting says, OCR on scans, that a summary may err). What a model wrote keeps its short mark ("Sažetak predlagačevog obrazloženja (AI model)"). Colour (the maintainer: "dodaj i boja malo i istakni najbitnije elemente"): what is new ("Novo", a bill under 8 days old), on the agenda, or the money, takes the amber of notices (`--warn`); blue and orange stay the votes' alone. More colour, and the phone (the maintainer: "ubaci raznovrsnost u tim bojama", "prilagodi sve za mobilni"): teal (`--agenda`) for being on the agenda and for the proposer's reasons, plum (`--money`) for the money and the facts, each with a soft ground and a dark-theme value; on a phone the counts stand in one row, the call to vote is a full-width button in shorter words, and "Poslanici još nisu glasali" is a badge of its own.

- **9 Dec 2026, a striking share picture for laws and bills (the maintainer: "kartica/slika ... da se vidi npr. na redditu ... neka samo bude upečatljiv, možda deo opisa"; of three drawn, "A").** `card.dark`: dark ground, a kicker (passed on what day, or the proposer and the day filed, with "NOVO" in its first week), the name in white, the first lines of the memorandum's summary with its source under it ("Sažetak predlagačevog obrazloženja (AI model)"), and at the foot the final vote in the dark theme's blue and orange (a law) or "Glasaj pre poslanika" (a bill waiting). Every law with a final vote and every bill waiting has one (`zakon/<slug>.png`, `predlog/<slug>.png`); MPs and the site keep `card.draw`. Drawn once each into the build's cache: the first build drew 2,074 in about seven minutes.

## Ko stoji iza zakona (9. decembar 2026)

Strana predloga i strana zakona imaju blok „Ko stoji iza predloga/zakona“ (`lica.py`, makro `lica_block`):
- **Predlagač:** iz teksta Skupštine. Kod predloga to je polje `proposer`, a kod usvojenog zakona tačka dnevnog reda u stenogramu („…, који је поднела …“). Tekst se deli na poslanike, poslaničke grupe, Vladu ili drugo telo. Poslanik se povezuje sa svojom stranicom, fotografijom i sadašnjom grupom preko istih ključeva kao u listinzima glasanja. Ime koje se ne poveže ostaje kako je napisano. „10 narodnih poslanika“ ostaje bez imena, jer ih Skupština tu ne navodi.
- **Ko zastupa predlog:** iz propratnog pisma u PDF-u („За представника … одређен је …“, sa funkcijom ministra). Poverenici se ne navode, a ni rečenica „svi članovi Vlade“. Kod predloga koji čeka, a pročitan je ranije, korak `bills` iz prvih strana PDF-a dopunjuje polje `representatives`, bez OCR-a.
- **Najviše govorili u raspravi:** najviše tri osobe sa svake strane: Vlada (po rečima predsedavajućeg „Реч има министар …“), glasali za, glasali protiv. Prikazuje se broj javljanja. Ministar je naveden kao „u ime Vlade“, a ne pod grupom u kojoj je ranije bio poslanik.
- Kartica za deljenje predloga (`card.dark`, verzija 2) ima fotografiju i ime poslanika predlagača; kad ih je više, do tri lica i „+N“.

## Naslovi i opisi za pretragu (13. decembar 2026)

Search Console za 28 dana: skoro svi klikovi su pretrage po imenu sajta. Pretrage po imenu poslanika, zakona i „naredno zasedanje skupštine“ imaju stotine prikaza na 8–12. mestu i skoro nijedan klik. Održavalac: „definitivno radimo na tome, uloži dosta napora“.

- **Poslanik:** ime kako ga ljudi kucaju (ime pa prezime, i u naslovu strane `h1`). Za poslanika koji sedi sada uz ime ide stranka, za ranijeg godine („Luka Kebara u Skupštini 2020–2022: glasanja i govori“). Ne piše se „poslanik/poslanica“, jer sajt ne zna pol svakoga. Opis počinje brojem glasova za i protiv, pa odsustva i govori.
- **Zakon:** pun naziv sa godinom usvajanja; u opisu datum i ishod glasanja (za/protiv).
- **Predlog:** u opisu predlagač (iz `lica.py`) i datum.
- **Sednice:** naslov „naredna sednica, dnevni red i glasanja“. Sazvana sednica koja još nije počela stoji prva na strani, sa dnevnim redom, i navedena je u opisu.
- **Poslovnik:** naslov kaže da je Poslovnik objašnjen, a ne ceo tekst.
- Ime sajta ne ide više na kraj ovih naslova, jer ga Google prikazuje sam iznad rezultata.
- Izveštaj `visits` (sa `search=true`) ima novi odeljak: ostale pretrage, uz stranicu koju je Google prikazao, i stranice po broju takvih prikaza.

### 2026-12-29 - Election archive support interactions

The shared worker accepts three additional fixed names from izbornipodaci.rs for daily totals of support page opens, QR download clicks and successful account copies. No amounts, page URLs, payment details or reader identifiers are collected. These counts cannot establish whether anyone paid.

### 2026-12-29 - Station panel usage

Count opens of the election archive's station search, comparison and sharing panels in daily totals. Each has a fixed event name. The archive sends no station, round, query or reader identifier. Opening the share panel does not establish that a result was shared.
