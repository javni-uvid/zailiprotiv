# The live page: how it looks

Decisions about the live page `mikrofon.zailiprotiv.rs` and its service: the order of things, the speaker's box, the cards, colours, words. Moved word for word from
`live/AGENTS.md` on 23 Nov 2026 (it had grown to 77 KB, read whole by every agent working in `live/`); what holds now,
in short, is there. **Keep it current:** a decision is added at the end of this file, in the same commit, and one that
changes an earlier one says so. Dates are the maintainer's decisions unless said otherwise.

**Changed since written:** Read it from the end: "A shorter page between sittings", "The day back on the line of time" and "Colour where it means something" (22 Nov) are how the page is now; "The day in one sentence", "The day is one list" and parts of "The first screen" stand as how it came to be.

- **A page of its own at `mikrofon.zailiprotiv.rs`** (17 Nov 2026): who is speaking in the Assembly now, and who spoke
  today, read from the caption under the speaker in the live broadcast (README in `live/`). It grew out of the
  maintainer's page following one speaker; under the project it follows **every speaker by one rule** (principle
  1): nobody is followed, singled out or ranked; today's turns are listed by time.
- **Visits counted as on the site** (18 Nov 2026, the maintainer's decision, once the page became the site's main way
  in): the live page carries the site's Cloudflare Web Analytics beacon (principle 5's first exception), its token
  read from `data/settings.json` copied into the image (`config.ANALYTICS_TOKEN`; `ANALYTICS_TOKEN=` empty turns it
  off); the footer says so. Until then only the site's page shown while the service is down was counted.
- **Nothing from elsewhere** (principle 5): the fonts are copied from `src/zailiprotiv/static/fonts` into the image,
  the one script is inline; the site's MP pages are linked.
- **The speaker's box** (19 Nov 2026, the maintainer's request: the box under the speaker was unclear, the page should
  draw visitors in). In this order: the MP's portrait from the Assembly's site (when the site has one), the name, the
  list, a clock that ticks in the browser from the turn's start and "longer than N% of today's turns" (from five
  finished turns on, shown from 50%); then **today first** (which turn of theirs, their time today, their place by
  time among today's speakers) and the convocation (the site's days read from recordings plus today), computed by
  `state._today` by one rule for all; then one line about the MP at a time, changing every 15 s or on a tap, **each
  labelled with where it is from** ("sazivi 13–14", "sajt Skupštine"), so that a number from an earlier convocation
  is never read as this one's. The lines are the MP's card facts as plain sentences (`pages_mikrofon.speakers`,
  published as `mikrofon-poslanici.json`, read hourly), one whole quote with its date when the profile has a checked
  one (at most 240 characters, never cut), and for everyone place, year of birth and **occupation** as the Assembly's
  own page of the MP states it (`members.occupation`, read once per MP in `members`). Nothing about private life.
  The card's wording no longer assumes a gender ("% prisustva", "glas drugačiji"). Under the box: the way to the
  MP's page and "Podeli ovaj trenutak", which draws a picture in the browser (name, list, minutes so far, the
  address; nothing is sent to us) and hands it to the phone's share sheet, or downloads it and copies the text.
  Below, the day: **time by list** as one bar (**in the list's colour**, 19 Nov 2026, the maintainer's decision and an exception, on this page only, to
  "colour only for za and protiv": `page.LIST_COLOURS`, blue for "Aleksandar Vučić - Srbija pobeđuje", red for
  "Studentska lista", green for the smaller lists together, hues apart from the two vote colours and checked for
  colour-blind readers in both themes; a list with no colour of its own keeps a shade of grey, and the key always
  names each; the day's strip and the bars per speaker wear the same colours; sitting MPs of smaller lists or no
  group together, the Government and guests hatched; a list is taken from the caption only when the site names it,
  so a misread makes no list), **the day as a strip** (a block a turn, a click leads to it in the list), and the
  totals per speaker with the list under each name, the current turn included. One sentence on top says what the
  page is and links the site, for those who arrive from a shared picture.
- **The day in one sentence, the summary on a break, the link's picture** (19 Nov 2026, the maintainer's choice among
  proposals drawn from debate clocks of NPR, NBC and CNN). `page.headline`: the speaker with the most time today,
  their time, and the largest other list whose speakers together had less, or else their share of all the time; one
  rule whoever leads, no gendered verb, from two speakers on. Shown above the day's bars; while nobody is on (a break,
  or between sittings) it stands in the speaker's place with the three longest and "Podeli presek dana". The picture
  (`picture.py`, `/slika.png` and `/cir/slika.png`, 1200×630, Pillow with the image's DejaVu fonts) shows who is on
  and since when, or that sentence, over the day's time by list; it is the page's `og:image` (with `og:title` and
  `og:description` saying the same; `PUBLIC_URL` must be set), drawn at most once in 20 s and kept as long by
  Cloudflare. Its address carries the turn's start, since some services keep a picture by its address; X keeps a
  link's card for days whatever we do. On the site, `govornici.html` has **"Po danima"** (`pages_govornici.trend`):
  per list and day, the number of turns, their mean length and sum, the four lists with the most time and the rest
  together.
- **The live page for a keyboard and a screen reader** (20 Nov 2026, after the same look the site had). The page's
  part is replaced whole every five seconds, which took the keyboard's place away each time: the thing that had
  the focus (the same kind, the same one in order) has it again after the replacement. A line outside that part
  (`#ko`, `aria-live`, not shown) says the new speaker's name and list once when they change. "Dan u karticama"
  opens onto its close button, gives the focus back, and does not turn its cards by the clock for a reader who
  asked for less motion. No letters under 12 px; the "next line" button is 32 px high. The archive is named
  "Videonet", not by its address, which the Cyrillic page wrote in Cyrillic letters.
- **Keeping visitors longer** (20 Nov 2026, the maintainer's choice of points 1, 3 and 4 of a plan drawn from the
  visits: 5.2 min a visit, 2.7 min at the peaks, when most arrive from a shared link). On a phone the head is short,
  so the broadcast is in the first screen; the page can go on a phone's home screen (a manifest, icons drawn from
  its microphone, the browser's own offer shown as our button, nothing else installed); between sittings the next
  sitting convened is counted down with its agenda (`page.countdown`; `pages_mikrofon.upcoming` adds the newest
  convocation's sittings, and `waiting` takes the first convened for today or later). The counter adds
  `mikrofon.ekran`, `dodaj`, `dodato` and `sledeca`; the footer and the method page say so. Measured over a full
  sitting day before the next points (the broadcast's ▶ pressed against pages opened, time in view). The other
  points (the tab's title, a vote on the item under way, "Pogodi", the day played, a way to the site from the box)
  were declined by the maintainer the same night.
- **The live page on the site's scale, its earlier turns folded** (20 Nov 2026, the maintainer's choice, with the
  same points for the site, after a look at the design). The page had twenty sizes of letters, a third of the text
  in 14.4 px grey; it now uses the site's eight steps (`--t-1` … `--t-8` and three for titles, in `page.CSS` and
  the shared `mikrofon.css`; a test checks that no other size is written). Between sittings half of a phone's ten
  screens was the list of the day's turns: the latest eight stand (`page.TURNS_SHOWN`), the earlier ones are folded
  under them and open by themselves when the day's strip or an address leads to one. Left as it is: the day's
  four numbers have nothing beside them to compare with (the service has no other day's sums; the sentence above
  them and the speaker's clock already compare).
- **The first list's colour is indigo** (20 Nov 2026, with the site: its blue stood too near the blue of "za" on
  the home page, and the two pages wear the same hues): `--c-av` and `page.HEX["c-av"]` are #3730a3 (#818cf8 in
  the dark theme); the pictures take it from `HEX`.
- **"Sednica po Poslovniku" always on the page** (20 Nov 2026, the maintainer: the new convocation's readers will want
  the Rules): a box above the link to the site, between sittings too, leads to the terms on the site's page of the
  Rules (`rules_cta`, `rules_sub`); the steps' own links are as above.
- **"Dan u karticama" tells what happened before who spoke** (20 Nov 2026, the maintainer: the cards are to be
  made better and wider with what we now have from the different sources, the finished items that matter among
  it). The six cards told only the rostrum's time. After the first card now come, each from one source and saying
  which: the model's sentence of the day (`sazetak.kratko`, "napisao model … nije citat"); a card for each agenda
  item the sitting's page has as finished that day, with its sentence of fact (`data/<N>/tacke.json`; three at
  most, the rest as a list); the chair's measures among the day's shown steps, counted by kind and without names
  (heard automatically; the names wait for the stenographic notes); then the rostrum's cards as they were; "Šta
  sledi" (the Assembly's newest notice and the agenda's next item); and the last card also leads to the site's
  page of that day once the day is over. A card with a text stays longer (six seconds and one for every 22
  letters, 16 at most; `data-t`). Not on the cards: sentences from the automatic transcript as an MP's words
  (principle 6: a quote is word for word and checked against the notes, and the transcript errs); the way to
  the transcript is the day's page, where each is marked automatic.
- **Between sittings the notification's offer stands above the day** (20 Nov 2026, the maintainer's choice of three
  points drawn from the first week's visits: some 47,000 visits on the two sitting days, one device asking for the
  notification). "Obavesti me kad sednica počne" and "Dodaj na početni ekran" stood under the speaker's box, which
  between sittings is the last day's box with its summary, half a phone's screens down. With no broadcast
  (`nema_prenosa`) they now stand above that box, under the notice and the agenda; while a broadcast is on, under
  the speaker's box as before. The day's three with the most time in that box lead to their pages on the site, as
  the day's totals already did.
