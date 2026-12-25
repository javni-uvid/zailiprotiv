"""The picture shown when a law's page is shared (og:image): its name, the day and the final vote. Drawn at build
time with the site's own typeface, so nothing comes from another server."""
from __future__ import annotations

from pathlib import Path

VERSION = 3  # raise when the drawing changes, so cached pictures are drawn again
W, H, PAD = 1200, 630, 72
FG, MUTED, ZA, PROTIV, PROTIV_BAR, REST = "#111111", "#555555", "#1f5fa8", "#c2410c", "#e0782f", "#e8e8e8"
FONTS = Path(__file__).parent / "og"


def wrap(draw, text: str, font, width: int, lines: int) -> list[str]:
    out, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if draw.textlength(trial, font=font) <= width:
            line = trial
            continue
        out.append(line)
        line = word
        if len(out) == lines:
            break
    else:
        out.append(line)
        return out
    out[-1] = out[-1].rstrip(" ,:;") + " …"
    return out


def draw(path: Path, title: str, when: str, counts: dict, note: str = "", seats=None) -> None:
    """`seats` ((x, y, vote) from `site.hemicycle`) draws the vote as the chamber, for a law; without them the
    counts are a bar (an MP's votes are not seats)."""
    from PIL import Image, ImageDraw, ImageFont
    bold = lambda size: ImageFont.truetype(str(FONTS / "Literata-Bold.ttf"), size)
    regular = lambda size: ImageFont.truetype(str(FONTS / "Literata-Regular.ttf"), size)
    im = Image.new("RGB", (W, H), "#ffffff")
    d = ImageDraw.Draw(im)
    # The mark: the chamber as one arc, for and against.
    d.arc((PAD, 50, PAD + 76, 126), 180, 302, fill=ZA, width=13)
    d.arc((PAD, 50, PAD + 76, 126), 311, 360, fill=PROTIV, width=13)
    x = PAD + 92
    for word, color in (("Za", ZA), (" ili ", FG), ("Protiv", PROTIV)):  # the masthead
        d.text((x, 52), word, font=bold(40), fill=color)
        x += d.textlength(word, font=bold(40))
    d.line((PAD, 116, W - PAD, 116), fill=FG, width=4)
    d.text((PAD, 140), when + (f" · {note}" if note else ""), font=regular(30), fill=MUTED)
    size = 68 if len(title) <= 60 else 54
    y = 190
    for line in wrap(d, title, bold(size), W - 2 * PAD, 3 if not seats or size < 68 else 2):
        d.text((PAD, y), line, font=bold(size), fill=FG)
        y += int(size * 1.16)
    if counts is None:  # the site's own picture: no vote to show
        d.text((PAD, 520), "zailiprotiv.rs", font=regular(40), fill=MUTED, anchor="ls")
        im.quantize(48).save(path)
        return
    za, protiv, total = counts["za"], counts["protiv"], sum(counts.values()) or 1
    x = PAD
    for text, font, color in ((str(za), bold(84), ZA), (" za", regular(40), ZA), ("   ", regular(40), FG),
                              (str(protiv), bold(84), PROTIV), (" protiv", regular(40), PROTIV)):
        d.text((x, 520), text, font=font, fill=color, anchor="ls")
        x += d.textlength(text, font=font)
    if seats:  # the chamber, bottom right
        k, ox, oy, r = 1.3, W - PAD - 442, 372, 5.6
        fill = {"za": ZA, "protiv": PROTIV_BAR, "ostali": "#c9ccd3"}
        for sx, sy, kind in seats:
            cx, cy = ox + sx * k, oy + sy * k
            d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=fill[kind])
        im.quantize(48).save(path)
        return
    bar_y, full = 548, W - 2 * PAD
    d.rectangle((PAD, bar_y, W - PAD, bar_y + 22), fill=REST)
    a = round(full * za / total)
    d.rectangle((PAD, bar_y, PAD + a, bar_y + 22), fill=ZA)
    d.rectangle((PAD + a, bar_y, PAD + a + round(full * protiv / total), bar_y + 22), fill=PROTIV_BAR)
    im.quantize(48).save(path)  # a few flat colours: a fifth of the size


# The share picture of a law or a bill (9 Dec 2026, the maintainer chose "A" of three drawn: "upečatljivo, deo opisa ili
# ceo opis"): dark, a kicker, the name in white, the summary's first lines, and at the foot the final vote (a law) or
# the call to vote before the MPs (a bill). The summary is the model's, so its source is said under it.
DARK_VERSION = 2  # 2: the proposing MPs' faces (9 Dec 2026)
BG, WHITE, SOFT, FAINT = "#121212", "#ffffff", "#d6d6d6", "#9a9a9a"
ZA_DARK, PROTIV_DARK, WARN, WARN_DARK = "#7cc0f5", "#ff9a52", "#b06a00", "#e3b25e"


