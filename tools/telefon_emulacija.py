# /// script
# requires-python = ">=3.12"
# dependencies = ["playwright"]
# ///
"""The published pages on emulated phones, against the phone rules (docs/decisions/telefon.md).

    uv run tools/telefon_emulacija.py <out dir> [name ...]

Seven pages (the home page, "Sednice", a day, an MP, a law, "Zakoni", the live page), each loaded once per setting:
Chromium at 360, 390, 412 and 430 px and WebKit (Safari's engine) at 390 and 430; the browser's text size 1.3x and
2x (Chromium's default font size through the DevTools protocol, which scales what is in rem); page zoom 130% and
200% (the layout width shrinks, as Android Chrome applies the system's text size); forced colours, light and dark;
reduced motion; and WCAG 1.4.12's text spacing injected. Per page and setting it writes what overflows the screen
and which elements cause it, clipped text, text sizes, targets under 24 and 44 px, what moves, the headings, and
paragraph and sentence lengths at 390 px, into <out dir>/telefon.json, with a picture of the first screen.

Emulation, not a phone: what the system's own text size does on an iPhone or a Samsung, what a screen reader says,
sunlight and the thumb need a real phone (the checklist is in docs/decisions/telefon.md). It reads the published
site and builds nothing; the counter and the analytics are blocked, so nothing is counted. One load per page and
setting with a pause between. `playwright install chromium webkit` once, or Edge is used for Chromium.
"""
import json
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

PAGES = [
    ("pocetna", "https://zailiprotiv.rs/cir/"),
    ("sednice", "https://zailiprotiv.rs/cir/sednice"),
    ("dan", "https://zailiprotiv.rs/cir/govornici/2026-11-25"),
    ("poslanik", "https://zailiprotiv.rs/cir/poslanik/bakic-jovo"),
    ("zakon", "https://zailiprotiv.rs/cir/zakon/"
              "zakon-o-posebnim-postupcima-radi-realizacije-projekta-revitalizacije-i-razvoja"),
    ("zakoni", "https://zailiprotiv.rs/cir/zakoni"),
    ("uzivo", "https://mikrofon.zailiprotiv.rs/cir/"),
]
# A generic browser's signature: nothing about the project in what it sends
ANDROID = ("Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) "
           "Chrome/131.0.0.0 Mobile Safari/537.36")
IPHONE = ("Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) "
          "Version/18.1 Mobile/15E148 Safari/604.1")
BLOCK = ("glasovi.zailiprotiv.rs", "cloudflareinsights", "/cdn-cgi/rum")
SPACING = ("* { line-height:1.5 !important; letter-spacing:.12em !important; word-spacing:.16em !important }"
           " p { margin-bottom:2em !important }")

# (name, engine, css width, height, device scale, default font px, media, injected css)
RUNS = [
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
      && !e.matches('.sr, .sr *, .visually-hidden'); }).map(e => name(e) + ' «' + e.innerText.trim().slice(0, 20) + '»');
  const by = {}; let chars = 0;
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (w.nextNode()) { const p = w.currentNode.parentElement, n = w.currentNode.textContent.trim().length;
    if (!n || !p || !vis(p)) continue; const f = Math.round(parseFloat(getComputedStyle(p).fontSize) * 10) / 10;
    by[f] = (by[f] || 0) + n; chars += n; }
  const under = lim => chars ? Math.round(100 * Object.entries(by).filter(([f]) => +f < lim).reduce((a, [, n]) => a + n, 0) / chars) : null;
  const inline = e => e.tagName === 'A' && getComputedStyle(e).display === 'inline' && e.closest('p, li')
    && e.closest('p, li').textContent.length > e.textContent.length + 20;
  const taps = [...document.querySelectorAll('a[href], button, input, select, summary, [role=button]')].filter(vis).filter(e => !inline(e));
  const small = n => taps.filter(e => { const r = e.getBoundingClientRect(); return r.height < n || r.width < n; });
  const moving = all.filter(e => { const s = getComputedStyle(e); return (s.animationName !== 'none' && parseFloat(s.animationDuration) > 0)
    || s.transitionDuration.split(',').some(d => parseFloat(d) > 0); }).map(name);
  const main = document.querySelector('main') || document.body;
  const heads = [...document.querySelectorAll('h1, h2, h3')].filter(vis).map(h => h.tagName + ' ' + h.textContent.trim().slice(0, 40)
    + ' (' + parseFloat(getComputedStyle(h).fontSize) + ' px)');
  const ps = [...main.querySelectorAll('p, li, blockquote')].filter(vis)
    .filter(p => p.textContent.trim().length > 80 && !p.querySelector('p, li') && !p.closest('blockquote'));
  const paras = ps.map(p => { const s = getComputedStyle(p); const lh = parseFloat(s.lineHeight) || parseFloat(s.fontSize) * 1.2;
    const t = p.textContent.trim().replace(/\s+/g, ' ');
    return {lines: Math.round(p.getBoundingClientRect().height / lh), words: t.split(/(?<=[.!?…])\s+/).map(x => x.split(/\s+/).length)}; });
  const sentences = paras.flatMap(p => p.words);
  return {
    width: vw, page_width: document.documentElement.scrollWidth, wider: document.documentElement.scrollWidth > vw + 1,
    wide_by: count(wide), clipped: count(clipped), root_px: parseFloat(getComputedStyle(document.documentElement).fontSize),
    sizes: Object.entries(by).sort((a, b) => b[1] - a[1]).slice(0, 8), under16: under(16), under14: under(14),
    screens: +(document.documentElement.scrollHeight / vh).toFixed(1), targets: taps.length,
    under24: small(24).length, under44: small(44).length, under24_by: count(small(24).map(name)),
    moving: count(moving), headings: heads.slice(0, 20),
    paragraphs: paras.length, over8_lines: paras.filter(p => p.lines > 8).length, over10_lines: paras.filter(p => p.lines > 10).length,
    sentences: sentences.length, over25_words: sentences.filter(n => n > 25).length, longest_sentence: Math.max(0, ...sentences),
  };
}"""


def main() -> None:
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    only = set(sys.argv[2:])
    pages = [p for p in PAGES if not only or p[0] in only]
    res: dict = {}
    with sync_playwright() as p:
        browsers = {}
        for run, engine, w, h, dsf, font, media, css in RUNS:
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
                page.route("**/*", lambda r: r.abort() if any(b in r.request.url for b in BLOCK) else r.continue_())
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
                    page.screenshot(path=str(out / f"{name}-{run}.png"))
                except Exception as e:  # noqa: BLE001  one page failing does not stop the others
                    r = {"error": str(e)[:300]}
                res.setdefault(name, {})[run] = r
                print(f"{name:9} {run:15}", "" if "error" in r else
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
