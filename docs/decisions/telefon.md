# The phone: rules for how pages look and work on a phone

Four visits in five are on phones (design rule 7 in `site.md`). This file is the base a change to a page is checked
against: twelve principles, then the rules they come from, each with its source and how it is checked. Gathered on
28 Nov 2026 from standards (WCAG 2.2), tested systems (GOV.UK, USWDS, Apple, Material, the UK's Analysis Function,
ONS), measured research (NN/g's studies, Rello 2016, Dyson's review, Brehmer 2019, WebAIM's survey) and style
guides, and measured on the published pages at the time; the dated notes, the measurements and the pictures are in
the conductor's folder (`slicni-sajtovi/`, `prakse-telefon/`), not here. Kind of source: **R** measured research,
**S** a standard or a tested system, **O** opinion or house style. Where sources disagree, what we follow is said
below the tables.

## Twelve principles

1. **The main number first, with its words.** A number never stands alone, and colour is never the only sign of
   which is "za" and which "protiv".
2. **The reader chooses the size.** Running text 17–18 px, 16 px the floor, everything in rem, so that it grows when
   the reader makes text bigger.
3. **Few sizes, little that is big.** Three or four text sizes on a page, at most two big things on a screen; bold
   is the exception, not half the page.
4. **Everything wraps.** No line of text is `nowrap` but a short number, no grid column refuses to shrink
   (`minmax(0, 1fr)`); checked at the browser's text at 2×, not only at 320 px.
5. **Cyrillic is about 9% wider** than the same text in Latin: every button, tab and header is checked in Cyrillic
   with the longest real name.
6. **A list for things of one kind, a card for mixed things.** The same figure in the same place in every row;
   numbers right-aligned in tabular figures.
7. **A chart is drawn for the phone, not shrunk:** horizontal bars, the label on the mark rather than a legend, no
   text under 12 px, marks 3:1 against the background and their neighbour or a white gap between.
8. **Touch, not a mouse.** An action is 44 px; nothing only in `title` or on hover; a press shows at once; touch is
   told by the device (`pointer: coarse`, `hover: none`), not by the width.
9. **Short and in order.** The summary first, at most two levels of folding; a paragraph at most 8 lines on a
   phone, the site's own sentence at most 20–25 words; MPs' words are never cut but opened whole (principle 6).
10. **Calm.** Motion up to 200 ms, stopped under reduced motion; nothing moves on by itself while the reader reads.
11. **For those who listen.** The h1 is the page's title, every section has a heading (screen reader users find
    things by headings first), a skip link, landmarks, names on every control; an abbreviation spelled out once.
12. **After a large change, a real phone:** one Android and one iPhone, the checklist below.

## How it is checked

- **`gh workflow run telefon`** (inputs `strane`, `podesavanja`) runs the tool on a runner over one page of every kind
  (`--sve`, 44 pages) and keeps `telefon.json` and pictures of what fails; the workers' computer has no memory for it.
  **`uv run tools/telefon_emulacija.py <out dir> [page …]`** loads the published home page, "Sednice", a day, an MP,
  a law, "Zakoni" and the live page on emulated phones: Chromium at 360/390/412/430 px and WebKit at 390/430, the
  browser's text at 1.3× and 2×, page zoom 130% and 200%, forced colours, reduced motion and WCAG 1.4.12's text
  spacing; it writes what overflows and why, clipped text, sizes, small targets, what moves, the headings and the
  lengths of paragraphs and sentences. Emulation, not a phone.
- **On real phones (15 minutes, one Android and one iPhone):** the home page's first screen without scrolling; the
  bottom bar and the script switch with one thumb, right then left; a law's result and a tap on the chamber, then
  back; a paragraph read at arm's length and in daylight; the system's largest text (Android: display → font size,
  Chrome's text scaling 150%; iPhone: text size, Safari's aA at 150%) on the home page, a law and the live page;
  "podeli" on a day and the selects on "Zakoni"; dark mode; the live page loads nothing before a press; landscape;
  then TalkBack or VoiceOver over the home page, a law's result and a speaker. Each step: fine / in the way / broken,
  with a screenshot where it is not fine.

