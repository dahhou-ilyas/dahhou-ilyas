"""Generate the dark-fantasy pixel-art panels of the profile README.

    python3 scripts/pixelart/generate.py          # writes assets/*.svg

Needs Pillow (for rasterising the pixel fonts). Everything is deterministic.
"""
from __future__ import annotations

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from palette import *  # noqa: E402,F401,F403
from pixel import SVG, Canvas, Font, frames_css, hexmix, rng  # noqa: E402
import sprites as S  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "assets")
W = 320  # every panel shares this width, so pixels have the same size everywhere

TITLE = Font("Jacquard24.woff", 24)
HEAD = Font("Jacquard12.woff", 24)
SMALLHEAD = Font("Jacquard12.woff", 12)
BODY = Font("PixelifySans.woff", 10, space=4)
SMALL = Font("Tiny5.woff", 8, space=3)


# --------------------------------------------------------------------------
# shared pieces
# --------------------------------------------------------------------------
def night_sky(cv: Canvas, h, seed=1, stars=90, top=0):
    """Banded sky with ordered dithering between bands + static stars."""
    n = len(SKY)
    band = h / n
    for i, col in enumerate(SKY):
        y0 = int(top + i * band)
        cv.rect(0, y0, cv.w, int(band) + 2, col)
    for i in range(1, n):
        y0 = int(top + i * band) - 2
        cv.dither(0, y0, cv.w, 3, SKY[i], 0.35, phase=i)
        cv.dither(0, y0 + 3, cv.w, 2, SKY[i - 1], 0.2, phase=i)
    r = rng(seed)
    for _ in range(stars):
        x, y = r.randrange(cv.w), r.randrange(top, int(top + h * 0.75))
        cv.set(x, y, STAR_DIM if r.random() < 0.75 else STAR)


def twinkles(w, h, n, seed):
    """A few bright cross-shaped stars, each in its own animated group."""
    r = rng(seed)
    out = []
    for i in range(n):
        c = Canvas(w, h)
        x, y = r.randrange(8, w - 8), r.randrange(4, int(h * 0.6))
        c.set(x, y, STAR)
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            c.set(x + dx, y + dy, STAR_DIM)
        out.append((c, r.uniform(2.5, 5.0), r.uniform(0, 4)))
    return out


def stone_wall(cv: Canvas, x, y, w, h, seed=3, dark=False):
    """Irregular brick wall."""
    r = rng(seed)
    base = STONE[1] if dark else STONE[2]
    cv.rect(x, y, w, h, STONE[0])
    row_h = 6
    for j, yy in enumerate(range(y, y + h, row_h)):
        off = (j % 2) * 7
        xx = x - off
        while xx < x + w:
            bw = r.choice([10, 12, 14, 16])
            c = r.choice([base, base, STONE[1], STONE[3] if not dark else STONE[2]])
            for py in range(yy + 1, min(yy + row_h, y + h)):
                for px in range(max(x, xx + 1), min(x + w, xx + bw)):
                    cv.set(px, py, c)
            # top highlight on each brick
            for px in range(max(x, xx + 1), min(x + w, xx + bw)):
                if yy + 1 < y + h:
                    cv.set(px, yy + 1, hexmix(c, "#ffffff", 0.08))
            # a crack now and then
            if r.random() < 0.25:
                cx0 = xx + r.randrange(2, max(3, bw - 2))
                for k in range(r.randrange(2, 5)):
                    cv.set(cx0 + (k % 2), yy + 2 + k, STONE[0])
            xx += bw


def border(cv: Canvas, color=STONE[4], dark=OUTLINE, inner=STONE[2]):
    """Pixel frame with notched corners and corner studs."""
    w, h = cv.w, cv.h
    cv.frame(0, 0, w, h, dark)
    cv.frame(1, 1, w - 2, h - 2, color)
    cv.frame(2, 2, w - 4, h - 4, inner)
    cv.frame(3, 3, w - 6, h - 6, dark)
    for (x, y) in ((0, 0), (w - 6, 0), (0, h - 6), (w - 6, h - 6)):
        cv.rect(x, y, 6, 6, dark)
        cv.rect(x + 1, y + 1, 4, 4, GOLD[1])
        cv.rect(x + 2, y + 2, 2, 2, GOLD[3])
        cv.set(x + 2, y + 2, "#fff3c4")


def ember_layers(svg: SVG, region, n, seed, colors=EMBER, rise=40, prefix="em"):
    """Rising ember particles, each animated with its own duration/delay."""
    x0, y0, x1, y1 = region
    r = rng(seed)
    svg.style(
        f"@keyframes {prefix}{{0%{{transform:translate(0,0);opacity:0}}"
        f"10%{{opacity:1}}50%{{transform:translate(3px,-{rise // 2}px)}}"
        f"80%{{opacity:.8}}100%{{transform:translate(-2px,-{rise}px);opacity:0}}}}"
    )
    for i in range(n):
        c = Canvas(svg.w, svg.h)
        x, y = r.randrange(x0, x1), r.randrange(y0, y1)
        col = r.choice(colors)
        c.set(x, y, col)
        if r.random() < 0.3:
            c.set(x, y - 1, colors[-1])
        dur = r.uniform(3.5, 7.5)
        svg.add(c, style=f"animation:{prefix} {dur:.2f}s steps({rise}) {-r.uniform(0, dur):.2f}s infinite")


def flicker_frames(svg: SVG, frames, x, y, pal, name, dur=0.45):
    """Stack sprite frames; CSS shows one at a time (flames, flapping...)."""
    n = len(frames)
    svg.style(frames_css(name, n))
    for i, fr in enumerate(frames):
        c = Canvas(svg.w, svg.h)
        c.sprite(x, y, fr, pal)
        delay = -dur * (n - i) / n
        svg.add(c, style=f"animation:{name} {dur}s step-end {delay:.3f}s infinite")


