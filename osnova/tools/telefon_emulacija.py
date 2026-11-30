# /// script
# requires-python = ">=3.12"
# dependencies = ["playwright==1.65.2"]  # the same in .github/workflows/telefon.yml
# ///
"""A site's published pages on emulated phones, against the family's phone rules (design/telefon.md).

    uv run osnova/tools/telefon_emulacija.py tools/telefon.json <out dir> [name ...] [--sve] [--podesavanja c390,...] [--grana]

Moved here from javni-uvid/zailiprotiv and javni-uvid/izborna-analiza on 29 Nov 2026 (the maintainer: "2 da"): the
measuring script (MEASURE), the settings (RUNS) and the loop are theirs; a project's pages are in its own
`tools/telefon.json`:

    {"site": "https://example.rs/", "static_dir": "src/pkg/static", "block": ["cloudflareinsights", "/cdn-cgi/rum"],
     "pages": {"pocetna": "", "opstina": "novi-sad/"}, "all": {"o-sajtu": "about.html"}}

`pages` are the pages most read, each loaded once per setting; `--sve` adds `all`, one page of every other kind the
site builds, and keeps a picture only of a page that is wider than its screen or cuts text. `--podesavanja` is the
settings to run (all of RUNS when not given). `--grana` serves the site's own stylesheets and scripts (whatever is
under `/static/` on the site) from `static_dir` instead of the published ones, so a branch's CSS is measured on the
published pages before it is merged: what a template changes is not seen this way. `block` are requests not made
(a counter of visits, so nothing is counted). The **telefon** workflow runs it on a runner.

Settings: Chromium at 320, 360, 390, 412 and 430 px and WebKit (Safari's engine) at 390 and 430; the browser's text
size 1.3x and 2x (Chromium's default font size through the DevTools protocol, which scales what is in rem); page
zoom 130% and 200% (the layout width shrinks, as Android Chrome applies the system's text size); forced colours,
light and dark; reduced motion; and WCAG 1.4.12's text spacing injected. Per page and setting it writes what
overflows the screen and which elements cause it, clipped text, text sizes, targets under 24 and 44 px, what moves,
the headings, and paragraph and sentence lengths, into <out dir>/telefon.json, with a picture of the first screen.

Emulation, not a phone: what the system's own text size does on an iPhone or a Samsung, what a screen reader says,
sunlight and the thumb need a real phone. It reads the published site and builds nothing. One load per page and
setting with a pause between, with a generic browser's signature. `playwright install chromium webkit` once, or
Edge is used for Chromium.
"""
import json
import mimetypes
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

# A generic browser's signature: nothing about the project in what it sends
ANDROID = ("Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) "
           "Chrome/131.0.0.0 Mobile Safari/537.36")
IPHONE = ("Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) "
          "Version/18.1 Mobile/15E148 Safari/604.1")
SPACING = ("* { line-height:1.5 !important; letter-spacing:.12em !important; word-spacing:.16em !important }"
           " p { margin-bottom:2em !important }")

# (name, engine, css width, height, device scale, default font px, media, injected css)
RUNS = [
    ("c320", "chromium", 320, 700, 3, None, {}, None),
    ("c360", "chromium", 360, 780, 3, None, {}, None),
    ("c390", "chromium", 390, 844, 3, None, {}, None),
    ("c412", "chromium", 412, 915, 2.625, None, {}, None),
    ("c430", "chromium", 430, 932, 3, None, {}, None),
    ("w390", "webkit", 390, 844, 3, None, {}, None),
    ("w430", "webkit", 430, 932, 3, None, {}, None),
    ("tekst130", "chromium", 390, 844, 3, 21, {}, None),
    ("tekst200", "chromium", 390, 844, 3, 32, {}, None),
    ("zoom130", "chromium", 300, 649, 3.9, None, {}, None),
    ("zoom200", "chromium", 195, 422, 6, None, {}, None),
    ("prisilne", "chromium", 390, 844, 3, None, {"forced_colors": "active"}, None),
    ("prisilne-tamno", "chromium", 390, 844, 3, None, {"forced_colors": "active", "color_scheme": "dark"}, None),
    ("bez-pokreta", "chromium", 390, 844, 3, None, {"reduced_motion": "reduce"}, None),
    ("razmaci", "chromium", 390, 844, 3, None, {}, SPACING),
]

