# The family's look

What makes the sites of javni-uvid look like one family (20 Nov 2026, the maintainer's decision: the same fonts
and base colours on every site, and every site links the others). A site's own colours stay where they carry its
data (a vote, a warning, a list).

This folder is a copy. It is written in `javni-uvid/osnova` (`shared/design/`): change it there, never here.

| File | What |
|---|---|
| `osnova.css` | The font (Literata for headings, the system font for text), the page's base colours in both themes, the scale of letter sizes, the bar and the footer block. Values are `--ju-*`. |
| `fonts/` | Literata (OFL), served by the site itself. |
| `sites.json` | The family and its sites: address, name and a line on each, in both scripts. |
| `family.html` | The bar's, the footer block's and the theme switch's markup, to be written the same on every site; the head's line that applies the theme. |
| `tema.js` | The theme switch's buttons: light, dark or as the device, kept in the browser under `tema`. |
| `telefon.md` | The rules for pages on a phone, each with its source and how it is checked (`tools/telefon_emulacija.py`). |

## How a site uses it

1. Its build copies `osnova.css` and `fonts/` beside its own stylesheet, and every page loads `osnova.css` first.
2. Its own stylesheet takes the page's colours, the fonts and the sizes from the `--ju-*` values and declares no
   font or base colour of its own. `--ju-wide` is set to the width of the site's header.
3. Every page begins with the bar and ends with the footer block, as in `family.html`, filled from `sites.json`
   in the page's script, the site itself marked `aria-current="page"` in the bar.
   On a phone (640 px and less) the bar is not shown where the page ends with the block, which names the same sites (25 Nov
   2026, the maintainer: 44 px of every first screen).
4. The reader's theme is the family's switch (29 Nov 2026, the maintainer: "Ujednači prekidače"): three buttons
   after the footer block (light, dark, as the device), `tema.js` copied beside `osnova.css`, and the head's line from
   `family.html` before the stylesheets. It sets `data-theme` on the root; without a choice the reader's system
   decides. A site that kept a choice under another key moves it to `tema` once, in its own head line.

A new site is added to `sites.json` here; the others show it after their next copy and build.