- **The notification's offer is counted step by step** (20 Nov 2026, the maintainer's choice; one device had
  asked after some 47,000 visits). Besides `mikrofon.obavesti` (turned on), once per page: `obavesti-moze` (the
  offer shown: the browser can push and this one has not asked yet), `obavesti-klik` (pressed), `obavesti-odbijeno`
  (the browser's question answered no or closed), `obavesti-greska` (failed on the way). So it can be seen whether
  people do not find the button, or refuse the browser's question.
- **The title says what people search for** (22 Nov 2026, the maintainer's decision): "Skupština uživo: ko sada
  govori", and the description begins "Prenos Narodne skupštine uživo". Google showed the page mostly to those who
  knew its name (14-20 Nov: "mikrofon za ili protiv" 129 times, "ko govori u skupstini" 20, "skupština uživo" and
  "prenos skupštine" not at all), while the page was already indexed and the site's most clicked (516 clicks a
  week of 982). Read the change in `visits` with search=true from early December.
- **The day is one list, and where a thing is from is a label** (22 Nov 2026, the maintainer's choice of points 1
  and 2 of a look at the page: the visits of 20 Nov, 2,055 pages opened, 83% gone before a minute in view; the page
  nine phone screens long between sittings, half its words in 13-14 px). It changes "What the Assembly wrote stands
  under the line of time" and the model's summary on the page above. The same day was told three times: the
  summary's decisions and paragraph, the line of steps, the Assembly's sentences folded under it. Now "Šta se
  desilo" (`page._steps`) is one list, newest first: what was decided (the day summary's decisions with a vote's
  figures under them once it is written, else the steps that report an election or a result), the moves to an
  agenda item, breaks and the day's end, and the chair's measures as one line counted by kind, without names. The
  steps that only say the work moved on (a debate opened or closed, a vote put; `page._MINOR`), the floor given, and
  each measure with what was heard of it are among all the steps, folded with their links to the Rules. The model's
  paragraph is not shown (it stays on the site's day page and in the cards' one sentence). The Assembly's sentences
  are not told a second time: its sentence per finished item is in the agenda (`tacke.json`), and its page of the
  sitting is linked under the list; only when nothing was heard are its sentences the list. The long notes on how a
  thing is computed are labels beside the heading that open to the sentence on a tap (`page._chip`: the day's list,
  the day read from the recording, the agenda); "Kako ovo radi" is folded; the notes that principle 5 wants on the
  page (the player and the archive load on a click, what a notification keeps, what is counted) stay, each in one
  short sentence, the method page saying the rest. A list of up to 11 lines is shown whole, a longer one folds
  after 8. Next: the first screen, the rows that open, colour.
- **The first screen says what is now; every row that opens is one kind of row** (22 Nov 2026, the maintainer's
  choice of point 3 of the same look, and their remark that the "+" was too small on a phone). The box under the
  title with its line of text and the black bar to the site is gone (the site's links stay lower on the page); the
  title stays (the search words, above). Under it one line (`page._status`): "Uživo" while the broadcast is on, "Ne
  zaseda" while it is not, and the agenda's item under way or next; the sentence "Skupština sada ne zaseda" is gone
  with it. The order (`live.css`, `order`): during a sitting the line, the notice, the broadcast, the speaker, the
  day's list, the agenda, the day in numbers; between sittings the line, the notice, when it goes on and the
  notification, the last day's list, the agenda, the recording, who spoke. The agenda stands open (of 2,055 pages
  on 20 Nov, 91 opened it); a done item says only its day and the Assembly's sentence, and "po rečima
  predsedavajućeg" when that is whose word it was (the rest in the label under the list). Since it is open, the
  counter's `tacke` now counts mostly closings. The recording's six parts are a row "Delovi dana (6)". Every fold
  (the agenda, the parts, all the steps, the earlier turns, the next sitting's agenda, "Kako ovo radi") is a row at
  least 44 px high, the whole row pressed, with a count and a chevron; the page's script keeps each one open or
  shut as the reader left it when the part is replaced (it had only kept the opened ones open).
- **Colour where it means something** (22 Nov 2026, the maintainer's choice of point 4 of the same look: "malo više
  boje"), with no new exception to the design rules. The speaker wears their list's colour, the same shade as in
  the day's bars (`page._shades`; a class `lc-<shade>` on `#deo` sets `--lc`): a band at the left and a light tint
  of the box with the name, a square before the list's name (its key), the dot before the name, which wore the
  orange of "protiv", and the dot of "Uživo" on top. A vote on the day's list with its figures (`glasanje`, checked
  to add up) has a bar of the present (or of those who voted), "za" blue and "protiv" orange, and those two
  figures in their colours (`page._votes`). Out of those two colours went what wore them with no vote: the agenda's
  marks (✓ and ●), the notice's "Novo" and the link to the site. The kinds of steps stay without colour (a new
  exception to rule 2, not asked for).
- **The day back on the line of time, a mark for each kind; when the Assembly goes on, on top** (22 Nov 2026, the
  maintainer, the same day, after the list above: "ne sviđa mi se ovo"; it changes "The day is one list" and
  part of "The first screen"). Everything is in the steps again, on the line of time with its marks, under "Šta se
  desilo danas" / "Šta se desilo 19. novembra": the day summary's decisions (a full dot, their sentence, a vote's
  figures and bar), and every step heard, each with a mark by its kind (`page._step_mark`): a ring for a step, the
  item's number in a larger ring for a move to an agenda item, a full dot for an election or a result, **a red
  square for each measure of the chair** (titled by its kind, "Opomena", whom under it; a heavier one ringed),
  a dashed ring for a break or the day's end. The first eight stand, the rest fold. The Assembly's sentences stay
  in the agenda as above. A done item of the agenda has **a green ✓**. Red and green are the maintainer's own
  choice, outside rule 2 like the lists' colours, with the kind always said in words beside them (`--stop`,
  `--ok`). **The recording is higher** between sittings, right under the line on top. **When the Assembly goes
  on** is said large on top ("Skupština nastavlja sa radom u utorak, 24. novembra, u 10.00.", `page._resumes`,
  from the notice in its set words, linked to the Assembly's site) in place of the notice's box, between sittings;
  a notice not in those words stands as before. **"Obavesti me kad sednica počne" and "Dodaj na početni ekran"
  are two buttons in one row with nothing under them** (the maintainer: the structure and the text under it were
  too much). On an iPhone the second button too, which on a press says where Safari keeps it. What the
  notification keeps is said once it is turned on ("kod nas ostaje samo adresa za njega") and on the method page;
  principle 5 asks the page to say it, and it does there.
**A shorter page between sittings (22 Nov 2026, the maintainer).** Taken off: the box of the day's sentence with
its three with the most time and its buttons ("Dan u karticama", "Podeli presek dana", "Uspravna slika za priču";
"sklonio bi ceo ovaj segment … sa sve tim za deljenje"); the day's time by list (still a card); the quiz at the
foot (the facts stay); the link to the Assembly's own live broadcast. "Ko je koliko govorio" shows five, the rest
under "Ostali govornici (N)". "Sednica po Poslovniku" stands under the agenda between sittings, and before the day
during one. The cards are reached only from the speaker's box now, so between sittings they are not in the page;
the link preview's picture (`/slika.png`) and the story picture stay. During a break only the next sitting
convened, if any, stands where the box was. Measured on the test page: 4.5 screens at 390 px (about 6.4 before).
**The speaker on the picture, the picture kept on top (22 Nov 2026, the maintainer; points 1 and 2 of the analysis
"Mikrofon, gledanje preko nas").** While YouTube's broadcast plays, a line over its top left corner gives the
speaker's name, list (in the list's colour) and clock, written by the script from the part (`#deo`) every second;
not over the archive's recording, whose moment is not the part's. Once a recording plays and its place has gone up
out of sight, the picture stands small in a band at the top with the speaker beside it, so the page is read while
it is watched; its place keeps its height, the player is not moved (an iframe moved reloads), and × puts it back
until the next ▶. To measure after a sitting week against 20 Nov: the share in view 5 and 15 minutes.
  **Not over the picture since 24 Nov 2026** (the maintainer): the name, list and clock stand only beside the small picture
  on top. YouTube's own full screen never showed them (it enlarges its frame, not the page's parts).
- **"Podrži sajt" on the page** (22 Nov 2026, the maintainer): a box like the Rules' above the link to the site,
  leading to the site's `podrzi` (`support_cta`, `support_sub`).
- **The site's mark on the home screen, no microphone in the header, "Podrži sajt" on top** (22 Nov 2026, the
  maintainer: the microphone "looked too like a Google logo"). The home-screen icons (`picture.icon`) are the site's
  own mark, the two arcs of `favicon.svg`, as the site's apple-touch-icon; the header keeps the site's name and
  "Podrži sajt" beside the script's switch, and the microphone mark is gone from the page. A phone that added the
  page before keeps the old icon until it is added again.
- **Before a sitting a pasted link announces it** (23 Nov 2026, the maintainer, before a post on Reddit: a link showed
  who spoke how long on the last day, the hook he had dropped). While nobody is on the air and the Assembly's notice
  names a day and an hour still to come (`page.announced`), the link's title and line and its picture say when the
  Assembly goes on, the item next on the agenda and what the page gives then; the picture's address changes with it
  (`?v=najava-…`). From that hour on the notice is no news, on the page's top either: the evening of a sitting would
  have said it goes on that morning. `page._now` is the clock, so that tests name their own day.
- **The two offers say what they give, with a mark each** (23 Nov 2026, the maintainer: that "Dodaj na početni ekran" means
  having the page as an app was not said). "Mikrofon kao aplikacija", with the app's own tile as it will stand among
  the others and "Dodaj na početni ekran: ikonica pored ostalih, bez prodavnice."; "Obavesti me kad sednica počne" with
  a bell and "I kad sažetak dana bude spreman." (the same address gets both). The iPhone's line opens with the mark of
  Safari's "Podeli". Icons are lines in the page itself; nothing is loaded.