MEASURE = r"""() => {
  const vw = document.documentElement.clientWidth, vh = innerHeight;
  const vis = e => { const r = e.getBoundingClientRect(), s = getComputedStyle(e);
    return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none'; };
  // text for screen readers only (1 px, clipped), by itself or inside such a box
  const hidden = e => { for (let p = e; p && p !== document.body; p = p.parentElement) { const s = getComputedStyle(p), r = p.getBoundingClientRect();
    if ((r.width <= 1 && r.height <= 1) || s.clipPath === 'inset(50%)' || s.clip === 'rect(0px, 0px, 0px, 0px)') return true; } return false; };
  const name = e => e.tagName.toLowerCase() + (typeof e.className === 'string' && e.className.trim()
    ? '.' + e.className.trim().split(/\s+/).slice(0, 2).join('.') : '');
  const inScroller = e => { for (let p = e.parentElement; p && p !== document.body; p = p.parentElement)
    if (getComputedStyle(p).overflowX !== 'visible') return true; return false; };
  const count = list => { const o = {}; for (const k of list) o[k] = (o[k] || 0) + 1;
    return Object.entries(o).sort((a, b) => b[1] - a[1]).slice(0, 6); };
  const all = [...document.querySelectorAll('body *')].filter(vis);
  // what reaches past the screen, outside a scrolling box (the widest culprit is usually the last listed)
  const wide = all.filter(e => e.getBoundingClientRect().right > vw + 1.5 && !inScroller(e)
    && getComputedStyle(e).position !== 'fixed').map(name);
  // text cut off by its box (a nowrap line that spills over but stays readable is not counted)
  const clipped = all.filter(e => { const s = getComputedStyle(e);
    return (s.overflowX === 'hidden' || s.overflowX === 'clip' || s.textOverflow === 'ellipsis')
      && e.scrollWidth > e.clientWidth + 2 && (e.innerText || '').trim().length > 1 && e.children.length < 4
      && !e.matches('.sr, .sr *, .visually-hidden') && !hidden(e); }).map(e => name(e) + ' «' + e.innerText.trim().slice(0, 20) + '»');
  const by = {}; let chars = 0;
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (w.nextNode()) { const p = w.currentNode.parentElement, n = w.currentNode.textContent.trim().length;
    if (!n || !p || !vis(p)) continue; const f = Math.round(parseFloat(getComputedStyle(p).fontSize) * 10) / 10;
    by[f] = (by[f] || 0) + n; chars += n; }
  const under = lim => chars ? Math.round(100 * Object.entries(by).filter(([f]) => +f < lim).reduce((a, [, n]) => a + n, 0) / chars) : null;
  const inline = e => e.tagName === 'A' && getComputedStyle(e).display === 'inline' && e.closest('p, li')
    && e.closest('p, li').textContent.length > e.textContent.length + 20;
  // what can be pressed: not inside a closed fold (Chromium still gives it a size), not text for screen readers only
  const taps = [...document.querySelectorAll('a[href], button, input, select, summary, [role=button]')].filter(vis)
    .filter(e => !inline(e) && !hidden(e) && !(e.closest('details:not([open])') && !e.matches('details:not([open]) > summary')));
  const small = n => taps.filter(e => { const r = e.getBoundingClientRect(); return r.height < n || r.width < n; });
  // WCAG 2.5.8: an undersized target passes when a 24 px circle on its centre meets no other target (nor such circle)
  const boxes = taps.map(e => { const r = e.getBoundingClientRect(); return {e, x: r.left + r.width / 2, y: r.top + r.height / 2, r}; });
  const fails258 = boxes.filter(a => (a.r.width < 24 || a.r.height < 24) && boxes.some(b => b !== a && (
    Math.hypot(Math.max(b.r.left - a.x, 0, a.x - b.r.right), Math.max(b.r.top - a.y, 0, a.y - b.r.bottom)) < 12
    || ((b.r.width < 24 || b.r.height < 24) && Math.hypot(a.x - b.x, a.y - b.y) < 24)))).map(a => a.e);
  // what moves: a duration of a millisecond or more (computed in seconds); a site's reduced-motion rule leaves .01ms
  const lasts = v => v.split(',').some(d => parseFloat(d) >= 0.001);
  const moving = all.filter(e => { const s = getComputedStyle(e); return (s.animationName !== 'none' && lasts(s.animationDuration))
    || lasts(s.transitionDuration); }).map(name);
  const main = document.querySelector('main') || document.body;
  const heads = [...document.querySelectorAll('h1, h2, h3')].filter(vis).map(h => h.tagName + ' ' + h.textContent.trim().slice(0, 40)
    + ' (' + parseFloat(getComputedStyle(h).fontSize) + ' px)');
  const ps = [...main.querySelectorAll('p, li, blockquote')].filter(vis)
    .filter(p => p.textContent.trim().length > 80 && !p.querySelector('p, li') && !p.closest('blockquote'));
  const paras = ps.map(p => { const s = getComputedStyle(p); const lh = parseFloat(s.lineHeight) || parseFloat(s.fontSize) * 1.2;
    const t = p.textContent.trim().replace(/\s+/g, ' ');
    return {lines: Math.round(p.getBoundingClientRect().height / lh), words: t.split(/(?<=[.!?…])\s+/).map(x => x.split(/\s+/).length)}; });
  const sentences = paras.flatMap(p => p.words);
  // the scale of headings (telefon.md 15, 48, 49) and the outline (86)
  const body = parseFloat(getComputedStyle(document.body).fontSize), h1 = document.querySelector('h1');  // h1 ÷ the body's text
  const msizes = new Set(); const mw = document.createTreeWalker(main, NodeFilter.SHOW_TEXT);
  while (mw.nextNode()) { const p = mw.currentNode.parentElement; if (mw.currentNode.textContent.trim() && p && vis(p)) msizes.add(Math.round(parseFloat(getComputedStyle(p).fontSize) * 10) / 10); }
  const levels = [...document.querySelectorAll('main h1, main h2, main h3, main h4')].filter(vis).map(h => +h.tagName[1]);
  const skips = levels.filter((l, i) => i && l > levels[i - 1] + 1).length;
  // tables wider than their box outside a scrolling box (36, 54), and how many keep their header in view (55)
  const tables = [...main.querySelectorAll('table')].filter(vis);
  const tables_wide = tables.filter(t => t.getBoundingClientRect().width > vw + 1 && !inScroller(t)).length;
  const tables_long = tables.filter(t => t.getBoundingClientRect().height > vh);
  return {
    width: vw, page_width: document.documentElement.scrollWidth, wider: document.documentElement.scrollWidth > vw + 1,
    wide_by: count(wide), clipped: count(clipped), root_px: parseFloat(getComputedStyle(document.documentElement).fontSize),
    sizes: Object.entries(by).sort((a, b) => b[1] - a[1]).slice(0, 8), under16: under(16), under14: under(14),
    screens: +(document.documentElement.scrollHeight / vh).toFixed(1), targets: taps.length,
    under24: small(24).length, under44: small(44).length, under24_by: count(small(24).map(name)),
    fail_258: fails258.length, fail_258_by: count(fails258.map(name)),
    moving: count(moving), headings: heads.slice(0, 20),
    paragraphs: paras.length, over8_lines: paras.filter(p => p.lines > 8).length, over10_lines: paras.filter(p => p.lines > 10).length,
    sentences: sentences.length, over25_words: sentences.filter(n => n > 25).length, longest_sentence: Math.max(0, ...sentences),
    h1_ratio: h1 ? +(parseFloat(getComputedStyle(h1).fontSize) / body).toFixed(2) : null, h1_count: document.querySelectorAll('h1').length,
    sizes_main: [...msizes].sort((a, b) => a - b), heading_skips: skips,
    tables: tables.length, tables_wide, tables_long: tables_long.length,
    tables_long_sticky: tables_long.filter(t => [...t.querySelectorAll('th')].some(th => getComputedStyle(th).position === 'sticky')).length,
  };
}"""