def _mark(d, x: int, y: int, size: int) -> None:
    """The masthead in the dark theme's colours."""
    from PIL import ImageFont
    font = ImageFont.truetype(str(FONTS / "Literata-Bold.ttf"), int(size * .52))
    d.arc((x, y, x + size, y + size), 180, 302, fill=ZA_DARK, width=max(4, size // 6))
    d.arc((x, y, x + size, y + size), 311, 360, fill=PROTIV_DARK, width=max(4, size // 6))
    xx = x + size + 12
    for word, color in (("Za", ZA_DARK), (" ili ", WHITE), ("Protiv", PROTIV_DARK)):
        d.text((xx, y + 2), word, font=font, fill=color)
        xx += d.textlength(word, font=font)


def dark(path: Path, kicker: str, title: str, gist: str, counts: dict | None = None, new: bool = False,
         faces: tuple = ()) -> None:
    """A law (with `counts`, its final vote) or a bill waiting (without: the call to vote). `new` puts "NOVO" before
    the kicker. `gist` is the memorandum's summary, or empty. `faces`: ((name, picture file or ""), …), the proposing
    MPs, at the foot between the vote and the masthead (at most three; the rest as "+N")."""
    from PIL import Image, ImageDraw, ImageFont
    bold = lambda size: ImageFont.truetype(str(FONTS / "Literata-Bold.ttf"), size)
    regular = lambda size: ImageFont.truetype(str(FONTS / "Literata-Regular.ttf"), size)
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    p = 64
    d.rectangle((0, 0, W, 10), fill=ZA if counts else WARN)
    x = p
    if new:
        tw = d.textlength("NOVO", font=bold(26))
        d.rounded_rectangle((x, 52, x + tw + 28, 92), 6, fill=WARN)
        d.text((x + 14, 55), "NOVO", font=bold(26), fill=BG)
        x += tw + 46
    d.text((x, 55), kicker.upper(), font=bold(26), fill=ZA_DARK if counts else WARN_DARK)
    size = 66 if len(title) < 45 else 54
    y = 112
    for line in wrap(d, title, bold(size), W - 2 * p, 2):
        d.text((p, y), line, font=bold(size), fill=WHITE)
        y += int(size * 1.12)
    if gist:
        y += 18
        for line in wrap(d, gist, regular(31), W - 2 * p, 3 if size == 66 else 2):
            d.text((p, y), line, font=regular(31), fill=SOFT)
            y += 44
        d.text((p, y + 4), "Sažetak predlagačevog obrazloženja (AI model)", font=regular(20), fill=FAINT)
    if counts:
        x = p
        for text, font, color in ((str(counts.get("za", 0)), bold(76), ZA_DARK), (" za   ", regular(36), ZA_DARK),
                                  (str(counts.get("protiv", 0)), bold(76), PROTIV_DARK), (" protiv", regular(36), PROTIV_DARK)):
            d.text((x, H - 48), text, font=font, fill=color, anchor="ls")
            x += d.textlength(text, font=font)
    else:
        t = "Glasaj pre poslanika"
        tw = d.textlength(t, font=bold(32))
        d.rounded_rectangle((p, H - 112, p + tw + 44, H - 52), 10, fill=WHITE)
        d.text((p + 22, H - 104), t, font=bold(32), fill=BG)
    if faces:
        _faces(im, d, faces, regular, bold)
    _mark(d, W - p - 300, H - 96, 46)
    im.quantize(64).save(path)


def _faces(im, d, faces: tuple, regular, bold) -> None:
    """The proposers' round portraits in a row, and the name when there is one, above the masthead on the right."""
    from PIL import Image, ImageDraw
    size, x, y = 84, 1200 - 64, 630 - 220
    shown = list(faces[:3])
    rest = len(faces) - len(shown)
    label = shown[0][0] if len(faces) == 1 else (f"+{rest}" if rest else "")
    x_end = x
    if label:
        font = bold(28) if len(faces) == 1 else bold(34)
        d.text((x, y + size // 2), label, font=font, fill=WHITE, anchor="rm")
        x -= d.textlength(label, font=font) + 18
    for name, pic in reversed(shown):
        x -= size
        ring = Image.new("L", (size, size), 0)
        ImageDraw.Draw(ring).ellipse((0, 0, size - 1, size - 1), fill=255)
        face = None
        if pic:
            try:
                with Image.open(pic, formats=("JPEG", "PNG")) as portrait:
                    face = portrait.convert("RGB")
            except OSError:
                pass  # Missing, damaged or unsupported portrait: use initials.
        if face is not None:
            w, h = face.size
            side = min(w, h)
            face = face.crop(((w - side) // 2, 0, (w - side) // 2 + side, side)).resize((size, size))
        else:  # no portrait: the initials
            face = Image.new("RGB", (size, size), "#333333")
            ImageDraw.Draw(face).text((size // 2, size // 2), "".join(w[:1] for w in name.split()[:2]).upper(),
                                      font=bold(30), fill=WHITE, anchor="mm")
        im.paste(face, (int(x), y), ring)
        d.ellipse((x - 2, y - 2, x + size + 1, y + size + 1), outline=WARN_DARK, width=3)
        x -= 12 if len(shown) > 1 else 0
    d.text((x_end, y - 14), "Predlaže" if len(faces) == 1 else "Predlažu", font=regular(22), fill=FAINT, anchor="rs")


def picture(path: Path, *args) -> None:
    """`dark`'s picture, drawn once for what it shows (in ZAILIPROTIV_CACHE/og) and copied from there after that."""
    import hashlib
    import os
    import shutil
    cache = Path(os.environ.get("ZAILIPROTIV_CACHE", ".cache")) / "og"
    cache.mkdir(parents=True, exist_ok=True)
    kept = cache / ("d" + hashlib.sha256(repr((DARK_VERSION, args)).encode()).hexdigest()[:24] + ".png")
    if not kept.exists():
        dark(kept, *args)
    shutil.copy(kept, path)