- **The top of the page: a card of the sitting, the header in one row** (23 Nov 2026, the maintainer's choice B of three,
  and "Časlav u srcu"). Before a sitting the card has the day as a leaf of a calendar, "Sednica sutra u 10 h" (danas,
  sutra, the weekday within a week, else the date; the Assembly's own words as its title), the next two items not done,
  its page, and a bell that presses the notification's own button (shown only while that one would be, and then
  instead of it). On the air the same card with a red tile "Uživo", the item and who presides; the speaker stays where
  they were. The heading over it is "Skupština uživo", small: the page's `<title>` keeps "ko sada govori", which is
  searched for, and which the page said in large letters when nobody spoke. Two lines on the recording instead of four.
  "Podrži" has the cat in a heart (`/caslav.webp`, 6 KB, the page's own), and on a phone the script's switch is "Ћир".
- **The announcement's picture** (23 Nov 2026, the maintainer, on how the link looked on Reddit: can it look better). Dark
  as the card that offers the mail: the day as a leaf of a calendar, "Sednica Skupštine / u utorak u 10 h", the item
  next, and the three things the page gives with a mark each (following live, only the sound, the day's mail). In
  Literata, the site's own letters (`src/zailiprotiv/og`, now in the image); the other pictures keep DejaVu. The day
  by its name, never "sutra", since a service keeps a picture past midnight; nothing looks like a button; the top right
  corner is empty, where Reddit puts its own. The address is `?v=najava2-…`: a new look needs a new one.
- **The announcement's picture stands in its middle** (23 Nov 2026, the maintainer, on the first post with it: Reddit's app
  shows a link with a small picture cut to the middle, and the leaf's "U" and "2" were gone). Everything is between
  x = 196 and 1004 of the 1200, in larger letters and fewer words ("Skupština / u utorak u 10 h"; "Uživo", "Slušanje",
  "Mejl"), the marks from the left, since the bottom right is under the app's own. Changes the words of the entry
  above; `?v=najava3-…`.
- **The last day leaves when the broadcast is on** (24 Nov 2026, the maintainer, on the sitting's first minutes: "krenulo je a
  dole mi stoji info za 19 novembar"). The last day's turns and steps stood until a first MP was read, while the chair
  opened the sitting and gave the floor under "Uživo". Now from the first frame of today's broadcast the page is today's,
  with nobody yet; between sittings, and after midnight before any frame, the last day stays as before.
- **Fewer texts, the agenda closed** (24 Nov 2026, the maintainer, with the sitting's first break on). Off the page: what loads on
  a press and the sound's note under the player, "ime govornika sada ne vidi u potpisu", and what the notification brings
  under its button, where "Isključi obaveštenja" alone stays. They are under "Kako ovo radi", since principle 5 wants the
  page to say what loads when and what of a reader is kept. The agenda is closed until pressed; what the reader opens
  stays open when the part is replaced. Changes the agenda standing open (22 Nov).
  "Provereno pre …" stands only under something checked: a speaker, a countdown, the break's card (24 Nov).
- **A way back to every turn** (24 Nov 2026, the maintainer): "▶ snimak" stood only by turns whose caption was read, as they
  had a place in the broadcast; a turn found by the chair's words, the voice or a caption of seconds gets the one its
  time has (`View._placed`), in the video on now. Gone with the broadcast, when YouTube's video goes private; the day's
  recording in the archive has its own.
- **The picture pinned across the screen on a phone** (24 Nov 2026, the maintainer, after seeing skupstina.live's: "možemo"):
  under 720 px it keeps its width and is pinned at the top as soon as its top edge reaches it, so it neither shrinks nor
  jumps; a line under it says the speaker (the list by its colour), the clock and the two minutes where heard, with the transcript's
  one line and ×. On a wide screen the small picture stays. YouTube's own controls stay as they are (no overlay of
  ours over its player).
- **A step's time leads to its moment** (24 Nov 2026, the maintainer, for the reprimands; the same for every step heard): the
  broadcast on now, or the archive's recording of the day (`page._moment`); plain text when neither holds it. The
  decisions of the day's summary too, to the minute they carry (25 Nov 2026, the maintainer: "na vremenskoj oznaci stavi
  link da prebaci na taj deo videa"; of the first eight steps three had led there), in the text's own colour.
  Its line under the pinned picture does not name the speaker while the player shows a moment over two minutes back
  (`past` in live.js): the name would be another's than the picture's.
- **What happened, in a break** (24 Nov 2026, the maintainer: "bilo bi dobro na pauzama da objavimo", then "pusti okvir
  ovakav odmah"; it brings back, for a break only, the paragraph taken off on 22 Nov in "The day is one list"). While
  nobody speaks after a break, in the speaker's place (`page._break`): the model's paragraph of the stretch just
  ended, the votes of it that add up, the chair's measures of it counted by the code from the shown steps (no names),
  and the hour the chair said the break ends, read only from a clock ("do 15 sati i 10 minuta"), never worked out from
  a length. Gone once anyone has spoken or a step was heard after the break; never an earlier day's, never beside the
  day's summary. It comes some eleven minutes into the break (`sudija.BREAK_QUIET`). No notification, no mail.
  **What each speaker spoke about is left out**: of 24 Nov's lines read against the transcript one said the opposite
  of what was said (an MP who denied taking part in a control "spoke of her own part" in it), which the check of names
  and numbers cannot see. They wait for a check of the sense.
- **A line on each speech, when it ends; all the speeches first in the day** (24 Nov 2026, the maintainer: "svi govori
  redom idu gore, pridodaj svakom tom govoru haiku sažetak kad se govor završi"). "Svi govori, redom" stands right under
  the day's numbers; the day's strip and "Ko je koliko govorio" under it. Under each speech of half a minute or more,
  within a minute or two of its end, stands one line by Haiku from that speech's transcript alone (`rezimei.py`), by one
  rule for all: **the topic only** ("O sastavu odbora"), no claim, name or number (the maintainer's choice the same day:
  with claims, some one line in seven of the trial was wrong or stated an accusation as a fact). A sentence it rests on must be in the speech word for word, and a second call judges the line against the
  speech; one that fails twice is left out. This because Haiku's lines on a whole stretch had turned a denial into its
  opposite that day; both calls are the same model's, so it lowers the odds and proves nothing. Labelled at the heading
  and on the method page. The stretch's summary at a break lists no speakers any more; if the day's summary by Opus
  fails, the day's lines are given to the one made of the stretches.
- **"Danas su govorili" and its three tiles off** (24 Nov 2026, the maintainer: "te tri ukratko kartice nam ne trebaju"): time
  spoken, turns, speakers in numbers said little; the headline, the cards and the list stay, the list is the heading of its
  own part. The heading stays only while nobody has spoken; the last day's heading with its date too.
- **What stands on the player before its press** (24 Nov 2026, the maintainer, who liked neither the shared link's
  picture there nor the picture itself; the choice of several drafts, c4). Our mark, "Za ili Protiv" and "Uživo · iz
  Skupštine", always: for half an hour the speaker's portrait and name stood there while one was known, and went the same day
  ("skloni to ko govori"), as the speaker's head under the player says it already. Drawn in the page, nothing loads.
- **The picture of a shared link, dark and always the same** (24 Nov 2026, the maintainer: the white one with the time by list
  "mi se ne sviđa"; and, the same day, no speaker on it, "kad je podeljeno može biti statično"). `picture.render`: our
  mark and name large, "Skupština uživo", the address and what the page gives, with a mark each. Services keep a link's
  picture by its address, so nothing on it goes stale: no speaker, no break, no date; before a sitting the announcement,
  which names its day. Address `s4`. All in the middle (196–1004 px), as Reddit's app cuts. For some hours it had the
  speaker's portrait and "Pauza do …", gone with it. Beside it the title and line (`og_text`) are the same always too, for the same reason (the maintainer, the same day).
- **The player's button the largest thing on it** (24 Nov 2026, the maintainer): the mark and name in one small row above,
  the button large and white, with a ring.
- **The page as the maintainer chose it of variants shown** (24 Nov 2026, "1C, 2A pa 2C, 3A, 4B, 5A i 5B"; the variants were an artifact):
  - *Pills under the player*: the sound only, the notification, the app ("Slušaj", "Obavesti me", "Dodaj kao aplikaciju"), in place of
    two cards and the line.
  - *The mail's card* a slim row with a form folded in it and a cross; the reader's word, kept in this browser only
    (`localStorage`, no cookie), and taken back at the foot; signing up puts it away.
  - *"Šta se desilo danas"* with words: a measure's sentence as the chair said it, and exchanges (`razmene.py`): a reply the
    chair gave and the sentence of the turn before it that it takes up, whole sentences of the automatic transcript,
    said to be automatic, each with the moment. Never chosen by tone; only pieces of sound wholly inside a turn (a sentence
    of one had stood as the other's in the day's try); the chair's warnings are paired with nobody. `RECI_PRIKAZ=0` takes
    the words off. Changes "no step shows the transcript's wording" (live/AGENTS.md) for these two, without quotation marks. The pairs found are few (three of
    24 Nov's 68 turns): a model could find more, each checked word for word in a piece inside its speaker's turn; not done.
    **Off since the same evening** (the maintainer: "vrati na prethodno stanje bez rečenica iz prepisa, dosta su netačne"):
    `RECI_PRIKAZ` is "0" unless set, so the steps stand as before, with no sentence of the transcript, and no step shows
    its wording again. The code stays; before the words come back, how a sentence is known to be rightly heard has to
    be settled with the maintainer.
  - *The turns by the hour* with the portrait, the topic, the moment as a button; the headline, the day in cards and the strip are off.
  - *The Rules* ("Poslovnik") as a mark beside each step and at the foot of the card and the page, in place of a card.
- **"Slušaj" says it works locked; two lines off under the steps** (25 Nov 2026, the maintainer: "Pod slušaj treba naznačiti da
  može da radi sa zaključanim telefonom (u što kraćem tekstu)"; "Skloni ovaj tekst: kvorum, replika, opomena, iz teksta
  Poslovnika Skupštine / Zapis sednice na sajtu Skupštine"). The pill itself says "radi i sa zaključanim telefonom" in small
  letters under "Slušaj". The line of the Rules at the foot of the steps and the link to the Assembly's record are gone (of
  the Rules' mark of 24 Nov that beside a step stays): the Rules stay at the page's foot, the Assembly's page of the sitting
  under the agenda.
  **The Rules' mark at the foot of the steps is back, without the words** (the same day, the maintainer: "Želim da poslovnik ostane u
  sta se desilo danas kao kartica ta trenutno gde ljudi mogu kliknuti"; #245 had taken it off with them).
- **A finished speech has a link of its own** (25 Nov 2026, the maintainer: "Dodatno trebamo dodati opciju da neko može da podeli
  govor koji je prošao - link bi vodio na našu stranu, upalio prenos na taj trenutak koji je podeljen"). "podeli" stands beside
  every finished speech, for everyone alike; the link is `/govor/<the second it began>` (`deljenje.py`), with no name and no place
  in a recording in it, as both change: what it means is looked up when it is opened, the speech that begins nearest within 45 s,
  else the one that holds that second. Measured by the links of the service's records in the days as the site has them: 24 Nov
  114 of 114 the same speaker (that day is made of that record), 18 Nov 52 of 58 (three of the other six are the same person, the name mended), 19 Nov 11 of 12
  (1 to 3 of 12 within 0 to 30 s). Not a hash: a hash never reaches the server, so every speech would show the home's card,
  and Facebook and Reddit would take them all for one link. Each day's speeches are opened here while the day is the page's; then
  the site's own page of that day, `govornici/<day>#govor-<second>`, which has the archive's file of each turn and needs no service
  (only of a day the site lists, `dani` in `mikrofon-cekanje.json`); else the page as it is. One script for both (`mikrofon.js`):
  the player's place has the speech's own button, and the row is marked. While the service is off the edge shows the
  site's page, where the same script finds the last day's speech.
  - **It starts by itself** (the maintainer's answer the same day: "Prenos kreće sam"), an exception to principle 5's "only on a
    click", for a link to a speech a reader chose to open; every other player waits for its click. The script first asks the
    browser whether a page may sound without a press (20 ms of silence, in the page itself): where it says no (an iPhone,
    mostly; Chrome for a site not used before; the apps' own browsers) the large button stays and nothing of YouTube's or the
    archive's is loaded. The page, the day's page on the site, "O projektu" and the method page say so. `START` in `mikrofon.js`.
  - **The name is in the card** (the maintainer: "Hajdemo sa imenom u kartici"): "Ana Anić, govor u Skupštini, 24. novembra
    u 12:44", as the record has the name when the card is drawn; nothing of the topic or the transcript; the still picture
    (`/govor.png`), before a sitting too. A service may keep a card with a name mended since: he chose it knowing.
    `DELI_IME=0` takes the name off. Not indexed (`noindex`).
  - **Not counted** (the maintainer), neither the press nor what starts by itself; Cloudflare's own count has the addresses.
  - **A speech with no place in a recording** says so ("Mesto ovog govora na snimku još nije poznato."): between the broadcast's
    end and the archive's file, and where the file is there and not placed by the captions (24 Nov: 48 of 95 have a place). To do: placing
    such files by another sign.
- **Opened at 127.0.0.1 the page counts nothing** (25 Nov 2026, the maintainer: "Daj to lokalno"), a test's or the live
  service's own: the visits' script and the uses (`live.js`, `mikrofon.js`) ask for the project's hosts first, as on
  the site (`site.md`, the end of "The site"). The bell and the mail's form still send when pressed; the counter
  refuses them from anywhere but `mikrofon.zailiprotiv.rs`.
- **A shared speech goes through the edge** (25 Nov 2026, the conductor's task; found looking for what a link in a mail would
  need). The edge worker and its test had `/govor/<second>` since the links were made, but the routes in
  `live/edge/wrangler.toml` did not, so it never saw one: while the computer was off a shared speech gave Cloudflare's 530.
  The routes `/govor/*` and `/cir/govor/*` bring it there: the answer is kept three seconds as `/` is, the last one shows
  during a restart, and with the service off the site's page comes, whose script finds the speech. The wildcard takes
  whatever is under `/govor/`; what is not ten digits the worker passes on and does not keep, and only when the service is
  off leads to the site. `/govor.png` is not under it. A request with a query goes through the worker too, unlike on `/`.
- **Nothing is "u toku" while the Assembly is not sitting** (25 Nov 2026, seen that evening: "u toku: 6. Izbor članova …" under
  "Ne zaseda", as the chair ended the sitting in words the agenda does not read). With no broadcast the line on top drops
  the item last heard as under way, and the agenda shows it without a mark or a state; no new word, and no guess that it is
  done. An item "na redu" stands as before, and on the air nothing changes.
- **The mail's row, at the moment it is worth something** (25 Nov 2026, the maintainer, of the proposal with pictures: "Dobro
  implementiraj tako"; on a phone of 360 x 600 the row stood under the first screen in a broadcast and in a break, and with
  its upper part alone in it after a day). No new card: the same row, with its form and its cross, stands under the player in a
  break, when the day is over (until midnight) and once a shared speech has been started; for everybody alike, also who opens
  the page then. During a broadcast the first screen is as it was. The script moves it in the document too, so the
  keyboard goes as the eye; not while the form is open; put away, it stays away (`mejl-sklonjen`, on the device). Without
  the script it stands where it did and the form works.
  - **The second line says what comes next, never more than is sure** (`page.mail_line`): "stiže kad se današnja sednica
    završi" in a break and at a speech's link during a broadcast; "današnji stiže kad bude gotov" when the day is over; "stiže
    posle sledećeg dana sednice" once that day's mail began to go to all (`Mailer.went`), and at a speech's link of an
    earlier day; "posle svake sednice" otherwise. Never "večeras": the mail goes on the maintainer's click, until noon.
  - **A break** is one shown among the steps, with nobody heard since (`page._paused`), so it comes four minutes in. The bell
    stands first there and says "Javi kad se nastavi" only while the hour the chair named is over 20 minutes away (a
    shorter break is told to nobody); else "Obavesti me".
  - **In an app's own browser** (by what it says of itself; not a page opened from an iPhone's home screen) "Dodaj kao
    aplikaciju" is not offered, as it can do nothing there; in such a break one line says to open the page in the browser.
    While a broadcast is on the app's pill gives its place to the row where the bell can be offered; an iPhone's Safari
    keeps it, as there it is the only way to the notifications.
  - Nothing new is kept or counted. Sign-ups per 1,000 pages opened before: 7.3 and 5.3 (24 and 25 Nov; `tools/pretplate.py`).
- **A speech's link leads to nobody rather than to another speaker** (25 Nov 2026, the conductor, after 24 Nov was written again
  from the notes: another speaker under a link is a false statement about a person, nothing is not). The nearest
  beginning within 10 s (45 before), else the turn the second lies in, else none: the day opens and nobody is named. On
  that day's 118 links: 113 the same speaker, 4 another, 1 none before; 111, 1 and 6 now (the one left: the linked
  speaker's turn is gone and the next began 8 s later). "The turn the second lies in first" was scored and not taken: 112,
  5 and 1, as links are beginnings, and a second a little inside the speech before is a moved one. The same number in
  `deljenje.py` and `mikrofon.js` (a test asks both); the edge has no rule of its own. One day written again is the whole
  sample. Changes "within 45 s" above.
- **"Pauza" in the tile while a break is known** (25 Nov 2026, the maintainer: "2 moze"): in place of "Uživo", which was all the
  first screen said in a break; gone with the break (`page._paused`). The player's "Uživo · iz Skupštine" stays.
- **"O govorniku": the speaker's offices behind the portrait; a line when the item names their committee** (26 Nov 2026, the
  maintainer, of four variants drawn on the page's own code: "D, kao dodatak uz C: jedan red samo kad tačka sama imenuje
  odbor govornika; pošteno, ali retko, pa ne sme da bude jedino", and "Trebamo generalno gledati da ne opteretimo tu
  karticu za govornika"; the conductor's reading: C's line of today's speeches is left out, as the card stays light).
  - *C.* Nothing is added to the speaker's block: the whole portrait is the press, a small "i" on its corner only the sign
    (with no portrait, a small "i" after the name). It opens "O govorniku": the name and list, then the MP's offices in the
    convocation in the one order the site uses for everyone (`offices.order`): "U Skupštini" (the Speaker, a deputy, a
    group's chair), "Odbori", "Delegacije", each with the seat in the Assembly's words; a heading only when held. An MP with
    none: "Bez funkcije, odbora i delegacije na sajtu Skupštine." Then "Sajt Skupštine, pročitano <day>." and the MP's page.
    Measured: the block closed is as high as before, at 360 and 320 px, both scripts.
  - *A real dialog, not a `<details>`*: `showModal` keeps the keyboard inside, closes on Esc, ×, or a press beside it, and
    is read as a dialog named by the MP's name; the focus goes back to the portrait. The part is replaced every five
    seconds, so the dialog is outside it, once on the page, filled from a `<template>` in the part: it stays open, and stays
    whose it was when another speaker comes on (the next press is theirs). Without the script the portrait is a link to
    the MP's offices on the site (`#funkcije`). A `<details>` would have been closed or rebuilt with the part, and
    a sheet over the page is not what it is for.
  - *The timeline stays as it is*: the sheet there would need every turn's offices in the part, each day's tens of turns,
    for a press already given by the name's link to the MP's page.
  - *D.* One line under the speaker ("Odbor za finansije (tačka 3) · član") only when the agenda item under way names the
    speaker's committee or delegation itself, word for word: its first word ("Odbor", "Delegacija") in any grammatical
    case and the rest as the Assembly writes it, either script (`page.named`); never by what the item is about, and a name
    cut short is not the name. The first in the speaker's order; a committee by its name up to the first comma, a
    delegation whole. No line, and no room kept, otherwise. Counted on the agendas as the site has them: the Fifteenth's
    six items so far name none; the Fourteenth's 560 items named one in 82, mostly as the proposer ("који је поднео Одбор
    за финансије…", reports "са Предлогом закључка Одбора…"); the line says the seat, not why the item names it.
  - *Data.* The site adds to `mikrofon-poslanici.json`, for every MP of the newest convocation, "fn" (each office: "v" the
    kind as `offices.json` has it, "t" the body, "u" the seat, in Latin, `pages_mikrofon.office`) and "fn_dan" (the day
    `offices.json` was fetched, in Belgrade). A name two MPs share gets no office on the site, and here no "fn": no sheet,
    rather than "none". Nothing is invented: a committee with no chair read has none. On the data of 26 Nov the file grows
    from 198 to 247 KB; the page with the longest sheet is 131 KB.
  - *Words*: "O govorniku", "i", "Zatvori", "U Skupštini", "Odbori", "Delegacije", "Bez funkcije, odbora i delegacije na
    sajtu Skupštine.", "Sajt Skupštine, pročitano …", "Stranica poslanika →", "(tačka N)" (`texts.py`, `og_*`), the
    designer's `RECI.md`, put to the maintainer by the conductor before the merge.
- **A long name smaller on a phone** (26 Nov 2026, seen by the designer: at 360 px a long surname broke inside the word). It
  did for 51 of the 250 sitting MPs at 360 px in Latin, 118 in Cyrillic, and at 320 px for 185 and all 250. The name's size
  now follows its longest word's letters in the script shown (`who-6` … `who-13`, a hyphen a place to break), one step of
  the scale at a time, as measured over the sitting MPs' words (Cyrillic letters are wider); over 520 px it keeps its full
  size. Measured after: none of the 250 breaks at 320, 360 or 400 px in either script. A short name is as it was.
- **"duže od N% današnjih govora" off** (26 Nov 2026, the maintainer, on the pictures of "O govorniku": "Izbaci duze od 70%
  govora jako nebitna cinjenica"). The speaker's clock line says only "govori od HH:MM" (and a reply's two minutes, where
  heard); the share of today's finished turns this one outlasted (`duze`, from five turns on, shown from 50%; "The speaker's
  box", 19 Nov) is no longer computed or shown, nor "najduži govor danas".
- **"govori od HH:MM" off the speaker's clock line too** (26 Nov 2026, the maintainer: first "Čak možda i govori od bih
  izbacio", then, shown variants without the clock as well, "ostavi samo sat, izbaci govori od i to je to"; "i to je to"
  his yes to the rest of "O govorniku" above, its words, D's line and the name's size). The line is the running clock
  alone, or the clock and a reply's or a point of order's limit ("/ 2 min · replika"). The start stays in the clock's
  `data-od`, from which the script counts. Nothing else read the words. The text `since` stays: `picture.py` uses it.
  Tried and not taken the same day: no clock, with "govori od" or with nothing (a bare "14:03" may read as the time of
  day; he chose the clock).
- **"Povreda Poslovnika · čl. 107" beside the clock** (26 Nov 2026, the maintainer: "Trebamo promeniti i kad detektujemo
  povredu poslovnika isto"; of the day pages' label, "1 u 10 je okej, mozemo i uzivo"). The clock's line said "/ 2 min ·
  povreda Poslovnika" where a point of order was heard; it now says it in the words approved for the day pages, "/ 2 min
  · Povreda Poslovnika", and, where the speaker names them, "· čl. 107" or "· čl. 27 i 107", each number leading to the
  article on `poslovnik-clanovi` (both scripts). No new row: the line breaks only between its parts; with no article it
  is as high as before, with one or two it takes one more line at 360 and 320 px (measured), the name and the clock as
  they were. The small player's line keeps "/ 2 min".
  - *The kind* (`rok.limit`, `label=True` for this line only; the groups' time and the exchanges keep the rule as it was):
    as before, the chair's words giving the floor or the speaker's first words, with the site's negations (`povreda.NOT`:
    "nije / nisam / ako smatrate … povreda", "pravo po Poslovniku") and the site's second sign, an article named at once.
    **Live, the chair's words alone can make the label, unlike the day pages** (`notes_site.point_of_order` takes the
    speaker's own words only): the automatic transcript has the speaker's opening at only some turns' starts, so without
    the chair's "povreda Poslovnika" most points of order would go unlabelled; the notes have every word.
  - *The articles* (`povreda.articles`): only the speaker's own words, after the chair's last words giving the floor
    ("izvolite", "reč ima", "dajem reč"; the caption comes seconds after the speaker begins, so their opening is often in
    the pieces with no caption), from 45 s before the turn to 30 s into it; a number in the chair's words before that is
    not taken; numbers said in words are read ("član sto sedam"); only the Rules' articles (1-298), as `poslovnik.cited`
    has them. `povreda.py` is the site's rule in Latin, and a test holds it to the same answers over the notes (500
    speeches of the Fifteenth: the same articles and negations).
  - *Measured* on the service's own transcript and turns of 24 and 25 Nov against the notes' labels of the same turns
    (106 turns matched one to one, 32 points of order, 30 naming an article; a first count had one turn twice):

    | | kind: right, wrong, missed | article: right, wrong, missed |
    |---|---|---|
    | before (the words alone, no article) | 14, 1, 18 | 0, 0, 30 |
    | the kind as built, the article from the old window (the chair's pieces too) | 24, 1, 8 | 13, 2, 16 |
    | as built (cut after the chair, numbers in words) | 24, 1, 8 | 19, 3, 9 |
    | as built, without numbers in words | 24, 1, 8 | 19, 3, 9 |

    Numbers in words made no difference on those days (the transcript wrote figures); the negations none either. The
    errors, one by one (`POVREDA-ANALIZA.md` with the conductor): 6 misheard (mostly "član"), 3 worded otherwise (both
    kinds' words, a bare number), 3 the window (no "reč ima" to cut at), 2 the notes' reading (the site's rule misses
    "čl.27." without a space; a point of order the notes open otherwise). Measured and not taken, each adding as many
    wrong as right or nothing: "povredi" and other cases, a cut after "po kom osnovu?", "replika" only at the opening, an
    article said twice; the chair's "da li želite da se izjasnite" after the turn (live 8 of 32, never another turn; in
    the notes of five days 23 of 72 and 11 others); the chair's "dva minuta"; the director's timer and the caption (the
    timer counts up from 0:00 for both kinds). The label comes between the 30th and 60th second (the speaker's sound is
    written in 30 s pieces): right at 10/20/40/60 s, 2/9/22/24. The text around a turn's start was there for all 106.
  - *Taken back*: recomputed with every snapshot from what has been heard, so a later word that denies it, or a reply's
    word, takes it off; past two and a half minutes nothing is shown; nothing is written down (no day file, mail or site
    page has it; the day page labels from the notes by its own rule). `POVREDA_CLAN=0` in the service's settings takes
    the articles off, the kind staying.
  - *Whisper's prompt with "član"* (26 Nov 2026, the maintainer: "sačekaj probe sa whisperom, dodatno na probu pošalji i
    šta god drugo ima smisla"). On the kept sound of 24-25 Nov, through the service's own server with no broadcast on, one
    request at a time, cut as the service cuts (the chair's 20 s, the speaker's first 30 s): 37 points of order, 5 replies,
    10 ordinary openings, one change at a time. `prepis.Writer.TERMS` now says "član 27, član 103, član 107, član 108"
    after "povreda Poslovnika" (examples, no names added): "član" heard 32 → 33 of 35, the article 27 → 28, "Poslovnik" 33
    → 34 of 37, the speaker's name 43 → 44 of 52, the first sentence's word error 0.15 → 0.13; nothing worse. Measured and
    not taken: the same with cases (no better), without the day's names (worse: 0.21), the cut 3 or 6 s earlier (worse),
    `beam_size` 5 (the server takes it; mixed), `best_of` and no previous text (the server writes the same). The first
    piece of 20 s is nearly as good as 30 s (the article 28/35), 15 s and 10 s much worse (11 and 2): an earlier first
    piece is the maintainer's to decide (POVREDA-ANALIZA.md with the conductor). The same sound written as one piece
    hears "član" in 32 of 34 openings and the article in 30, the very ones the live transcript misheard: part of the loss
    is reading two pieces (the chair's, the speaker's), not hearing. A rule where the kind word nearest the turn's start
    decides, with "po Poslovniku", was measured: fewer wrong on the notes (18 → 11), +2 right and +2 wrong live, and it
    moves the reply's label on 6 ordinary turns with nothing to check them against: not taken.
  - *"čl.27." with no space* is read in the live copy as on the site (#307).
  - *One joined piece, measured and not taken; merged on the maintainer's word* (26 Nov 2026: "1 da", to merge and release
    it, of the table below). The same 106 turns, the archive's sound through the server, the prompt as above:

    | | kind: right, wrong, missed | article: right, wrong, missed |
    |---|---|---|
    | before | 14, 1, 18 | 0, 0, 31 |
    | as built (the live transcript) | 24, 1, 8 | 20, 2, 9 |
    | as built, the archive's sound in two pieces | 22, 4, 10 | 19, 1, 12 |
    | the chair's 20 s and the speaker's 30 s written as one | 20, 4, 12 | 17, 2, 14 |
    | the same with the speaker's 20 s | 22, 3, 10 | 19, 2, 12 |

    (31 articles since #307.) The joined piece hears the speaker's opening worse ("član" with the right number anywhere in
    the text: 24 of 34, against 27 for the speaker's piece alone): led by the chair's 20 s, Whisper drops or condenses
    the first words. The one-piece hearing quoted above (30 of 34) was the speaker's piece alone, counted as heard
    anywhere; the gap to the label is the rule's (both kinds heard near the start, the windows), not the cut.
- **The speaker's card follows a recording** (26 Nov 2026, the maintainer: "Da li mozemo povezati karticu govornika sa
  timelineom? Znači ako se nalazimo na određenom segmentu videa da kartica tok govornika bude prikazana"; of the
  proposal: "1 moze / 2 moze sa snimkom / 3 izracunaj sad, pogotovo sto imamo stenogram kao pomoc pa mozes porediti /
  4 da"). While the archive's recording plays (the last day, a turn's "▶", a shared speech), or YouTube's broadcast
  shows a moment over two minutes back, a card under the player shows who spoke at the playback's place: "Na snimku ·
  24. novembra u 12:31" on top (the day, the hour the speech began), the portrait with "O govorniku" (its sheet asked
  of the page's server, `/o/<adresa>`, from the facts it holds), the name, the list with its colour, the time into
  that speech moving with the playback, and a point of order's label with its articles. Where the place lies in no
  speech (a speech holds from its start to its end and 3 s): "Između govora". Never the live dot or "Uživo". It
  follows seeking, ⏮ ⏭, the next file of the day and a shared link; a pause keeps it; the day's end, or YouTube back
  within two minutes of now, takes it away. Drawn by the shared script (`mikrofon.js`) into `#rc`, outside the part
  replaced every five seconds; nothing without the script. During a broadcast that is not rewound the first screen
  is as it was (measured: the speaker's block at the same place and height, 360 and 320 px, both scripts).
  - *The label of a point of order on a past speech* ("3 izracunaj sad"): a day from the notes carries the notes' own
    (`notes_site.point_of_order`, the site's day pages' rule, in `mikrofon-dan.json` as "povreda"); a day from the live
    record gets the live rule's (`rok.limit(label=True)`, worked out per finished turn, kept on the turn only, not
    written down). Compared on 24-25 Nov, the live rule's against the notes' of the same turns: the kind 24 right, 1
    wrong, 8 missed of 32; the article 20, 2, 9 of 31 (the table above); once a day's notes come, theirs replace it.
  - The rows carry `data-adresa`, `data-lc` (the list's colour) and `data-povreda`; `data-strana` in the page's script.
- **The page while the service is down is the live page itself** (27 Nov 2026, the maintainer: "Popravi da mikrofon
  stranica kada je lajv doker ugašen mnogo više liči na trenutnu lajv verziju mikrofona"; the conductor's choice of how,
  under it). The site's `mikrofon.html`, which the edge shows while the tunnel is down, was a page of the site
  (its nav and footer, a numbered list of plain rows, the quiz) and no longer looked like the live page. Now the site
  builds it with the service's own code: `pages_mikrofon.live_snapshot` gives the site's last day read from the
  recording (`mikrofon-dan.json`), the MPs' lines (`mikrofon-poslanici.json`) and "Dok čekate" (`mikrofon-cekanje.json`) to
  the service's own state (`state.Tracker`: `use_recording`, `use_facts`, `use_waiting`, `snapshot`), taken on the day
  after the shown one, as the service shows an earlier day between sittings; the day's summary where the site has it, as
  the service shows it. `offline_page` draws it with `page.page(..., off=True)`, in both scripts (Cyrillic the service's
  own, written over the edition's). **One source:** the styles, the script, the part and the cards are the live page's;
  a test checks that the page carries `page.CSS` and `page.SCRIPT` whole, over the oldest and the newest real day, and a
  day the service could not read fails the build instead of drawing an empty list. `off` changes only this: the
  line on top says "Trenutno ne pratimo prenos" (the old page's words) instead of whether the Assembly sits, which is
  not known then; the notification and the app (the service's own worker and manifest) are left out; noindex. The
  mail card stays (it posts to the counter). The site's links are relative (`./`, `../` for Cyrillic), right both
  under the edge's `<base>` and at zailiprotiv.rs/mikrofon; the page's own addresses (`/cir/`, `/govor/<second>`)
  lead to `live_page`. The script asks for `/deo` every 30 s only on the service's own host (`data-uzivo-host`,
  from `live_page`; the conductor, the same day): under the edge a 503, kept as it is, and when the service is back
  the live part takes its place; opened at zailiprotiv.rs/mikrofon it asks nothing (it was a 404 every 30 s a tab). What the old page had and this one has not: the quiz (off the
  live page since 22 Nov), the line on why it is down and the list of links (Prenos, Sednice, Varnice, Glasaj).
- **"podeli" reaches down, not into the name** (29 Nov 2026, the conductor, of the phone checklist in
  `zailiprotiv-dirigent\slicni-sajtovi\PRAKSE.md`). Its place to press (the button and its `::after`, 75 by 47 px) reached
  .9rem up, over 75 by 21 px of the speaker's name's link on the live page, and took those taps. It now reaches .25rem up
  and 1.35rem down (75 by 44 px), and the links it may still meet (the name, a time, the line's own links, a fold) are on
  top and keep their whole place. In the "kartice" part, so the site's day pages take it at their next build; the live
  page at the service's next release.
- **Reading text 18 px on a phone** (29 Nov 2026, the maintainer: "2 da"; the decision is in `site.md`). `live.css`'s scale is
  remapped up to 640 px as the site's (16 → 18, 12.8 → 14), and a speech's subject, a day's step and a chip's text are a
  step up there. Measured with the rules put into the published page: characters under 14 px 13% → 0, under 16 49% → 32%
  (the 14 px side lines), 5.6 → 6.2 screens. Needs the service's release.

- **A title for those who listen, and room for bigger text** (28 Nov 2026, the conductor, from `telefon.md` rules 83,
  86, 87): the page's h1 was its hook ("Za ili Protiv: Jutrić, Kafica, Skupštinica"), 12.8 px in capitals, so a screen
  reader heard that as the page's title; the h1 is now the title ("Skupština uživo: ko sada govori", the page's own
  words), heard but not shown, and the hook stays as it looked. A skip link ("Preskoči na sadržaj", the site's) and
  the footer's links as a nav. At the browser's text at 1.3x the top bar ran past the screen (435 px on a 390 px
  phone, 654 px at 2x): it wraps under `@media (max-width: 19em)`, a query in em that follows the reader's text size
  and matches no phone at the usual size; a step's text column is `minmax(0, 1fr)`. At the usual size the page is the
  same pixel for pixel.
- **The phone rules, variant 1: the look as it was** (28 Nov 2026, the maintainer, of the gallery's three: "Možemo sa
  1 i 2, pa onda možda 3"; of cards that wait: "5 Može"; `telefon.md`). The h1 is the hook again, as decided on 23 Nov
  2026 ("Za ili Protiv: Jutrić, Kafica, Skupštinica", the maintainer's words, which Google titles the page by), now
  without capitals and at the side lines' size, so a screen reader hears the page's name first (the hidden title of
  the day before is gone). What is read is read at 18 px on a phone: the agenda's items and a chip's sentence too (a
  later rule had taken the chip back to 14). The times, the "Poslovnik" links and the chips get an area round them
  that is not drawn, to 44 px where the row allows. Dark mode's grey a step lighter (#c3c7cf). At the reader's
  larger text the chips, the "Poslovnik" links, the agenda and the speakers' time wrap or narrow, so the page stays
  390 px at 2x text (it was 457). "Dan u karticama" waits for a tap on each card, its bar saying where and not when.
  Hover styles only where there is a mouse. The skip link and the footer's nav of the day before stay.
- **The phone rules, variant 2: the site's order** (28 Nov 2026, the maintainer: "Možemo sa 1 i 2, pa onda možda 3").
  Between sittings the page opens with the day's card: its heading ("Poslednji dan sednice, …", moved from the list of
  speeches, so it is not said twice) and the four who spoke longest, with faces and minutes, by the same sum as "Ko je
  koliko govorio" for everyone (`page._day_card`); then the recording, with one primary button ("Pusti snimak dana")
  and "Slušaj samo zvuk" as a link under it. On the air, and in a break, the speaker's box comes first, then the
  broadcast. "Obavesti me" and the mail stay right after the first thing (between sittings after the recording, as
  before; on the air after the broadcast, no longer under the day's steps), so the asks are not pushed to the foot and
  their counted uses can be read in visits before and after. "Šta se desilo" shows the last three, the rest on a tap.
  The card is inside `#deo`, which the script replaces whole every 20 s: nothing it fills has moved. No new words.
- **Under the recording only the sound's line** (29 Nov 2026, the maintainer, of the note "Snimak od 25. novembra (Videonet,
  arhiva Skupštine) učitava se tek na klik. Zvuk radi i kad je ekran zaključan": "Od ovoga ostavi \"slusaj samo zvuk radi i sa
  zakljucanim ekranom\""). The player's note is now `listen_note` alone ("Zvuk radi i kad je ekran zaključan."), also where a
  shared speech starts by itself. Where the recording comes from and that it loads only on a click (principle 5: the page
  says so) moved into "Kako ovo radi" as `archive_how`, beside the same sentence about YouTube; "O projektu" says it as before.
  The same day the line became his own words, "Slušaj samo zvuk: radi i sa zaključanim ekranom." ("Hoću baš moj tekst jer se
  to može odnositi i na video"): "Zvuk radi…" could be read as the video's sound.

**"Danas u Skupštini": the day's list chooses what the one player plays (2 Dec 2026).** The maintainer, 1 Dec 2026: "nama
pozeljna opcija jeste da ljudi dodju - mogu da vide raspored za dan - izaberu koji prenos zele da gledaju i da pustimo taj
prenos", "svakako bih uvek prioritizovao skupstinu"; of a sentence of explanation under the list, "ovo brisi i ovakva
objasnjenja"; having seen the local test, 2 Dec: "Napravi za sutra sve te promene"; of the words (the sentence on "Kako
ovo radi", "O projektu" and "Politika o privatnosti", the short names): "Da za sva tri". On by `SKUPSTINA=1`
(live-service.md); off, the page is as it was. What holds (`odbori.py`, `static/odbori.js`):
- One row's shape for every committee, hearing, conference and group, by the hour; the hall first whatever its hour. No
  "who speaks", transcript, summary or attendance for them; no sentence saying what is not followed or where it comes from.
- A row's state by one rule: "uživo" by the broadcaster's channel titles; "završena" once the Assembly gives its
  recording; "zakazana" before its hour; past its hour with neither, no state at all ("prosla", an empty mark: on 30 Nov the
  sitting of 12.15 stood as "zakazana" all afternoon).
- "▶ Gledaj" only where a channel's title names that one event alone and the channel's stream is known (`STREAMS`:
  "Odbori 1–12", "Konferencije1"); elsewhere the link to all the channels. A finished row with the archive's file has
  "▶ Snimak". Each is a link without the script.
- One player on the page, never two sounds: a press plays the choice in it and scrolls to it; above it "Gledate" and the
  full name, and "Nazad na salu" while the hall sits; the speaker's box still shows the hall. When the hall goes on after a
  break, nothing is switched: "Sala je nastavila: vrati se na salu". When the chosen stream stops: back to the hall, or the
  next one on the list.
- A day the hall is not on air: the one event on air with a sure channel is offered in the player (still played only on a
  press), several make it wait ("4 odbora uživo · izaberite u rasporedu ↓"), and the "Uživo sada" box goes; nothing on
  air, as before. The offer is also in the part (`<template id="dsk-ponuda">`), and the script puts it in the player while
  nothing plays there: it follows what goes on and off air inside the player's fixed box, so nothing on the page moves.
- A committee's short name in the nominative, a hand-made list of the twenty (`data/odbori-kratko.json`): "Odbor · Kultura i
  informisanje"; a body not in it keeps the rule (the full name without "Одбор за").
- hls.js 1.7.4 (light build, Apache-2.0, 389 KB, byte for byte the npm tarball's), served by the service at
  `/hls-1.7.4.light.min.js`, loaded on a press and only where the browser does not play HLS itself; where neither can,
  "Ovaj pregledač ne pušta prenos na našoj strani." and the broadcaster's player as a link.

**A day of committees without the hall: its last day as one line; no links to the Assembly's papers (2 Dec 2026).** The
maintainer, 2 Dec 2026: "Kada imamo najavljen odbor za danas možemo skloniti pregled dana bivše sednice"; of the links,
"Skloni link ka pozivima", and asked of a conference's announcement, "Može, trebaju ostati samo linkovi koji zamene
plejer kod nas". What holds (`odbori.quiet`, `page.fragment`, `odbori._links`):
- On a day the hall is not in the calendar and a committee, a hearing or a conference is (all day, also once they are
  over), the hall's last day steps aside: no day's card with faces, no recording of it in the player, no "Šta se desilo",
  "Svi govori" or "Ko je koliko govorio". One line stays, "Sala: poslednji dan sednice, 25. novembar →", to the day's page
  on the site where there is one (a day read from the recording); else the same line folds the review (`<details
  id="dan-sale">`). No sentence of why. A day with the hall in the calendar, or with nothing else announced, is as before;
  a link to a speech of that day still plays it.
- The one player stays for the list's "Gledaj" and "Snimak": the one held (`dsk-held`), shown when something on air is
  offered in it, and hidden again with the offer (odbori.js); as before, the page moves then, which happens when a sitting
  goes on or off air, never on a refresh that changes nothing.
- Kept as they were, as they are not the past day's: "Sažetak dana na mejl" (the hall's days go on; it is the page's one
  ask after the list), "Dnevni red" (the sitting that goes on, folded to one line), "Podrži". The line on top ("Ne
  zaseda", the hall's next item) is not changed here: the conductor asks the maintainer.
- A row's links are only those that stand in for our player: the broadcaster's channels while the row has no "▶ Gledaj"
  (its channel not sure or not on air yet), the recording elsewhere (a file not in the archive, else YouTube) while it has
  no "▶ Snimak". No notice, announcement, page, minutes, report or document of the Assembly's; `odbori.json` and the
  site's file keep them (for the sitting's processing and committees' pages later). Our own pages of the bills on its
  agenda ("Na dnevnom redu:") stay until the maintainer says otherwise. A row with nothing more to open has no fold.

**"Danas u Skupštini" as one card by the hour; a committees' day without the line on top; no "Da li ste znali" (2 Dec
2026).** The maintainer, 2 Dec 2026: "Ulepšaj kalendar"; asked what he meant, "Mislio sam i na karticu, velicinu,
dizajn"; shown two looks at 390 px (A, a card for each event; B, one card with the events grouped by the hour), "B"; of
"NE ZASEDA" and the hall's next item on a day of committees, "Oba nek se sklone"; of the links to our pages of laws and
the facts at the foot, "Linkovi ka zakonima ostaju ali bih ili sklonio ili znantno unapredio da li ste znali na dnu"
(the conductor chose to take it off: quicker and sure; bettering it would be work of its own). What holds
(`odbori.row`, `_rows`, `day_list`; `page._status`; the styles' `.dsk-*`):
- One card (the page's cards' line and radius), the events grouped by the hour, the hour said once on the left; the
  hall a group of its own, first. Hour and name at the size read on a phone (`--t-3`, 18 px); a row is at least 44 px,
  and where it opens a chevron says so.
- A row says above its name only what is news: "uživo" (red, with a dot, as the hall's) or "završena"; an hour to come
  says nothing but its hour ("zakazana" is gone from the rows). The kind is said once under the heading ("16 sednica
  odbora", the words the jump line already had) and in a row only where it is not the kind more than half the rows are
  of: one rule for every list.
- Past groups quieter (a muted tint and hour), the next hour's group marked by a dark bar on the left, a group on air by
  a red bar and a red tint, its rows taller, "▶ Gledaj" under the name at 44 px. The button's text is the page's
  background, for contrast in the dark theme too.
- "Danas sledeće" above the list is gone: what is next is marked in the list, so the same row is not said twice in a row.
  The box of the next day with anything stays when today has nothing more. The player's wait for a choice is a pill.
- A day the hall is not in the calendar and something else is (`odbori.quiet`): no line on top, neither "Ne zaseda" nor
  "na redu: …"; the page begins with its heading, then the player when it offers something, then the day's list. A day
  with the hall, and a day with nothing announced, keep the line. A convened sitting's card on top stays (it is news of
  the hall, not that it does not sit).
- "Da li ste znali" is off the live page on every day (`waiting_part` gone, its two words with it); the site still
  makes the facts in `mikrofon-cekanje.json`, whose other parts the page uses (the next sitting, notices, the agenda,
  corrections). The links to our pages of laws in a row stay.
- On a phone the list of 16 sittings is about 1.75 screens (it was one at the small size).

**A committees' day without the card of the hall's agenda (2 Dec 2026).** The maintainer, 2 Dec 2026, looking at the live
page on a day of committees: "Dnevni red nema smisla ovde". On a day the hall is not in the calendar and something else
is (`odbori.quiet`), the card "Dnevni red" (the hall's sitting, "4 od 6 tačaka gotovo") is not drawn (`page.fragment`),
in the whole page and in the part asked for again (`/deo`) alike; no new words. Nothing hangs on it on such a day: the
script only counts a press on its line (`live.js`, `#dnevni-red`), the folds keep what is open by id, and `dnevni-red`
in `steps.py` is the site's anchor of the Rules, not this card. A day with the hall, and a day with nothing announced,
keep the card. "Kept as they were" above no longer holds for it.

**No link to a broadcast elsewhere (2 Dec 2026).** The maintainer, 2 Dec 2026, of the rows' "Prenosi uživo (Videonet) ↗":
"linkovi isto ne rade" (it led to www.videonet.co.rs/nsrsSvi.htm, which takes no connection from his network, nor from
the live service's: `live-service.md`, the same day); offered the Assembly's own pages of broadcasts in its place ("Prenos
na sajtu Skupštine ↗"), "nema potrebe da stavljamo prenos na sajtu skupstine ako imamo plejer kod nas koji radi kao i
switcher izmedju kanala". What holds (`odbori._links`, `odbori.js`):
- A row has no link to a broadcast elsewhere: no "Prenosi uživo (Videonet) ↗", no Assembly's page; the words and
  `BROADCASTS` are gone. The link to a recording elsewhere, where our player cannot play it, stays as it was.
- Where the browser cannot play a stream, not even with hls.js, the player says its one short line ("Ovaj pregledač ne
  pušta prenos na našoj strani.") and nothing more: "Otvori prenos kod emitera ↗" is gone. "▶ Gledaj" keeps the stream's
  own player as its address, for a page without the script.
- Measured the same day, for the record: the Assembly's pages of broadcasts (committees `prenosi/sednice-odbora-i-ostalih-
  radnih-tela.2094.html`, hearings `javna-slusanja.2084.html`, conferences `konferencije-za-novinare.2086.html`) answer
  from here, but each plays in a frame from www.videonet.co.rs, which does not.

**The player chooses among every channel that goes (2 Dec 2026).** The maintainer, 2 Dec 2026: "nema potrebe da stavljamo
prenos na sajtu skupstine ako imamo plejer kod nas koji radi kao i switcher izmedju kanala". What holds (`odbori.chooser`,
`skupstina.Today.going`, `odbori.js`):
- With more than one broadcast going, a button for each right under the player (the styles' `order` follows the
  player's): the hall first while it sits, then each known channel (`odbori.STREAMS`) whose stream goes, asked from
  here once a minute for every channel that shows a title (`check_streams`), from a fresh reading only.
- A button is named by our short name where the channel is joined to one row for sure (then it is that row's choice, as
  its "▶ Gledaj"), else by the broadcaster's title without its date and hour (`channel_name`), in the page's script. So
  a broadcast not surely joined to a row can be watched too, its name taken from the channel itself, never guessed;
  "▶ Gledaj" in a row stays only where the join is sure.
- One player, never two sounds; the one that plays is marked (`aria-pressed`, filled); buttons at least 44 px, by
  keyboard and touch; a press does not scroll the page. The group's name for screen readers is the page's "Uživo
  sada"; no new words. One broadcast or none: no chooser.

**A row of the day's list does not open (2 Dec 2026).** The maintainer, 2 Dec 2026, looking at the live page: "nema
potrebe da mozemo otvorati odbore samo da bi videli ime i salu, skloni tu opciju". What holds (`odbori.row`, `top`):
- A row is a plain row: the hour, what is news of it, the short name, its button ("▶ Gledaj", "▶ Snimak") where there is
  one; no `<details>`, no chevron. The room is off the page (in the row and in the box of one broadcast on air).
- What a row had besides the name and the room, our pages of the bills on its agenda ("Na dnevnom redu: …") or its
  recording elsewhere, stands under the name as a quiet line of links (`.dsk-z`), not behind a fold: one line of links
  is not worth a press to open. The hall's row has no "↑ sala" (its word is gone).
- The full name and which sitting are for screen readers in place of the short name (visually hidden, the short one
  hidden from them), where the two differ.
- Measured at 390 px: a row at least 47 px, the buttons 44 px; light and dark, Latin and Cyrillic looked at. With no
  fold there is nothing a refresh of the part could open or close.
- "Ostalo u kalendaru" (the Speaker's meetings and the like) still opens: it is a list, not a row's name and room.

**A finished sitting's summary under its row (2 Dec 2026).** The maintainer read the first summary (the Committee on
Environmental Protection, 2 Dec) and approved it; asked whether it may go on the page beside the sitting's row, and
whether what is from the Assembly's notice and what from the transcript should be said, "moze na stranu - nek stoji / 2
u redu je ovako". What holds (`odbori.summary`, `row`; the field `sazetak` of an event in `mikrofon-skupstina.json`: [{"t":
a sentence in Latin, "izvor": "objava" | "prepis"}]):
- A finished row (or one whose hour has passed) with a summary shows it under its name as text, at `--t-2`, in the
  page's own colour: not muted as the rest of the past, while the row still reads as over ("završena", the hour muted,
  the past group's tint). Its name is not muted either.
- After each run of sentences from one source, quiet and small, where they are from: "objava Skupštine" or "automatski
  prepis" (new words, shown to the maintainer before they go live). A sentence of no known source is left out. On the
  Cyrillic page the text is transliterated as the rest.
- The first sentence stands, the rest under "još" (a new word), the one place a row opens; the fold keeps its state over
  a refresh by its id (`sz-<event>`). Measured at 390 px on an evening of 17 finished sittings each with a three-sentence
  summary, the list in screens of 844 px: without summaries 2.5, all folded 3.6, one sentence 6.6, two 8.9, in full
  10.5. The first sentence is the notice's (what was decided) as a rule, the most said in the least room.
- Without the field the row is as it was.

**What is known of a sitting opens under its row, before it begins too (2 Dec 2026).** The maintainer, 2 Dec 2026: "mozda
pod time da se rasiri info o sednici cak i pre nego sto pocne mozemo staviti na primer ko su clanovi, ko je predsednik
ako znamo koja je tema itd". What holds (`odbori.info`, `row`, `parts`; `skupstina.Today.tela`):
- One fold, "još", under a committee's (or hearing's) row whatever its state, where anything is known; once over, the
  summary's first sentence stands above it. Inside, short blocks with quiet headings, in this order: the rest of the
  summary; "Dnevni red", the sitting's agenda as its notice gives it (the event's `dnevni_red`, only when the notice was
  read cleanly; without it nothing); "Predsednik" and "Zamenik predsednika" once elected; "Članovi", each linked to our
  MP's page where the name is one MP's, with the group, quiet. The words are the Assembly's own for these roles
  ("Dnevni red" the page had); "Predsednik", "Zamenik predsednika" and "Članovi" are new on the live page.
- Membership only: nothing anywhere of who was at a sitting, no count of those present.
- The data: the site's `mikrofon-skupstina.json` carries once, beside "dani", `tela`: {the body's full name (an event's
  `telo`): {"predsednik", "zamenik": {"ime", "adresa": "poslanik/<slug>", "grupa"}, "clanovi": [the same, by surname]}}
  (the worker of the calendar, the same day); the service keeps the last good copy, the logging's feed does not carry it.
  A link is drawn only for an address of the form `poslanik/<slug>`.
- A conference has no body: no members; its title says who holds it. A row with nothing known has no fold, as before.
- The fold keeps its state over a refresh by its id; its button is 44 px; a member's row is about 44 px.

**Our bills right under the agenda (2 Dec 2026).** The conductor, of the first look at the fold: the line "Na dnevnom redu:
…" (our pages of the bills) stood at its foot, under the members. Where the row has a fold it is right under "Dnevni red"
(`odbori.info`): an item of the agenda that names one of the bills word for word (the matched title within the item,
either script) is itself the link to its page, and the line keeps only the bills no item names; with no agenda the line
is the fold's first block after the summary. A row without a fold keeps the line under its name, as before.
- Ready, not on (`odbori.MEMBERS_FOLDED`, False): the members folded once more into one line "Članovi (N)" inside the
  fold, kept open over a refresh by its id (`cl-<event>`); the conductor's proposal to the maintainer, not yet answered.

**The members folded; every fold closes again plainly (2 Dec 2026).** The maintainer, 2 Dec 2026, of the words
"Predsednik", "Zamenik predsednika", "Članovi" and of the members open or folded: "Može za te reči, nek stoji sklopljen /
Daj opciju da se kartice sklope nazad isto". What holds (`odbori.MEMBERS_FOLDED`, `FOOT`; `odbori.js`):
- The members are one line "Članovi (N)" inside the row's fold (`MEMBERS_FOLDED` True).
- Open, a fold's line ("još", "Članovi (N)") stays where it was with its arrow turned up and closes it: a disclosure,
  its state told to screen readers, by the keyboard as by touch, 44 px. No new word.
- A long open part (over 0.6 of the screen) also has, at its foot, a round 44-px button with the same arrow turned up,
  for touch and the mouse only (out of the tab order, hidden from screen readers, as the line on top does the same for
  them). Closed from there, the page is moved by what went, so the fold's line stands where the button was: nothing
  jumps and the row stays in view.
- The folds keep their state over a refresh of the part (live.js, by their ids), and so does the button at the foot.
- The committees from the logging's state too (2 Dec 2026, agreed with the calendar's worker): its `kalendar.tela` carries
  the committees with an event today or tomorrow, in the site's form (a chair and deputy also with "izvor": "sastav" or
  "obavestenje" and "dan"), so a chair newly elected reaches the page within ten minutes. While that state's calendar is
  fresh (20 minutes, as its days), each committee it carries takes the site's entry's place whole; the others stay the
  site's (`skupstina.Today.bodies`). The page draws "izvor" and "dan" nowhere.

**"Danas u Skupštini" as three wholes (2 Dec 2026).** The maintainer, looking at the live schedule: "ulepsaj malo
trenutni kalendar / ne svidja mi se kako je podeseno da se kartice otvaraju pa onda ima jos jedno otvaranje / dodatno
sve izgleda mnogo bazicno"; of the three looks the conductor drew (A a line of time, B three wholes, C cards with faces):
"B". What holds (`odbori.day_list`, `card`, `info`; live.css; odbori.js):
- Three wholes, each by the hour: "Uživo sada" (a dark card for each broadcast going, the name large, "od HH.MM",
  "▶ Gledaj"; from the second on a size smaller), "Sledeće" (close rows of the hour and the name, the next marked),
  "Završeno" (cards with the hour, "završena", the name, the summary's first sentence with its source, and in one row
  "▶ Snimak" and the chair's and the deputy's faces; one with neither summary nor recording a small card, its name
  alone). The hall first and on its own while it sits; "Ostalo u kalendaru" one grey line at the end. The one new word,
  the third's heading: "Završeno" / "Завршено" (the maintainer, of "Završeno" proposed: "Može Završeno").
- A sitting whose hour has passed and is neither on air nor over stays among "Sledeće", quiet, for an hour after its
  own (it may be late, or on air on no channel we know); then it stands among "Završeno" with no state said (`LATE_WAIT`).
- Every card opens once, where there is anything to show: its line is the control (a round sign, turned up once open);
  inside, all at once: the rest of the summary, the agenda with our bills, the chair and the deputy as a face with the
  name and the role, the members as a grid of faces with the given name and surname, each linked to our MP's page. No
  "još" pills, no fold in a fold ("Članovi (N)" is gone). The faces are the portraits the site serves (`foto` in `tela`,
  the calendar's worker, #455), round, in a ring of the list's colour (`lista`, as `page.LIST_COLOURS`), of a fixed size
  and loaded only once a card is opened; the initials where there is none. Membership only. `MEMBERS_SHOWN` leaves the
  members out by one switch, should the data prove wrong (all of today's are of one group: the Assembly's page says so).
- The player and "Uživo sada" say nothing twice: the chooser under the player is gone, its buttons are the cards (a
  channel joined to no card for sure is a card of its own, by its title); where the player offers the one broadcast on
  air, its card has no "Gledaj"; the card that plays is marked (`dsk-gleda`).
- An opened card stays open over a refresh by its id, in whichever whole it then stands; a long one closes at its foot
  too, the page moved by what went.
- At 390 px, with today's 18 events and all closed: 2.0 screens before they begin, 2.8 at noon with four on air, 2.5 in
  the evening.
- A sitting seen on air today whose channel stopped is among "Završeno" at once, with no word of a state (2 Dec 2026, the
  conductor, at 14.05 on the real day: 13.20 and 13.40 stood under "Sledeće" after they had been on air): state "bila"
  (`odbori.state_of`, `what["bila"]`). The service keeps what it saw on air by the day (`skupstina.Today.seen`), and
  after a start reads the day's lines of the logging once (`kanali.csv` beside `stanje.json` on `belezenje`, through
  the same API; `Today.seed`), so a restart keeps it without `/data`; only today's lines count. One never seen on air
  stays among "Sledeće" for the hour after its own as before, but after what is still to come, quiet; then among
  "Završeno".
- A committee the logging's state carries keeps the site's portrait and list of a person where the state's entry has
  none (`skupstina._with_faces`, by the same address; 2 Dec 2026, the conductor: a state made by code older than #455
  drew the faces as initials). The state's own values win; nothing else is taken from the site's entry.

## Returning browsers (23 Dec 2026)

To see whether readers come back between sittings, count a visible page load once per UTC day per browser
origin. Only the last UTC day is kept locally. Send one daily category to the existing counter, without
an identifier or date. Skip unavailable storage. The report in tools/uses.py shows the share of today's
measured browsers seen before, not cohort retention. A reset or a new browser starts again. Old visits
cannot be recovered. Publish the counter allowlist before the live script.

## Broadcast view (24 Dec 2026)

The player and its actions stay outside the replaced fragment. The current speaker, the topic and newest
turns lead the live view. Notes and bookmarks are separate views. Keep the original click to load the
broadcast, the existing audio availability check and the player's own transport. Reuse the existing
player clock for the return to live and timestamp links. Store up to 50 bookmarks locally and render
their labels as text. The November demonstration's footage and clock are never a live source.

## Before committees go on air (24 Dec 2026)

Give the next scheduled time the same navy and gold as the player. Show a short extract from the
first agenda item and the item count. The whole notice stays in the existing disclosure, which keeps
its id across refreshes. Equal start times get equal weight. A scheduled time never implies a stream.

### 25 Dec 2026 · Committee recordings on idle days

The site publishes fourteen past days alongside the upcoming fortnight. With no sitting, hearing,
conference or active channel today, feature the newest playable committee recording and up to two
more distinct recordings, dated and linked to the shared player. Keep the next schedule and the
last plenary day accessible. With no recording keep the existing fallback. A direct speech link
continues to open its own recording. No archive downloads until playback is requested.