# --------------------------------------------------------------------------
# 1. Banner
# --------------------------------------------------------------------------
def banner():
    H = 136
    svg = SVG(W, H, "Ilyas Dahhou — Backend Engineer · Java / Spring · LLM integration",
              "A hooded mage holding a glowing staff under a blood moon, a ruined castle in the distance.")
    cv = Canvas(W, H)
    night_sky(cv, 112, seed=7, stars=120)

    # blood moon with halo
    mx, my, mr = 262, 40, 22
    for k, col in ((mr + 7, HALO[0]), (mr + 4, HALO[1])):
        tmp = Canvas(W, H)
        tmp.disc(mx, my, k, col)
        for y in range(H):
            for x in range(W):
                if tmp.p[y][x] and ((x + y) % 2 == 0 or k == mr + 4):
                    cv.set(x, y, col)
    cv.disc(mx, my, mr, MOON[2])
    for y in range(my - mr - 1, my + mr + 2):
        for x in range(mx - mr - 1, mx + mr + 2):
            if cv.p[y][x] != MOON[2]:
                continue
            d = (x - mx + 7) ** 2 + (y - my + 7) ** 2
            if d < 150:
                cv.set(x, y, MOON[4])
            elif d < 330:
                cv.set(x, y, MOON[3])
            if (x - mx - 9) ** 2 + (y - my - 9) ** 2 > 380 and (x - mx) ** 2 + (y - my) ** 2 > (mr - 5) ** 2:
                if (x - mx) + (y - my) > 6:
                    cv.set(x, y, MOON[1])
    for (cx, cy, cr) in ((255, 33, 3), (268, 48, 4), (272, 30, 2), (252, 50, 2), (262, 40, 1)):
        cv.disc(cx, cy, cr, MOON[1])
        cv.disc(cx - 0.6, cy - 0.6, cr - 1, MOON[2] if cr > 1 else MOON[1])
    cv.set(254, 31, MOON[5])
    cv.set(266, 46, MOON[5])

    # wispy clouds across the moon
    r = rng(11)
    for (cx, cy, ln) in ((232, 46, 44), (248, 55, 52), (226, 24, 30), (120, 18, 40), (40, 30, 34)):
        for i in range(ln):
            x = cx + i
            yy = cy + int(math.sin(i / 6) * 1.2)
            cv.set(x, yy, "#2a1236" if i % 7 else "#3a1640")
            if 3 < i < ln - 3 and r.random() < 0.6:
                cv.set(x, yy + 1, "#1d0f2b")

    # far mountains
    r = rng(5)
    hgt = 84
    for x in range(W):
        hgt += r.choice([-2, -1, -1, 0, 1, 1, 2])
        hgt = max(70, min(96, hgt))
        cv.rect(x, hgt, 1, H - hgt, MTN_FAR)
        if r.random() < 0.15:
            cv.set(x, hgt, "#2a1640")
    # near ridge
    hgt = 98
    for x in range(W):
        hgt += r.choice([-1, 0, 0, 1])
        hgt = max(92, min(104, hgt))
        cv.rect(x, hgt, 1, H - hgt, MTN_NEAR)

    # ruined castle on a crag (silhouette in front of the moon)
    def tower(x, top, w, spire=True):
        cv.rect(x, top, w, 110 - top, CASTLE)
        if spire:
            sh = w + 6
            cx = x + w / 2
            for k in range(sh):
                half = (w + 2) / 2 * (1 - k / sh)
                cv.rect(round(cx - half), top - 1 - k, max(1, round(2 * half)), 1, CASTLE)
            cv.rect(int(cx) - 1 + (w % 2), top - sh - 3, 1, 3, CASTLE)
        else:
            for k in range(-1, w + 1, 3):
                cv.rect(x + k, top - 2, 2, 2, CASTLE)
    cv.rect(214, 82, 100, 30, CASTLE)  # crag
    for x in range(210, 318):
        cv.rect(x, 80 + int(4 * math.sin(x / 9)) + (x % 5 == 0), 1, 20, CASTLE)
    cv.rect(226, 66, 70, 22, CASTLE)  # curtain wall
    for k in range(226, 296, 4):
        cv.rect(k, 63, 2, 3, CASTLE)
    tower(230, 50, 9)
    tower(248, 40, 11)
    tower(270, 46, 8)
    tower(286, 58, 8, spire=False)
    tower(240, 58, 6, spire=False)
    # broken edge on the right tower
    cv.rect(291, 56, 3, 3, None)
    cv.set(294, 58, None)
    # rim light from the moon
    for y in range(30, 110):
        for x in range(212, 318):
            if cv.p[y][x] == CASTLE and cv.get(x, y - 1) not in (CASTLE, CASTLE_EDGE) and y < 90:
                cv.set(x, y, CASTLE_EDGE)

    # foreground hill, graves, trees
    r = rng(21)
    hgt = 112
    for x in range(W):
        hgt += r.choice([-1, 0, 0, 0, 1])
        hgt = max(106, min(118, hgt))
        cv.rect(x, hgt, 1, H - hgt, HILL)
    cv.rect(0, 126, W, 10, GROUND)
    for x in range(W):
        if r.random() < 0.35:
            cv.set(x, 125, GROUND)
    # rocky outcrop under the mage
    for k in range(46):
        cv.rect(4 + k, 118 - int(5 * math.sin(k / 46 * math.pi)), 1, 20, GROUND)
    S.dead_tree(cv, 80, 118, 46, rng(4))
    S.dead_tree(cv, 206, 116, 54, rng(9))
    S.dead_tree(cv, 312, 112, 34, rng(12))
    for (x, kind) in ((100, S.TOMB), (128, S.CROSS), (150, S.TOMB), (176, S.CROSS), (190, S.TOMB)):
        top = 112 + (x % 3)
        cv.sprite(x, top, kind, S.TOMB_PAL)
    cv.sprite(140, 121, S.SKULL, S.SKULL_PAL)

    # title
    tx = 68
    TITLE.render("Ilyas Dahhou")
    cv.text(tx, 14, "Ilyas Dahhou", TITLE, BONE[0], outline=OUTLINE,
            shadow=(RED[1], (1, 2)), gradient=[BONE[0], BONE[0], BONE[1], BONE[1], BONE[2]])
    cv.text(tx + 1, 49, "Backend Engineer  ·  Java / Spring  ·  LLM integration", SMALL, BONE[1], shadow=(OUTLINE, (1, 1)))
    cv.text(tx + 1, 61, "\"The model proposes, the code disposes.\"", SMALL, ARCANE[3], shadow=(OUTLINE, (1, 1)))
    # little rune divider
    for i in range(0, 60, 4):
        cv.set(tx + 2 + i, 44, RED[2] if i % 8 else GOLD[2])

    svg.add(cv)

    # twinkling stars
    svg.style("@keyframes tw{0%,100%{opacity:0}50%{opacity:1}}")
    for c, dur, delay in twinkles(W, 70, 7, 33):
        svg.add(c, style=f"animation:tw {dur:.2f}s steps(4) {-delay:.2f}s infinite")

    # castle windows flicker
    svg.style("@keyframes wf{0%,100%{opacity:1}40%{opacity:.55}60%{opacity:.9}}")
    for i, (x, y) in enumerate(((253, 46), (253, 56), (234, 56), (274, 52), (262, 74), (290, 64), (246, 76))):
        c = Canvas(W, H)
        c.rect(x, y, 1, 2, WINDOW[i % 2])
        svg.add(c, style=f"animation:wf {1.3 + i * 0.37:.2f}s steps(3) {-i * 0.5:.2f}s infinite")

    # bats crossing the sky
    for i, (y, dur, delay) in enumerate(((22, 26, 0), (34, 34, 12), (16, 40, 25))):
        name = f"bat{i}"
        svg.style(f"@keyframes {name}{{0%{{transform:translate(-20px,0)}}25%{{transform:translate({W // 4}px,4px)}}"
                  f"50%{{transform:translate({W // 2}px,-2px)}}75%{{transform:translate({3 * W // 4}px,5px)}}"
                  f"100%{{transform:translate({W + 20}px,0)}}}}")
        group = []
        for j, fr in enumerate(S.BAT):
            c = Canvas(12, 8)
            c.sprite(0, 0, fr, {"K": "#0a0410"})
            group.append(c)
        from pixel import paths
        svg.style(frames_css("flap", 2))
        inner = "".join(
            f'<g style="animation:flap .5s step-end {-0.25 * (2 - j):.2f}s infinite">{paths(g)}</g>'
            for j, g in enumerate(group))
        svg.raw(f'<g style="animation:{name} {dur}s linear {-delay}s infinite">'
                f'<g transform="translate(0 {y})">{inner}</g></g>')

    # the mage, staff, orb
    body, eyes = S.mage()
    mxp, myp = 14, 118 - body.h + 1

    # summoning circle on the ground, under the mage
    circle = Canvas(W, H)
    ccx, ccy, rx, ry = mxp + 17, 119, 25, 4.5
    for y in range(H):
        for x in range(W):
            v = ((x - ccx) / rx) ** 2 + ((y - ccy) / ry) ** 2
            if 0.78 < v < 1.08:
                circle.set(x, y, ARCANE[2] if (x // 2) % 3 else ARCANE[4])
            elif 0.28 < v < 0.40 and x % 3 == 0:
                circle.set(x, y, ARCANE[1])
    svg.style("@keyframes sc{0%,100%{opacity:.45}50%{opacity:1}}")
    svg.add(circle, style="animation:sc 3s steps(6) infinite")
    stf = S.staff(body.h + 14)
    sx, sy = mxp + 21, myp - 14
    layer = Canvas(W, H)
    layer.blit(body, mxp, myp)
    layer.blit(stf, sx, sy)
    # bony hand over the staff
    layer.rect(sx + 2, myp + 19, 4, 2, BONE[1])
    layer.rect(sx + 2, myp + 21, 4, 1, BONE[2])
    svg.add(layer)

    # glowing eyes
    svg.style("@keyframes eye{0%,100%{opacity:1}45%{opacity:1}50%{opacity:.25}55%{opacity:1}}")
    glow = Canvas(W, H)
    for y in range(eyes.h):
        for x in range(eyes.w):
            if eyes.p[y][x]:
                glow.set(mxp + x, myp + y, RED[3])
    svg.add(glow, style="animation:eye 4s steps(2) infinite")

    # orb + flame
    ob = S.orb(3)
    ox, oy = sx + 4 - ob.w // 2, sy + 4 - ob.h // 2 + 1
    halo = Canvas(W, H)
    halo.disc(ox + ob.w // 2, oy + ob.h // 2, 7, ARCANE[1])
    tmp = Canvas(W, H)
    for y in range(H):
        for x in range(W):
            if halo.p[y][x] and (x + y) % 2 == 0:
                tmp.set(x, y, ARCANE[1])
    svg.style("@keyframes pulse{0%,100%{opacity:.35}50%{opacity:.9}}")
    svg.add(tmp, style="animation:pulse 2.4s steps(4) infinite")
    o = Canvas(W, H)
    o.blit(ob, ox, oy)
    svg.add(o)
    flicker_frames(svg, S.FLAMES, ox + 1, oy - 6, S.FLAME_PAL, "fl", 0.42)

    # floating code-runes rising from the orb
    runes = ["</>", "{ }", "=>", "λ", "#", "01"]
    svg.style("@keyframes rune{0%{transform:translate(0,0);opacity:0}15%{opacity:1}"
              "70%{opacity:.9}100%{transform:translate(0,-26px);opacity:0}}")
    r = rng(40)
    for i, s in enumerate(["</>", "{ }", "=>", "01", "#"]):
        c = Canvas(W, H)
        x = ox - 14 + (i * 9) % 30
        y = oy + 4 + (i % 2) * 6
        c.text(x, y, s, SMALL, ARCANE[3])
        dur = 6.0
        svg.add(c, style=f"animation:rune {dur}s steps(26) {-i * dur / 5:.2f}s infinite")

    # drifting fog
    fog = Canvas(W * 2, H)
    r = rng(8)
    for x in range(0, W * 2):
        t = x / W * 2 * math.pi
        y = 104 + int(3 * math.sin(t * 2) + 2 * math.sin(t * 5))
        for k in range(r.randrange(2, 5)):
            if (x + k) % 2 == 0:
                fog.set(x, y + k, FOG[0])
        if x % 3 == 0:
            fog.set(x, y - 1, FOG[1])
    svg.style(f"@keyframes fog{{0%{{transform:translate(0,0)}}100%{{transform:translate(-{W}px,0)}}}}")
    svg.add(fog, style=f"animation:fog 60s steps({W}) infinite;opacity:.7")

    ember_layers(svg, (0, 112, W, 130), 26, 77, rise=48)

    border_cv = Canvas(W, H)
    border(border_cv)
    svg.add(border_cv)
    return svg


# --------------------------------------------------------------------------
# helpers for the content panels
# --------------------------------------------------------------------------
def rich_lines(segments, font, max_w):
    words = [(w, c) for t, c in segments for w in t.split()]
    lines, cur = [], []
    for wd in words:
        test = " ".join(x for x, _ in cur + [wd])
        if cur and font.length(test) > max_w:
            lines.append(cur)
            cur = [wd]
        else:
            cur.append(wd)
    if cur:
        lines.append(cur)
    return lines


def draw_rich(cv, x, y, line, font, shadow=None, align="left"):
    full = " ".join(w for w, _ in line)
    if align == "center":
        x = x - round(font.length(full)) // 2
    for i, (wd, c) in enumerate(line):
        prefix = " ".join(w for w, _ in line[:i]) + (" " if i else "")
        cv.text(x + round(font.length(prefix)), y, wd, font, c, shadow=shadow)


def section_title(cv, y, text, color=BONE[0], shadow=RED[1]):
    w = cv.text(W // 2, y, text, TITLE, color, outline=OUTLINE, shadow=(shadow, (1, 2)),
                align="center", gradient=[BONE[0], BONE[0], BONE[1], BONE[1], BONE[2]])
    # flourishes on both sides
    cy = y + 14
    for side in (-1, 1):
        x0 = W // 2 + side * (w // 2 + 8)
        for k in range(34):
            cv.set(x0 + side * k, cy, GOLD[1] if k % 2 else GOLD[2])
        tip = x0 + side * 36
        for dx, dy in ((0, 0), (side, 0), (0, -1), (0, 1), (2 * side, 0)):
            cv.set(tip + dx, cy + dy, RED[2])
        cv.set(x0 + side * 2, cy - 1, GOLD[3])
        cv.set(x0 + side * 2, cy + 1, GOLD[3])


def small_heading(cv, x, y, text, color, rule=None, align="left"):
    w = SMALL.width(text)
    if align == "center":
        x = x - w // 2
    cv.text(x, y, text, SMALL, color)
    cv.set(x - 5, y + 5, color)
    cv.set(x - 4, y + 4, color)
    cv.set(x - 4, y + 6, color)
    cv.set(x - 3, y + 5, color)
    cv.set(x + w + 4, y + 5, color)
    cv.set(x + w + 3, y + 4, color)
    cv.set(x + w + 3, y + 6, color)
    cv.set(x + w + 2, y + 5, color)
    if rule:
        cv.rect(x - 5, y + 11, w + 10, 1, rule)
    return w


def wall_torch(svg: SVG, cv: Canvas, x, y, name):
    """Torch fixed on a wall at (x, y) with warm light around it."""
    # light pool on the wall
    for yy in range(y - 18, y + 22):
        for xx in range(x - 16, x + 25):
            d = ((xx - x - 4) ** 2) / 1.3 + (yy - y) ** 2
            if d < 120 and (xx + yy) % 2 == 0:
                cv.set(xx, yy, hexmix(cv.get(xx, yy) or STONE[1], EMBER[1], 0.18))
            elif d < 260 and (xx + yy) % 4 == 0:
                cv.set(xx, yy, hexmix(cv.get(xx, yy) or STONE[1], EMBER[0], 0.12))
    cv.blit(S.torch(), x, y)
    flicker_frames(svg, S.FIRE, x + 2, y + 1, S.FIRE_PAL, name, 0.5)


def load_icons():
    from PIL import Image
    import json
    here = os.path.dirname(os.path.abspath(__file__))
    meta = json.load(open(os.path.join(here, "data", "icons.json")))
    sheet = Image.open(os.path.join(here, "data", "icons.png")).convert("RGBA")
    n = meta["size"]
    icons = {}
    for name, i in meta["index"].items():
        c = Canvas(n, n)
        for y in range(n):
            for x in range(n):
                r, g, b, a = sheet.getpixel((i * n + x, y))
                if a > 0:
                    c.set(x, y, f"#{r:02x}{g:02x}{b:02x}")
        icons[name] = c
    for name, rows, pal in (("go", S.GOPHER, S.GOPHER_PAL), ("mysql", S.DOLPHIN, S.DOLPHIN_PAL),
                            ("mcp", S.PLUG, S.PLUG_PAL), ("pgvector", S.VECTOR, S.VECTOR_PAL)):
        c = Canvas(n, n)
        h = len(rows)
        c.sprite(1, 1 + (n - 2 - h) // 2, rows, pal)
        c.outline(OUTLINE)
        icons[name] = c
    # Spring AI: the Spring leaf with an arcane sparkle
    sp = Canvas(n, n)
    sp.blit(icons["spring"])
    for (x, y, c) in ((14, 0, ARCANE[4]), (14, 1, ARCANE[5]), (13, 1, ARCANE[4]), (15, 1, ARCANE[4]),
                      (14, 2, ARCANE[4]), (16, 3, ARCANE[3]), (12, 3, ARCANE[3])):
        sp.set(x, y, c)
    icons["springai"] = sp
    return icons


# --------------------------------------------------------------------------
# 2. About me -> "The Legend"
# --------------------------------------------------------------------------
ABOUT = ("Backend engineer who builds Java/Spring services and ships LLM features safely: "
         "the model can only propose, Java code validates everything, and a human approves "
         "every write. I measure quality with evals, not with vibes.")
TRAITS = [
    ("swords", "Class:", "Backend Engineer, Java / Spring"),
    ("crystal", "Arcane arts:", "LLM integration with tool calling, RAG, MCP and evals"),
    ("shield", "Academy:", "INPT, engineering degree"),
    ("scroll", "Tongues:", "Arabic, French, English"),
    ("die", "Side quests:", "games and generative art in Go"),
]


def about():
    tx0, tx1 = 50, 270
    para = BODY.wrap(ABOUT, tx1 - tx0)
    quests = []
    for icon, label, text in TRAITS:
        quests.append((icon, rich_lines([(label, GOLD[2]), (text, BONE[1])], BODY, tx1 - tx0 - 16)))
    LH = 12
    y_par = 42
    y_q = y_par + len(para) * LH + 10
    y_items = y_q + 16
    h_items = sum(len(ls) * LH + 5 for _, ls in quests)
    H = y_items + h_items + 14
    svg = SVG(W, H, "Legend — About me", ABOUT + " " +
              " ".join(f"{l} {t}." for _, l, t in TRAITS))
    cv = Canvas(W, H)
    stone_wall(cv, 0, 0, W, H, seed=12, dark=True)

    # obsidian tablet
    x0, x1 = 38, 282
    cv.rect(x0 - 2, 34, x1 - x0 + 4, H - 40, OUTLINE)
    cv.rect(x0 - 1, 35, x1 - x0 + 2, H - 42, STONE[3])
    cv.rect(x0, 36, x1 - x0, H - 44, "#0b0710")
    cv.rect(x0, 36, x1 - x0, 1, STONE[2])
    for k in range(x0 + 4, x1 - 4, 6):  # carved notches
        cv.set(k, 38, STONE[2])
        cv.set(k, H - 11, STONE[2])

    section_title(cv, 5, "Legend")
    for i, line in enumerate(para):
        cv.text(tx0, y_par + i * LH, line, BODY, BONE[0], shadow=(OUTLINE, (1, 1)))
    small_heading(cv, W // 2, y_q, "CHARACTER SHEET", RED[3], rule=None, align="center")
    sprites = {"swords": (S.SWORDS, S.SWORDS_PAL), "potion": (S.POTION, S.POTION_PAL),
               "shield": (S.SHIELD, S.SHIELD_PAL), "crystal": (S.CRYSTAL, S.CRYSTAL_PAL),
               "scroll": (S.SCROLL, S.SCROLL_PAL), "die": (S.DIE, S.DIE_PAL)}
    y = y_items
    for icon, lines in quests:
        spr, pal = sprites[icon]
        cv.sprite(tx0, y + 1, spr, pal)
        for j, ln in enumerate(lines):
            draw_rich(cv, tx0 + 16, y + j * LH, ln, BODY, shadow=(OUTLINE, (1, 1)))
        y += len(lines) * LH + 5
    border(cv)
    svg.add(cv)
    # torches (flames animated) – drawn on a separate canvas so the glow sits on the wall
    tcv = Canvas(W, H)
    svg2 = svg  # flames are added to the same svg
    wall_torch(svg2, cv, 14, 44, "ta")
    wall_torch(svg2, cv, 297, 44, "tb")
    svg.body[0] = f"<g>{__import__('pixel').paths(cv)}</g>"
    ember_layers(svg, (10, 40, 30, 60), 5, 3, rise=30, prefix="ea")
    ember_layers(svg, (293, 40, 313, 60), 5, 4, rise=30, prefix="eb")
    return svg


# --------------------------------------------------------------------------
# 3. Tech stack -> "The Grimoire"
# --------------------------------------------------------------------------
STACK = {
    "left": [
        ("BACKEND", [("java", "Java"), ("spring", "Spring Boot"), ("go", "Go"),
                     ("nodejs", "Node.js"), ("express", "Express.js")]),
        ("AI & LLM", [("springai", "Spring AI"), ("ollama", "Ollama"), ("pgvector", "pgvector"),
                      ("mcp", "MCP")]),
        ("DATABASES", [("postgresql", "PostgreSQL"), ("mysql", "MySQL"), ("mongodb", "MongoDB"),
                       ("firebase", "Firebase")]),
    ],
    "right": [
        ("FRONTEND, MOBILE & TOOLS", [("typescript", "TypeScript"), ("javascript", "JavaScript"),
                                      ("react", "React"), ("reactnative", "React Native"),
                                      ("nextjs", "Next.js"), ("angular", "Angular"),
                                      ("jest", "Jest"), ("figma", "Figma")]),
        ("DEVOPS & OBSERVABILITY", [("docker", "Docker"), ("kubernetes", "Kubernetes"),
                                    ("argocd", "ArgoCD"), ("githubactions", "GitHub Actions"),
                                    ("gitlab", "GitLab CI"), ("prometheus", "Prometheus"),
                                    ("grafana", "Grafana"), ("aws", "AWS"), ("kafka", "Kafka")]),
    ],
}


def arsenal():
    icons = load_icons()
    ROW = 22

    def page_height(groups):
        return sum(14 + ((len(items) + 1) // 2) * ROW + 6 for _, items in groups) - 6

    ph = max(page_height(STACK["left"]), page_height(STACK["right"])) + 18
    by = 36
    H = by + ph + 20
    alt = "; ".join(f"{t.title()}: " + ", ".join(n for _, n in items)
                    for side in STACK.values() for t, items in side)
    svg = SVG(W, H, "Spellbook — Technical stack", alt)
    cv = Canvas(W, H)
    stone_wall(cv, 0, 0, W, H, seed=31, dark=True)
    section_title(cv, 5, "Spellbook")

    # book: leather cover, page stack, two pages
    bx0, bx1 = 8, W - 8
    cv.rect(bx0 - 1, by - 1, bx1 - bx0 + 2, ph + 12, OUTLINE)
    cv.rect(bx0, by, bx1 - bx0, ph + 10, LEATHER[2])
    cv.rect(bx0, by, bx1 - bx0, 1, LEATHER[3])
    cv.rect(bx0, by + ph + 9, bx1 - bx0, 1, LEATHER[1])
    for (x, y) in ((bx0 + 1, by + 1), (bx1 - 6, by + 1), (bx0 + 1, by + ph + 4), (bx1 - 6, by + ph + 4)):
        cv.rect(x, y, 5, 5, GOLD[1])  # metal corners
        cv.rect(x + 1, y + 1, 3, 3, GOLD[2])
        cv.set(x + 1, y + 1, GOLD[3])
    mid = W // 2
    pages = [(bx0 + 4, mid - 1), (mid + 1, bx1 - 4)]
    py0, py1 = by + 3, by + ph + 3
    for (x0, x1) in pages:
        # page stack edges at the bottom
        for k in range(3):
            cv.rect(x0 + k, py1 + k, x1 - x0 - 2 * k, 1, PARCH[3] if k % 2 else PARCH[2])
        cv.rect(x0, py0, x1 - x0, py1 - py0, PARCH[1])
        cv.rect(x0 + 3, py0 + 2, x1 - x0 - 6, py1 - py0 - 4, PARCH[0])
        cv.dither(x0, py0, x1 - x0, 2, PARCH[2], 0.5)
    # shading towards the spine
    for k, col in enumerate([PARCH[4], PARCH[3], PARCH[2], PARCH[2], PARCH[1]]):
        cv.rect(mid - 1 - k - 1, py0, 1, py1 - py0, col)
        cv.rect(mid + 1 + k, py0, 1, py1 - py0, col)
    cv.rect(mid - 1, py0 - 1, 2, py1 - py0 + 4, LEATHER[0])
    # age stains
    r = rng(5)
    for _ in range(140):
        x, y = r.randrange(pages[0][0] + 2, pages[1][1] - 2), r.randrange(py0 + 2, py1 - 2)
        if abs(x - mid) > 8 and cv.get(x, y) == PARCH[0]:
            cv.set(x, y, PARCH[1])
    # ribbon bookmark
    cv.rect(mid + 30, py1, 3, 14, RED[1])
    cv.rect(mid + 30, py1, 1, 14, RED[2])
    cv.set(mid + 31, py1 + 13, None)

    for side, (x0, x1) in zip(("left", "right"), pages):
        y = py0 + 8
        colw = (x1 - x0 - 16) // 2
        for title, items in STACK[side]:
            small_heading(cv, (x0 + x1) // 2, y, title, INK_RED, rule=PARCH[2], align="center")
            y += 16
            for i, (key, name) in enumerate(items):
                cx = x0 + 10 + (i % 2) * colw
                cy = y + (i // 2) * ROW
                cv.blit(icons[key], cx, cy)
                if SMALL.length(name) > colw - 22 and " " in name:
                    top, bottom = name.split(" ", 1)
                    cv.text(cx + 21, cy + 1, top, SMALL, INK)
                    cv.text(cx + 21, cy + 9, bottom, SMALL, INK)
                else:
                    cv.text(cx + 21, cy + 5, name, SMALL, INK)
            y += ((len(items) + 1) // 2) * ROW + 6
    border(cv)
    svg.add(cv)
    return svg



# --------------------------------------------------------------------------
# 3. Projects -> "Quest Board": parchment notices pinned on a wooden board
#    red seal = forge (main projects), violet seal = arcade (side quests)
# --------------------------------------------------------------------------
PROJECTS = [
    ("JEDI", "forge", "A Redis-compatible server written in Java.", "Java · NIO · RESP · JUnit"),
    ("KASBAH & DJINN", "forge", "A game LiveOps backend and Djinn, its LLM assistant.",
     "Spring Boot · Spring AI · MCP · RAG"),
    ("KASBAH RUN", "arcade", "A Go game that runs in the browser.", "Go · Ebitengine · WebAssembly"),
    ("GRIMOIRE", "arcade", "Spaced repetition in the terminal.", "Go · Bubble Tea · SQLite"),
    ("ZELLIGE", "arcade", "Generative Moroccan tile patterns.", "Go · geometry · SVG"),
    ("INDEXGOLF", "arcade", "A puzzle game about PostgreSQL indexes.", "Go · PostgreSQL · Bubble Tea"),
]


def wrap_tags(text, font, max_w):
    """Wrap 'a · b · c' between tags, so that no line starts with a dot."""
    lines, cur = [], ""
    for t in text.split(" · "):
        test = f"{cur} · {t}" if cur else t
        if cur and font.length(test) > max_w:
            lines.append(cur)
            cur = t
        else:
            cur = test
    if cur:
        lines.append(cur)
    return lines


def questboard():
    NW, GAP = 92, 6

    def need(p):
        return 20 + 9 * len(SMALL.wrap(p[2], NW - 10)) + 3 + 9 * len(wrap_tags(p[3], SMALL, NW - 10)) + 14

    row_h = [max(need(p) for p in PROJECTS[k:k + 3]) for k in range(0, len(PROJECTS), 3)]
    bx0, by0 = 10, 36
    bw = 3 * NW + 4 * GAP
    rows = len(row_h)
    bh = sum(row_h) + (rows + 1) * GAP + 12
    H = by0 + bh + 10
    alt = "; ".join(f"{n.title()}: {d} ({st})" for n, _, d, st in PROJECTS)
    svg = SVG(W, H, "Forge & Arcade — Projects", alt)
    cv = Canvas(W, H)
    stone_wall(cv, 0, 0, W, H, seed=61, dark=True)
    section_title(cv, 5, "Forge & Arcade")

    # wooden board with planks
    x0 = (W - bw) // 2
    cv.rect(x0 - 3, by0 - 3, bw + 6, bh + 6, OUTLINE)
    cv.rect(x0 - 2, by0 - 2, bw + 4, bh + 4, WOOD[1])
    r = rng(8)
    py = by0
    while py < by0 + bh:
        ph = 9
        col = r.choice([WOOD[2], WOOD[2], WOOD[3]])
        cv.rect(x0, py, bw, min(ph, by0 + bh - py), col)
        cv.rect(x0, py, bw, 1, hexmix(col, "#ffffff", 0.08))
        cv.rect(x0, py + ph - 1, bw, 1, WOOD[1])
        for _ in range(10):  # grain
            gx = r.randrange(x0, x0 + bw - 8)
            gy = py + r.randrange(2, ph - 2)
            cv.rect(gx, gy, r.randrange(3, 9), 1, WOOD[1] if col == WOOD[2] else WOOD[2])
        py += ph
    # frame
    cv.frame(x0 - 2, by0 - 2, bw + 4, bh + 4, WOOD[0])
    for (x, y) in ((x0 - 1, by0 - 1), (x0 + bw - 2, by0 - 1), (x0 - 1, by0 + bh - 2), (x0 + bw - 2, by0 + bh - 2)):
        cv.rect(x, y, 3, 3, GOLD[1])
        cv.set(x + 1, y + 1, GOLD[3])

    for i, (name, kind, desc, stack) in enumerate(PROJECTS):
        nx = x0 + GAP + (i % 3) * (NW + GAP)
        NH = row_h[i // 3]
        ny = by0 + GAP + 4 + sum(row_h[:i // 3]) + (i // 3) * GAP
        rr = rng(100 + i)
        paper = PARCH[0] if i % 2 == 0 else "#ead6a6"
        # shadow, paper, torn bottom edge
        cv.rect(nx + 2, ny + 2, NW, NH, WOOD[0])
        cv.rect(nx, ny, NW, NH, paper)
        cv.frame(nx, ny, NW, NH, PARCH[3])
        for x in range(nx, nx + NW):
            if rr.random() < 0.35:
                cv.set(x, ny + NH - 1, WOOD[0] if rr.random() < 0.5 else None)
                cv.set(x, ny + NH - 1, cv.get(x, ny + NH + 1) or WOOD[2])
        cv.dither(nx + 1, ny + 1, NW - 2, 2, PARCH[1], 0.4)
        for _ in range(25):
            cv.set(rr.randrange(nx + 2, nx + NW - 2), rr.randrange(ny + 4, ny + NH - 3), PARCH[1])
        # nail
        cv.rect(nx + NW // 2 - 1, ny + 1, 3, 3, "#3a3340")
        cv.set(nx + NW // 2 - 1, ny + 1, "#8a8296")
        # title
        cv.text(nx + NW // 2, ny + 7, name, SMALL, INK_RED, align="center")
        tw = SMALL.width(name)
        cv.rect(nx + NW // 2 - tw // 2, ny + 16, tw, 1, PARCH[2])
        # description + stack
        y = ny + 20
        for ln in SMALL.wrap(desc, NW - 10):
            cv.text(nx + NW // 2, y, ln, SMALL, INK, align="center")
            y += 9
        y += 2
        for ln in wrap_tags(stack, SMALL, NW - 10):
            cv.text(nx + NW // 2, y, ln, SMALL, PARCH[4], align="center")
            y += 9
        # wax seal
        seal = (RED[1], RED[2], RED[3]) if kind == "forge" else (ARCANE[1], ARCANE[2], ARCANE[3])
        sx, sy = nx + NW - 9, ny + NH - 8
        cv.disc(sx, sy, 4, seal[0])
        cv.disc(sx, sy, 3, seal[1])
        cv.set(sx - 1, sy - 1, seal[2])
        cv.set(sx, sy, seal[0])
        cv.text(sx - 7, sy - 4, kind.upper(), SMALL, seal[0], align="right")
    border(cv)
    svg.add(cv)
    return svg

# --------------------------------------------------------------------------
# 4. Contribution snake -> "The Dungeon of Commits" (frame; the workflow
#    drops the generated snake inside, see frame_snake.py)
# --------------------------------------------------------------------------
PIT = (14, 46, 292, 68)


def dungeon_frame():
    H = PIT[1] + PIT[3] + 12
    svg = SVG(W, H, "The Dungeon of Commits — contribution graph",
              "A spectral serpent crawls through my GitHub contribution graph.")
    cv = Canvas(W, H)
    stone_wall(cv, 0, 0, W, H, seed=44, dark=True)
    section_title(cv, 5, "Dungeon of Commits")
    cv.text(W // 2, 34, "a spectral serpent devours my commits", SMALL, BONE[2], align="center")
    x, y, w, h = PIT
    cv.rect(x - 3, y - 3, w + 6, h + 6, OUTLINE)
    cv.rect(x - 2, y - 2, w + 4, h + 4, STONE[3])
    cv.rect(x - 1, y - 1, w + 2, h + 2, STONE[1])
    cv.rect(x, y, w, h, "#0a0610")
    # chains hanging into the pit
    for cx in (x + 6, x + w - 7):
        for k in range(0, 10, 2):
            cv.set(cx, y + k, STONE[4])
            cv.set(cx, y + k + 1, STONE[2])
    border(cv)
    wall_torch(svg, cv, 16, 10, "dga")
    wall_torch(svg, cv, W - 25, 10, "dgb")
    svg.body.insert(0, f"<g>{__import__('pixel').paths(cv)}</g>")
    # placeholder replaced by the workflow (fallback text shown until then)
    fb = Canvas(W, H)
    fb.text(W // 2, y + h // 2 - 5, "the serpent sleeps until the next ritual...", SMALL, ARCANE[3],
            align="center")
    svg.raw(f"<!--SNAKE:{x},{y},{w},{h}--><g>{__import__('pixel').paths(fb)}</g><!--/SNAKE-->")
    return svg


# --------------------------------------------------------------------------
# 5. Contact -> "Join my Guild" + rune-stone buttons
# --------------------------------------------------------------------------
def guild():
    text = ("I'm always interested in discussing new technologies, collaboration "
            "opportunities, and innovative projects. Feel free to reach out!")
    lines = BODY.wrap(text, 210)
    H = 40 + len(lines) * 12 + 12
    svg = SVG(W, H, "Join my Guild — Let's connect", text)
    cv = Canvas(W, H)
    stone_wall(cv, 0, 0, W, H, seed=52, dark=True)
    # hanging banners
    for bx in (18, W - 38):
        cv.rect(bx - 2, 6, 24, 2, WOOD[2])
        cv.rect(bx, 8, 20, H - 22, RED[1])
        cv.rect(bx + 1, 8, 1, H - 22, RED[2])
        cv.rect(bx + 18, 8, 1, H - 22, RED[0])
        for k in range(10):  # swallow-tail
            cv.rect(bx, H - 14 + k, 10 - k, 1, RED[1])
            cv.rect(bx + 10 + k, H - 14 + k, 10 - k, 1, RED[1])
        cv.rect(bx + 2, 10, 16, 1, GOLD[2])
        cv.sprite(bx + 6, 16, S.SWORDS, S.SWORDS_PAL)
    section_title(cv, 5, "Join my Guild")
    for i, ln in enumerate(lines):
        cv.text(W // 2, 38 + i * 12, ln, BODY, BONE[1], shadow=(OUTLINE, (1, 1)), align="center")
    border(cv)
    svg.add(cv)
    return svg


def button(label, icon_rows, icon_pal, glow, procedural=None):
    BW, BH = 100, 28
    svg = SVG(BW, BH, label, f"{label} link")
    cv = Canvas(BW, BH)
    cv.rect(0, 0, BW, BH, OUTLINE)
    cv.rect(1, 1, BW - 2, BH - 2, STONE[2])
    cv.rect(1, 1, BW - 2, 1, STONE[4])
    cv.rect(1, 1, 1, BH - 2, STONE[3])
    cv.rect(1, BH - 2, BW - 2, 1, STONE[0])
    cv.rect(BW - 2, 1, 1, BH - 2, STONE[1])
    r = rng(len(label))
    for _ in range(40):
        cv.set(r.randrange(3, BW - 3), r.randrange(3, BH - 3), STONE[1] if r.random() < .5 else STONE[3])
    cv.rect(4, 4, BW - 8, BH - 8, STONE[1])
    cv.rect(5, 5, BW - 10, BH - 10, "#120d18")
    if procedural:
        procedural(cv, 11, 8)
    else:
        cv.sprite(11, (BH - len(icon_rows)) // 2, icon_rows, icon_pal)
    cv.text(31, 9, label, BODY, BONE[0], shadow=(OUTLINE, (1, 1)))
    svg.add(cv)
    g = Canvas(BW, BH)
    g.frame(3, 3, BW - 6, BH - 6, glow)
    for x in range(6, BW - 6, 4):
        g.set(x, 3, None)
        g.set(x + 2, BH - 4, None)
    svg.style("@keyframes rg{0%,100%{opacity:.25}50%{opacity:1}}")
    svg.add(g, style="animation:rg 2.6s steps(5) infinite")
    return svg


def envelope(cv, x, y):
    cv.rect(x, y, 14, 11, PARCH[1])
    cv.frame(x, y, 14, 11, OUTLINE)
    cv.line(x, y, x + 7, y + 6, OUTLINE)
    cv.line(x + 13, y, x + 6, y + 6, OUTLINE)
    cv.disc(x + 7, y + 7, 1.4, RED[2])
    cv.set(x + 7, y + 6, RED[3])


def buttons():
    return {
        "btn-linkedin": button("LinkedIn", S.LINKEDIN, S.LINKEDIN_PAL, "#3b8eea"),
        "btn-email": button("Email", None, None, RED[3], procedural=envelope),
        "btn-github": button("GitHub", S.OCTOCAT, S.OCTOCAT_PAL, ARCANE[3]),
    }


# --------------------------------------------------------------------------
# 6. Footer -> the quote engraved on a tombstone
# --------------------------------------------------------------------------
def footer():
    H = 104
    svg = SVG(W, H, '"Code is like humor. When you have to explain it, it\'s bad." – Cory House',
              "A tombstone under the moon with a raven perched on top.")
    cv = Canvas(W, H)
    night_sky(cv, 80, seed=91, stars=70)
    # ground
    r = rng(3)
    hgt = 84
    for x in range(W):
        hgt += r.choice([-1, 0, 0, 1])
        hgt = max(80, min(88, hgt))
        cv.rect(x, hgt, 1, H - hgt, HILL)
    cv.rect(0, 96, W, 8, GROUND)
    S.dead_tree(cv, 34, 90, 56, rng(17))
    S.dead_tree(cv, 290, 88, 48, rng(23))
    for (x, kind) in ((62, S.CROSS), (240, S.TOMB), (262, S.CROSS)):
        cv.sprite(x, 82, kind, S.TOMB_PAL)
    # the big tombstone
    tx0, tx1, ty0, ty1 = 88, 232, 16, 92
    cx = (tx0 + tx1) // 2
    rad = (tx1 - tx0) // 2
    stone = Canvas(W, H)
    for y in range(ty0, ty1):
        for x in range(tx0, tx1):
            top = ty0 + rad // 3
            if y < top:
                # arched top (squashed ellipse)
                if ((x - cx) / rad) ** 2 + ((y - top) / (rad / 3)) ** 2 > 1:
                    continue
            stone.set(x, y, STONE[3])
    for y in range(H):
        for x in range(W):
            if stone.p[y][x]:
                left = stone.get(x - 2, y) is None
                topp = stone.get(x, y - 2) is None
                right = stone.get(x + 2, y) is None
                c = STONE[3]
                if left or topp:
                    c = STONE[4]
                if right:
                    c = STONE[2]
                stone.set(x, y, c)
    rs = rng(9)
    for _ in range(90):
        x, y = rs.randrange(tx0, tx1), rs.randrange(ty0, ty1)
        if stone.get(x, y):
            stone.set(x, y, STONE[2] if rs.random() < .6 else STONE[4])
    # moss at the base
    for x in range(tx0, tx1):
        for k in range(rs.randrange(1, 4)):
            stone.set(x, ty1 - 1 - k, "#1f3a2a" if (x + k) % 3 else "#2e5a3a")
    stone.outline(OUTLINE)
    cv.blit(stone, 0, 0)
    cv.rect(tx0 - 6, ty1 - 1, tx1 - tx0 + 12, 5, STONE[2])
    cv.rect(tx0 - 6, ty1 - 1, tx1 - tx0 + 12, 1, STONE[4])
    cv.frame(tx0 - 7, ty1 - 2, tx1 - tx0 + 14, 7, OUTLINE)
    # engraving
    cv.text(cx, 25, "R.I.P.", SMALL, STONE[1], align="center")
    for i, ln in enumerate(["Code is like humor.", "When you have to", "explain it, it's bad."]):
        cv.text(cx, 38 + i * 12, ln, BODY, STONE[0], shadow=(STONE[4], (1, 1)), align="center")
    cv.text(cx, 77, "- Cory House -", SMALL, STONE[1], align="center")
    # skull at the foot
    cv.sprite(cx - 3, ty1 + 4, S.SKULL, S.SKULL_PAL)
    svg.add(cv)
    # raven on top, eye blinking
    rv = Canvas(W, H)
    rxp, ryp = cx + 16, ty0 - 10
    rv.sprite(rxp, ryp, S.RAVEN, {**S.RAVEN_PAL, "e": "#140e1e"})
    for y in range(H):
        for x in range(W):
            if rv.p[y][x] == "#140e1e" and rv.get(x, y - 1) is None:
                rv.set(x, y, "#4a3a63")
    rv.outline(OUTLINE)
    svg.add(rv)
    ey = Canvas(W, H)
    ey.set(rxp + 4, ryp + 2, RED[3])
    svg.style("@keyframes blink{0%,92%,100%{opacity:1}95%{opacity:0}}")
    svg.add(ey, style="animation:blink 5s steps(1) infinite")
    # candles
    for (x, h) in ((tx0 - 2, 6), (tx0 + 6, 9), (tx1 - 10, 8), (tx1 - 2, 5)):
        c = Canvas(W, H)
        c.blit(S.candle(h), x - 2, ty1 - h + 3)
        svg.add(c)
        flicker_frames(svg, S.CANDLE_FLAME, x - 1, ty1 - h + 2, {"a": EMBER[1], "Y": EMBER[2], "W": EMBER[3]},
                       f"cf{x}", 0.6)
    # fog
    fog = Canvas(W * 2, H)
    for x in range(W * 2):
        y = 88 + int(2 * math.sin(x / 13) + math.sin(x / 5))
        for k in range(3):
            if (x + k) % 2 == 0:
                fog.set(x, y + k, FOG[0])
    svg.style(f"@keyframes ffog{{0%{{transform:translate(0,0)}}100%{{transform:translate(-{W}px,0)}}}}")
    svg.add(fog, style=f"animation:ffog 50s steps({W}) infinite;opacity:.8")
    bcv = Canvas(W, H)
    border(bcv)
    svg.add(bcv)
    return svg


PANELS = {"banner": banner, "about": about, "questboard": questboard, "spellbook": arsenal,
          "dungeon-frame": dungeon_frame,
          "guild": guild, "footer": footer}


def main(names=None):
    os.makedirs(OUT, exist_ok=True)
    out = {}
    for name, fn in PANELS.items():
        if names and name not in names:
            continue
        out[name] = fn()
    if not names or "buttons" in names:
        out.update(buttons())
    for name, svg in out.items():
        path = os.path.join(OUT, f"{name}.svg")
        svg.save(path)
        print(f"{path}  {os.path.getsize(path) / 1024:.1f} KiB")


if __name__ == "__main__":
    main(sys.argv[1:])