## The rules

### Layout and the first screen

| # | Rule | Source | Checked by |
|---|---|---|---|
| 1 | Fits 320 px with no sideways scrolling (but tables and charts in a scrolling box) | [WCAG 1.4.10](https://www.w3.org/WAI/WCAG22/Understanding/reflow.html) S | `scrollWidth` at 320 |
| 2 | A `viewport` meta, zoom not forbidden | [Lighthouse](https://developer.chrome.com/docs/lighthouse/seo/font-size) S | the meta's content |
| 3 | The first screen holds the page's main fact and action (57% of viewing time above the fold, 74% in two screens; desktop study) | [NN/g](https://www.nngroup.com/articles/scrolling-and-attention/) R | the main fact's top < 844 at 390 |
| 4 | The first screen is not crowded: one title, a short lead, few items | [NN/g](https://www.nngroup.com/articles/defer-secondary-content-for-mobile/) O | targets in the first screen |
| 5 | It shows there is more (no false bottom) | NN/g (as 3) R | a block cut by the screen's lower edge |
| 6 | Header and bars take little height (about 15%) | [NN/g](https://www.nngroup.com/articles/mobile-ux/) O | fixed and sticky heights ÷ screen |

### Navigation

| # | Rule | Source | Checked by |
|---|---|---|---|
| 7 | 4–5 main destinations visible, not behind a hamburger (hidden menus used 57% against 86%) | [NN/g](https://www.nngroup.com/articles/hamburger-menus/) R | by eye |
| 9 | A bottom bar of 3–5 destinations, not actions, always there | [Android](https://developer.android.com/develop/ui/compose/components/navigation-bar), Apple S | by eye |
| 10 | Every icon has a word | [NN/g](https://www.nngroup.com/articles/icon-usability/) R | by eye; accessible names |
| 12 | Tabs are short and fit the width | [NN/g](https://www.nngroup.com/articles/tabs-used-right/) O | `scrollWidth` of the tab row |

### Type and reading

| # | Rule | Source | Checked by |
|---|---|---|---|
| 13, 67 | Running text 17–18 px, 16 the floor for labels and dense tables (comprehension rose up to 18 pt; GOV.UK moved phones from 16 to 19 px) | [Rello 2016](https://editingresearch.byu.edu/?p=10398) R, [GOV.UK](https://design-system.service.gov.uk/get-started/new-type-scale/) S, [Apple](https://developer.apple.com/tutorials/data/design/human-interface-guidelines/typography.json) S | share of characters under 16 px; paragraphs' size |
| 14 | Nothing under 11–12 px, and no figure in the smallest step | [Lighthouse](https://developer.chrome.com/docs/lighthouse/seo/font-size) S | smallest size, what it carries |
| 15, 49 | The page title 1.6–2× the text, a section heading 1.1–1.45× (design systems' values, no study) | [GOV.UK](https://design-system.service.gov.uk/styles/type-scale/), Apple, Material S | h1 and h2 size ÷ 16 |
| 17, 68 | Line height 1.45–1.6 for text, 1.1–1.3 for headings | [USWDS](https://designsystem.digital.gov/components/typography/) S, WCAG 1.4.8 S | `lineHeight ÷ fontSize` |
| 19, 69 | 35–55 characters a line on a phone; text is never made smaller to reach 45–90 (shorter lines cost no comprehension) | [Dyson 2004](https://stu.westga.edu/~ssynan1/literacy/Dyson.pdf) R, [Butterick](https://practicaltypography.com/line-length.html) O | characters ÷ rendered lines |
| 20, 72 | The site's own sentences: check every one over 25 words (20 for Serbian, which has no articles) | [GOV.UK](https://guidance.publishing.service.gov.uk/writing-to-gov-uk-standards/writing-guidelines/clear-language/) O | words per sentence, quotes excepted |
| 48 | Three or four text sizes in a page's content | [NN/g](https://www.nngroup.com/articles/visual-hierarchy-ux-definition/) O, GOV.UK S | distinct sizes in `main` |
| 50 | At most two big things on a screen | NN/g (as 48) O | elements ≥ 24 px in the first screen |
| 51 | Headings differ from text by size and weight; no capitals in longer lines | [NN/g](https://www.nngroup.com/articles/layer-cake-pattern-scanning/) R, [Butterick](https://practicaltypography.com/headings.html) O | weight, `text-transform` |
| 52 | Bold on at most 30% of the text, better 10% | [NN/g](https://www.nngroup.com/articles/formatting-long-form-content/) O | bold characters ÷ all in `main` |
| 70 | Cyrillic about 9% wider than Latin (+8.2 to 9.9% in six fonts; a Serbian localiser's "8%"): room in every fixed-width label | [Mozilla 1165989](https://bugzilla.mozilla.org/show_bug.cgi?id=1165989) | clipped labels in Cyrillic |
| 71 | A paragraph at most 5 sentences and 8 lines at 390 px (10 the ceiling); a long quote shows its start and opens whole | [GOV.UK](https://guidance.publishing.service.gov.uk/writing-to-gov-uk-standards/writing-guidelines/clear-language/) O | `height ÷ lineHeight` |
| 73 | Summary first (inverted pyramid); folding at most two levels deep | [NN/g](https://www.nngroup.com/articles/inverted-pyramid/), [NN/g](https://www.nngroup.com/articles/progressive-disclosure/) O | by eye; nested `details` |
| 74 | Headings carry their sense in the first two words; no questions, no "Детаљније" | [NN/g](https://www.nngroup.com/articles/f-shaped-pattern-reading-web-content/) R, [GOV.UK](https://guidance.publishing.service.gov.uk/writing-to-gov-uk-standards/writing-guidelines/clear-structure/) O | headings ending in "?" |
| 75 | No "reading age" target (GOV.UK's "9" rests on a heuristic and is gone from its guidance; no Serbian formula); understanding is tested with readers (cloze: every sixth word removed, 60% right) | [NN/g](https://www.nngroup.com/articles/cloze-test-reading-comprehension/) O | readers |
| 76 | A term explained at first use, an abbreviation spelled out once, visibly (`abbr title` is not read on touch) | GOV.UK O, [WCAG 3.1.4](https://www.w3.org/WAI/WCAG22/Understanding/abbreviations.html) S | by eye |

### Touch

| # | Rule | Source | Checked by |
|---|---|---|---|
| 22 | Every target at least 24×24 (links in running text exempt) | [WCAG 2.5.8](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html) S | boxes of `a, button, summary, input, select` |
| 23, 89 | Main controls 44–48 px; older hands miss small targets; the chamber's seats are not targets | [WCAG 2.5.5](https://www.w3.org/WAI/WCAG22/Understanding/target-size-enhanced.html) S, [Material](https://m3.material.io/foundations/designing/structure) 48 dp S, [NN/g](https://www.nngroup.com/articles/usability-for-senior-citizens/) R | as 22, at 44 |
| 24 | 8 px between targets | [web.dev](https://web.dev/articles/accessible-tap-targets) S | gaps |
| 26, 92 | Everything works with one hand, either; what matters in the lower part of the screen | [Hoober](https://www.uxmatters.com/mt/archives/2013/02/how-do-users-really-hold-mobile-devices.php) R | a real phone |
| 77 | A tap answers within 0.1 s: the browser's tap highlight kept, or `:active` | [NN/g](https://www.nngroup.com/articles/response-times-3-important-limits/) R, [MDN](https://developer.mozilla.org/en-US/docs/Web/CSS/-webkit-tap-highlight-color) | `-webkit-tap-highlight-color`, `:active` |
| 78 | Hover styles only under `@media (hover: hover)`, or they stick after a tap | MDN | `:hover` outside the guard |

### Cards, lists, folds, sticky things

| # | Rule | Source | Checked by |
|---|---|---|---|
| 28 | Things compared are a list, not cards; cards for mixed things | [NN/g](https://www.nngroup.com/articles/cards-component/) O | by eye |
| 29 | The same figure in the same place in every row | NN/g (as 28) O | x of the figure across rows |
| 30 | What every reader needs is not folded; a fold is for what some need (a flat list beat folds 72.7% to 61.8%) | [GOV.UK](https://insidegovuk.blog.gov.uk/2022/11/21/improving-the-design-of-subtopic-pages/) R | by eye |
| 31 | A fold's heading says how much is inside | [NN/g](https://www.nngroup.com/articles/mobile-accordions/) O | by eye |
| 32 | Opening a fold does not move the page | NN/g (as 31) O | scroll position before and after |
| 35 | A sticky bar never covers the focused element | [WCAG 2.4.11](https://www.w3.org/WAI/WCAG22/Understanding/focus-not-obscured-minimum.html) S | `scroll-padding-bottom` |
| 91 | A `details` keeps its open/closed marker, or VoiceOver does not say the state | [O'Hara](https://www.scottohara.me/blog/2022/09/12/details-summary.html) O | VoiceOver on an iPhone |

### Data

| # | Rule | Source | Checked by |
|---|---|---|---|
| 36, 54 | A wide table stacks into blocks or scrolls sideways with its first column held, one or the other | [USWDS](https://designsystem.digital.gov/components/table/) S, [NN/g](https://www.nngroup.com/articles/mobile-tables/) O | the table at 390 |
| 55 | A table taller than the screen keeps its header in view or has filters | NN/g (as 36) O | `th` position |
| 56 | Numbers compared are right-aligned, in tabular figures | [GOV.UK](https://design-system.service.gov.uk/components/table/) S, [Analysis Function](https://analysisfunction.civilservice.gov.uk/policy-store/data-visualisation-tables/) S | `font-variant-numeric`, x across rows |
| 57 | The label on the mark; a legend only when labels do not fit, in the marks' order | [Analysis Function](https://analysisfunction.civilservice.gov.uk/policy-store/data-visualisation-charts/) S, [Urban](https://urbaninstitute.github.io/graphics-styleguide/) S | by eye |
| 53, 58 | Colour never alone says which number is which | [WCAG 1.4.1](https://www.w3.org/WAI/WCAG22/Understanding/use-of-color.html) S, [Analysis Function](https://analysisfunction.civilservice.gov.uk/policy-store/data-visualisation-colours-in-charts/) S | the page in greyscale |
| 59 | For and against in blue and orange, the pair that survives colour blindness | [Datawrapper](https://www.datawrapper.de/blog/colorblindness-part2) O, [Okabe & Ito](https://jfly.uni-koeln.de/color/) O | ΔE under simulated deutan, protan, tritan |
| 38, 60 | Marks 3:1 against the background; neighbours 3:1 or a white gap | [WCAG 1.4.11](https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html) S, Analysis Function S | contrast of fills |
| 61 | Nothing only on hover or in `title`; every chart works by touch | [USWDS](https://designsystem.digital.gov/components/data-visualizations/) S | `title`, `:hover`, a tap |
| 62 | A small chart is drawn again, not shrunk; no text in it under 12 px | [data.europa.eu](https://data.europa.eu/apps/data-visualisation-guide/scaling-charts) O, [ONS](https://service-manual.ons.gov.uk/data-visualisation/guidance/axes-and-gridlines) S | rendered size of text in scaled SVGs |
| 63 | On a phone, horizontal bars and linear forms rather than round ones (linear faster, as accurate) | [Brehmer 2019](https://www.microsoft.com/en-us/research/publication/visualizing-ranges-over-time-on-mobile-phones-a-task-based-crowdsourced-evaluation/) R, [FT](https://github.com/Financial-Times/chart-doctor/tree/main/visual-vocabulary) O | by eye |
| 64 | A big number carries its unit and meaning beside it | [Datawrapper](https://www.datawrapper.de/blog/text-in-data-visualizations) O | by eye |
| 65 | A chart's title may state a finding only as a computed fact, the same for every law, MP and group (principles 1 and 3) | [ONS](https://service-manual.ons.gov.uk/data-visualisation/guidance/chart-text) S | by eye |
| 66 | The lists' colours stay apart for colour-blind readers, with the values written too | [Datawrapper](https://www.datawrapper.de/blog/colorblindness-part1) O | ΔE under simulation |

### Colour, contrast, dark

| # | Rule | Source | Checked by |
|---|---|---|---|
| 37 | Text 4.5:1 in both themes | [WCAG 1.4.3](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html) S | the site's test (design rule 2) |
| 85 | Text that is read 7:1; grey carries nothing that matters | [WCAG 1.4.6](https://www.w3.org/WAI/WCAG22/Understanding/contrast-enhanced.html) S | contrast of the tokens |
| 39 | Light by default, dark by the system, a switch by hand | [NN/g](https://www.nngroup.com/articles/dark-mode/) R | by eye |
| 88 | In forced colours (Windows high contrast) data stay visible, keys too | WCAG 1.4.11 S | the tool's forced-colours run |

### Speed, motion, feedback

| # | Rule | Source | Checked by |
|---|---|---|---|
| 41 | LCP ≤ 2.5 s, INP ≤ 200 ms, CLS ≤ 0.1 for 75% of loads | [web.dev](https://web.dev/articles/defining-core-web-vitals-thresholds) S | `tools/vitals.py` |
| 42 | Images have their size, late content its reserved place | [web.dev](https://web.dev/articles/optimize-cls) S | CLS |
| 44 | No spinner for waits under 1 s; past 10 s, progress and a way out | [NN/g](https://www.nngroup.com/articles/progress-indicators/) O | by eye |
| 79 | Feedback about 100 ms, a change of screen 200–300 ms, never over 400–500 ms | [NN/g](https://www.nngroup.com/articles/animation-duration/) O, Material tokens S | durations in the CSS |
| 80 | All that is not essential stops under `prefers-reduced-motion` | [WCAG 2.3.3](https://www.w3.org/WAI/WCAG22/Understanding/animation-from-interactions.html) S | the tool's reduced-motion run |
| 81 | Nothing moves on by itself while the reader reads; if it does, it can be paused | [WCAG 2.2.1, 2.2.2](https://www.w3.org/WAI/WCAG22/Understanding/pause-stop-hide.html) S | by hand |

### Forms

| # | Rule | Source | Checked by |
|---|---|---|---|
| 45 | Fields at least 16 px, or the iPhone zooms when they are tapped | [Judis](https://www.stefanjudis.com/notes/mobile-safari-doesnt-zoom-into-form-inputs-with-minimum-16px) O | fields' size |
| 46 | A field's label visible, not only inside it | [GOV.UK](https://design-system.service.gov.uk/components/text-input/) S | by eye |
| 47 | The right keyboard (`type="email"`, `autocomplete`) | Baymard O | attributes |

### For every reader

| # | Rule | Source | Checked by |
|---|---|---|---|
| 82 | Text follows the size the reader chose: nothing on `body` or `:root` in px, sizes in rem; later `<meta name="text-scale">` and Safari's `-apple-system-body`, tested to 200–300% | [Chrome](https://developer.chrome.com/docs/modern-web-guidance/guides/accessibility/respect-os-text-scale) S, [Roselli](https://adrianroselli.com/2026/02/honoring-mobile-os-text-size.html) O | the tool's text runs |
| 83 | At 200% text nothing leaves the screen or overlaps | [WCAG 1.4.4](https://www.w3.org/WAI/WCAG22/Understanding/resize-text.html) S | the tool's 2× text run |
| 84 | The page survives WCAG's text spacing (line 1.5, letters 0.12, words 0.16) | [WCAG 1.4.12](https://www.w3.org/WAI/WCAG22/Understanding/text-spacing.html) S | the tool's spacing run |
| 86 | Every section has a heading; the h1 is the page's title (71.6% of screen reader users look by headings first) | [WCAG 2.4.10](https://www.w3.org/WAI/WCAG22/Understanding/section-headings.html) S, [WebAIM](https://webaim.org/projects/screenreadersurvey10/) R | the headings' outline |
| 87 | A skip link, landmarks, a name on every `nav` and control | WebAIM R, [WCAG 2.4.1, 4.1.2](https://www.w3.org/WAI/WCAG22/Understanding/bypass-blocks.html) S | the page's landmarks |
| 90 | Interruptions can be put off or turned off | [WCAG 2.2.4](https://www.w3.org/WAI/WCAG22/Understanding/interruptions.html) S | by eye |
| 93 | A large change is tried on one Android and one iPhone | MDN, WebAIM R | the checklist above |

## Where sources disagree, and what we follow

- **Text size:** 15–25 (Butterick), 16 (USWDS, Material), 17 (Apple), 19 (GOV.UK). We follow **17–18 for running
  text, 16 the floor**: GOV.UK raised phones from 16 to 19 on its research, and Rello measured gains up to 18.
- **Line length against size:** Butterick wants 45–90 characters on a phone too; Dyson found shorter lines cost no
  comprehension. **Size wins**: 35–55 characters on a phone.
- **Line height:** 1.29–1.32 (Apple, GOV.UK) against 1.5 (USWDS, WCAG AAA, Material). **1.5** for summaries and
  speeches.
- **Label or legend:** Datawrapper moves labels into a legend on phones; the Analysis Function and Urban label the
  mark and call a legend a risk to WCAG 1.4.1. **The mark**, since our bars are one to a row.
- **A title stating the finding against neutrality:** ONS asks the finding in the title; principles 1 and 3 forbid
  a judgement. **Only a computed fact, the same for all.**
- **WCAG 2 or APCA for contrast:** WCAG 2 is the standard; APCA (not adopted) shows dark mode's grey weak. **WCAG 2**,
  APCA only to lighten dark mode's greys.
- **The chamber's seats as targets:** WCAG 2.5.8 lets them pass because the roll call holds the same links; NN/g
  finds older hands miss small targets. **Not targets**: the chamber is one picture and one control.
- **Folds:** NN/g and Baymard find them safe on phones, GOV.UK measured a flat list better. **What the reader came for
  is not folded.**
- **The hamburger:** most similar sites have only one; NN/g measured visible navigation used more. **The bottom bar.**
- **How text follows the reader:** Chrome says leave the root alone and opt in with the meta; Safari needs
  `-apple-system-body`; Android Chrome without the meta already zooms the page. **In order:** `body` in rem, then
  rows that wrap, only then the meta and Safari's rule.
- **The European Accessibility Act** does not reach this site as far as could be established (a closed list of
  consumer services, microenterprises exempt, Serbia outside the EU); WCAG 2.2 AA stays the yardstick.

## Decisions

- **The base and the tool** (28 Nov 2026, the conductor, on the worker's proposal): the rules live here, the dated
  notes and pictures in the conductor's folder; `tools/telefon_emulacija.py` measures the published pages and builds
  nothing.
- **Bigger text does not widen the page** (28 Nov 2026, rule 83): at the browser's text at 2x every page but the home
  page was 400-530 px wide on a 390 px phone. Grids of cards take `minmax(min(100%, …), 1fr)`, the footer's columns
  fall to one when two do not fit, the phone's head is a row that wraps (the tools no longer laid over the name),
  headings, paragraphs and facts break a word longer than their column, and what stays on one line at the usual size
  (a time beside a date, "Kako računamo", the four tabs of "Skupština") may wrap under `@media (max-width: 19em)`: a
  query in em follows the browser's text size, so no phone matches it at the usual 16 px. Checked by pictures of the
  pages at 320 and 390 px before and after, pixel for pixel the same. WCAG 1.4.12's spacing does not cut "podeli" or
  "Poslanici" (they spill over and stay readable; the tool counted any `nowrap` overflow as cut, no longer).
- **Which number is which, not by colour alone** (28 Nov 2026, rules 58, 56, 60, 88): "Zakoni" writes "142 za · 21
  protiv" where it wrote "142 : 21" in blue and orange, each number three figures wide so the numbers stand one under
  the other; the chamber's seat that did not vote is a dark ring, no longer a grey 1.31:1 to the absent seats' grey,
  and its dot in the key a ring too, so it stays in forced colours (which drop backgrounds); a bar's parts are parted
  by a thin line of the page's colour, as neighbours such as "protiv" and "uzdržan" are 1.07:1 to each other.
- **Hover only where there is a mouse** (28 Nov 2026, rule 78): every rule with `:hover` on the site (the live
  page later) stands under `@media (hover: hover)` (a rule mixing hover with focus is split, the focus part staying as it
  was), so a tap on a phone does not leave a button or a fold looking hovered. A new hover style goes under it too.
- **Measured on a runner, not on the workers' computer** (28 Nov 2026, the conductor, after a run over all the site's
  kinds of page was stopped there for lack of memory): the **telefon** workflow runs the tool with `--sve`; locally only
  one page at a time, when a fix needs a look.
- **The runner reads with a phone's font** (29 Nov 2026): the first runs of **telefon** found six pages wider than
  320 px that fit on a phone; the runner's `system-ui` was DejaVu Sans, much wider than Android's Roboto (and Windows'
  Segoe UI, where they fit). The workflow installs Roboto and makes it `system-ui` and `sans-serif` before measuring.
- **Every kind of page at the reader's 2x text** (29 Nov 2026, the pass over the whole site, PRIMENA): of 39 kinds of
  page 16 ran past a 390 px screen, and Podrži past 320. Grids of tiles, faces and facts take `min(100%, …)`, a box that
  scrolls never widens its parent (`.scroll`), the tables of groups that had no such box are in one, a row's title and
  an `h4` break a word longer than their column; and under `@media (max-width: 19em)`, last in the sheet and with
  `!important` where phone rules with doubled classes stood above it, tiles and facts go to one column, what is kept on
  one line wraps (`.nowrap`, the Rules' counts, "za · protiv"), and inline text in the content may break a long word.
  At the usual size the pages are the same pixel for pixel (images that had not decoded aside); the account number on
  Podrži loses its letter spacing under 340 px so it stays whole.
- **What the tool counts as a target or as cut text** (29 Nov 2026): it counted the links inside closed folds (Chromium
  still gives them a size) and the headings kept for screen readers (1 px, clipped) as small targets and as text cut
  by WCAG's spacing; read again without them and with WCAG 2.5.8's spacing (an undersized target passes when a 24 px
  circle on its centre meets no other), no kind of page fails 2.5.8 and none cuts visible text. The tool now leaves
  both out and reports `fail_258` beside the plain count of targets under 24 and 44 px.
- **Tall tables keep no header in view on a phone** (29 Nov 2026): every one taller than a screen but the roll call is
  also wider than it, so it scrolls sideways in its box, and a header cannot stick to the screen inside a box that
  scrolls (the roll call passes rule 55 by its filters). A header in view needs such tables narrowed or turned into
  blocks on a phone, as the law's table of groups is: a change of look, the maintainer's.
- **What is read is at the reading size, and the law page to the scale** (29 Nov 2026, the maintainer: "Sredi i
  prilagodi", "Dobro"). On a phone the notes that are sentences (`p.label`: where a part is from and how; the foot
  notes; the vote's fine print; the quiz's note; the day summary's label) go from 14 to 18 px, grey as before; lines of
  names, dates and lists stay at 14. The law page had seven sizes; it keeps 14, 18, 24 and the title's, the debate's
  lead number taking the title's size and the vote's buttons the text's. Pages grow by 0 to 470 px (Varnice most).
- **The wide tall tables, one kind at a time** (29 Nov 2026, the maintainer: "napravi nacrte pa ih sam implementiraj";
  drafts and notes in the conductor's `prakse-telefon/tabele/`). The groups' table (Grupe, U brojkama, a convocation)
  is narrowed on a phone to what is compared down its columns (the group, za, protiv, how often it votes as its
  majority), fits the screen and keeps its header in view; a group's size and presence are on its page, which its
  name links to. At the reader's larger text it scrolls in its box again.
- **Tables read a row at a time are a block per row on a phone** (29 Nov 2026, the same pass): the convocations in
  numbers (seven columns; narrowed would drop three numbers the convocation's page does not have) and a group's areas
  (the areas' names kept even a narrowed table wider than the screen) each number by its column's word (`.gv-k`, the
  header's words); an MP's votes the date and the vote on one line and the law under them. No sideways scrolling, so
  no header to keep in view; on a wider screen they are tables as before.