def route(r, site: str, block: list[str], static: Path | None) -> None:
    """The config's `block` not loaded; with --grana, the site's own /static/ files from the branch's folder."""
    url = r.request.url.split("?", 1)[0].split("#", 1)[0]
    if any(b in url for b in block):
        return r.abort()
    if static and url.startswith(site) and "/static/" in url:
        f = static / url.rsplit("/static/", 1)[1]
        if f.is_file():
            return r.fulfill(body=f.read_bytes(), content_type=mimetypes.guess_type(f.name)[0] or "text/plain")
    return r.continue_()


def main() -> None:
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    conf = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    site, block = conf["site"], conf.get("block", [])
    out = Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    args = sys.argv[3:]
    pick = args[args.index("--podesavanja") + 1].split(",") if "--podesavanja" in args else None
    static = Path(conf["static_dir"]) if "--grana" in args else None
    names = {a for a in args if not a.startswith("--") and a != (",".join(pick) if pick else None)}
    kinds = {**conf["pages"], **(conf.get("all", {}) if "--sve" in args else {})}
    pages = [(n, site + u) for n, u in kinds.items() if not names or n in names]
    runs = [r for r in RUNS if not pick or r[0] in pick]
    every = "--sve" in args
    res: dict = {}
    with sync_playwright() as p:
        browsers = {}
        for run, engine, w, h, dsf, font, media, css in runs:
            if engine not in browsers:
                try:
                    browsers[engine] = getattr(p, engine).launch()
                except Exception:  # noqa: BLE001  no downloaded Chromium: the system's Edge
                    browsers[engine] = p.chromium.launch(channel="msedge")
            for name, url in pages:
                ctx = browsers[engine].new_context(
                    viewport={"width": w, "height": h}, device_scale_factor=dsf, is_mobile=True, has_touch=True,
                    user_agent=IPHONE if engine == "webkit" else ANDROID, locale="sr-RS")
                page = ctx.new_page()
                page.route("**/*", lambda r: route(r, site, block, static))
                if media:
                    page.emulate_media(**media)
                if font:
                    cdp = ctx.new_cdp_session(page)
                    cdp.send("Page.enable")
                    cdp.send("Page.setFontSizes", {"fontSizes": {"standard": font, "fixed": round(font * 13 / 16)}})
                try:
                    page.goto(url, wait_until="load", timeout=45000)
                    page.wait_for_timeout(1200)
                    if css:
                        page.add_style_tag(content=css)
                        page.wait_for_timeout(300)
                    r = page.evaluate(MEASURE)
                    if not every or r["wider"] or r["clipped"]:
                        page.screenshot(path=str(out / f"{name}-{run}.png"))
                except Exception as e:  # noqa: BLE001  one page failing does not stop the others
                    r = {"error": str(e)[:300]}
                res.setdefault(name, {})[run] = r
                print(f"{name:15} {run:15}", "" if "error" in r else
                      f"width {r['page_width']}/{r['width']}  clipped {sum(n for _, n in r['clipped'])}  "
                      f"<16px {r['under16']}%  <24px {r['under24']}  moving {sum(n for _, n in r['moving'])}",
                      r.get("error", ""), flush=True)
                ctx.close()
                time.sleep(0.8)
        for b in browsers.values():
            b.close()
    (out / "telefon.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
