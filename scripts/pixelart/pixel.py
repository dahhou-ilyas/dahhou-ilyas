"""Tiny pixel-art engine: draw on a grid of colours, export as crisp SVG.

Every pixel is one SVG user unit. Runs of same-coloured pixels are merged
into rectangles and grouped by colour into a single <path>, which keeps the
files small enough to be served straight from the repository.
"""
from __future__ import annotations

import math
import os
import random
from collections import defaultdict

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "fonts")


# --------------------------------------------------------------------------
# Canvas
# --------------------------------------------------------------------------
class Canvas:
    def __init__(self, w: int, h: int, fill: str | None = None):
        self.w, self.h = w, h
        self.p = [[fill] * w for _ in range(h)]

    # -- primitives --------------------------------------------------------
    def set(self, x, y, c):
        x, y = int(x), int(y)
        if c is not None and 0 <= x < self.w and 0 <= y < self.h:
            self.p[y][x] = c

    def get(self, x, y):
        if 0 <= x < self.w and 0 <= y < self.h:
            return self.p[y][x]
        return None

    def rect(self, x, y, w, h, c):
        for yy in range(int(y), int(y + h)):
            for xx in range(int(x), int(x + w)):
                self.set(xx, yy, c)

    def frame(self, x, y, w, h, c):
        self.rect(x, y, w, 1, c)
        self.rect(x, y + h - 1, w, 1, c)
        self.rect(x, y, 1, h, c)
        self.rect(x + w - 1, y, 1, h, c)

    def line(self, x0, y0, x1, y1, c):
        x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
        err = dx + dy
        while True:
            self.set(x0, y0, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def disc(self, cx, cy, r, c):
        rr = r * r + r * 0.8
        for y in range(int(cy - r - 1), int(cy + r + 2)):
            for x in range(int(cx - r - 1), int(cx + r + 2)):
                if (x - cx) ** 2 + (y - cy) ** 2 <= rr:
                    self.set(x, y, c)

    def dither(self, x, y, w, h, c, density=0.5, phase=0):
        """Ordered (Bayer 4x4) dither fill: density 0..1."""
        bayer = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]
        for yy in range(int(y), int(y + h)):
            for xx in range(int(x), int(x + w)):
                if (bayer[(yy + phase) % 4][xx % 4] + 0.5) / 16 < density:
                    self.set(xx, yy, c)

    def sprite(self, x, y, rows, pal, flip=False):
        for j, row in enumerate(rows):
            if flip:
                row = row[::-1]
            for i, ch in enumerate(row):
                if ch in pal and pal[ch] is not None:
                    self.set(x + i, y + j, pal[ch])

    def blit(self, other: "Canvas", x=0, y=0):
        for j in range(other.h):
            for i in range(other.w):
                c = other.p[j][i]
                if c is not None:
                    self.set(x + i, y + j, c)

    def outline(self, c, diagonal=False):
        """Paint `c` on every empty pixel touching a filled one."""
        n4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
        n8 = n4 + ((1, 1), (1, -1), (-1, 1), (-1, -1))
        ns = n8 if diagonal else n4
        todo = []
        for y in range(self.h):
            for x in range(self.w):
                if self.p[y][x] is None and any(
                    self.get(x + dx, y + dy) is not None for dx, dy in ns
                ):
                    todo.append((x, y))
        for x, y in todo:
            self.p[y][x] = c

    def text(self, x, y, s, font: "Font", c, shadow=None, outline=None,
             align="left", gradient=None):
        """Draw text with its top-left at (x, y) (or centred on x)."""
        bmp = font.render(s)
        w = len(bmp[0]) if bmp else 0
        if align == "center":
            x = x - w // 2
        elif align == "right":
            x = x - w
        x, y = int(x), int(y)
        if outline:
            for j, row in enumerate(bmp):
                for i, on in enumerate(row):
                    if on:
                        for dx in (-1, 0, 1):
                            for dy in (-1, 0, 1):
                                self.set(x + i + dx, y + j + dy, outline)
        if shadow:
            sc, (sx, sy) = shadow
            for j, row in enumerate(bmp):
                for i, on in enumerate(row):
                    if on:
                        self.set(x + i + sx, y + j + sy, sc)
        for j, row in enumerate(bmp):
            col = c
            if gradient:
                col = gradient[min(len(gradient) - 1, j * len(gradient) // max(1, len(bmp)))]
            for i, on in enumerate(row):
                if on:
                    self.set(x + i, y + j, col)
        return w


# --------------------------------------------------------------------------
# Fonts (rasterised from pixel TTF/WOFF fonts with Pillow, then thresholded)
# --------------------------------------------------------------------------
class Font:
    """A pixel font. With `space`, glyphs are laid out one by one on whole-pixel
    advances (even spacing, wider gaps between words) instead of by Pillow."""

    def __init__(self, name, size, threshold=128, space=None, tracking=0):
        self.f = ImageFont.truetype(os.path.join(FONTS, name), size)
        self.size = size
        self.threshold = threshold
        self.space, self.tracking = space, tracking
        self.ascent, self.descent = self.f.getmetrics()
        self.cache = {}
        self.glyphs = {}

    @property
    def height(self):
        return self.ascent + self.descent

    def length(self, s):
        if self.space is None:
            return self.f.getlength(s)
        return sum(self.space if ch == " " else self._glyph(ch)[0] + self.tracking for ch in s)

    def width(self, s):
        b = self.render(s)
        return len(b[0]) if b else 0

    def _glyph(self, ch):
        if ch not in self.glyphs:
            adv = max(1, round(self.f.getlength(ch)))
            im = Image.new("L", (adv + 10, self.height + 2), 0)
            ImageDraw.Draw(im).text((3, self.ascent + 1), ch, font=self.f, fill=255, anchor="ls")
            px = im.load()
            on = [(x - 3, y) for y in range(im.height) for x in range(im.width) if px[x, y] >= self.threshold]
            self.glyphs[ch] = (adv, on)
        return self.glyphs[ch]

    def _bitmap(self, s):
        h = self.height + 2
        if self.space is None:
            w = int(self.f.getlength(s)) + 4
            im = Image.new("L", (w + 4, h), 0)
            ImageDraw.Draw(im).text((2, self.ascent + 1), s, font=self.f, fill=255, anchor="ls")
            px = im.load()
            return [[px[x, y] >= self.threshold for x in range(im.width)] for y in range(h)]
        w = int(self.length(s)) + 12
        grid = [[False] * w for _ in range(h)]
        x = 3
        for ch in s:
            if ch == " ":
                x += self.space
                continue
            adv, on = self._glyph(ch)
            for gx, gy in on:
                if 0 <= x + gx < w:
                    grid[gy][x + gx] = True
            x += adv + self.tracking
        return grid

    def render(self, s):
        if s in self.cache:
            return self.cache[s]
        grid = self._bitmap(s)
        h = len(grid)
        cols = [x for x in range(len(grid[0])) if any(grid[y][x] for y in range(h))]
        if not cols:
            bmp = [[False] * max(1, int(self.length(s)))]
        else:
            bmp = [row[cols[0]:cols[-1] + 1] for row in grid]
        self.cache[s] = bmp
        return bmp

    def wrap(self, text, max_w):
        words, lines, cur = text.split(), [], ""
        for wd in words:
            t = (cur + " " + wd).strip()
            if self.length(t) <= max_w:
                cur = t
            else:
                lines.append(cur)
                cur = wd
        if cur:
            lines.append(cur)
        return lines


# --------------------------------------------------------------------------
# SVG output
# --------------------------------------------------------------------------
def _rects(canvas: Canvas):
    """Greedy merge: horizontal runs, then stack identical runs vertically."""
    open_runs = {}  # (x0, x1, colour) -> y_start
    out = defaultdict(list)
    for y in range(canvas.h + 1):
        runs = set()
        if y < canvas.h:
            row = canvas.p[y]
            x = 0
            while x < canvas.w:
                c = row[x]
                if c is None:
                    x += 1
                    continue
                x1 = x
                while x1 + 1 < canvas.w and row[x1 + 1] == c:
                    x1 += 1
                runs.add((x, x1, c))
                x = x1 + 1
        for key in list(open_runs):
            if key not in runs:
                ys = open_runs.pop(key)
                x0, x1, c = key
                out[c].append((x0, ys, x1 - x0 + 1, y - ys))
        for key in runs:
            if key not in open_runs:
                open_runs[key] = y
    return out


def paths(canvas: Canvas, extra=""):
    parts = []
    for c, rects in sorted(_rects(canvas).items()):
        d = "".join(f"M{x} {y}h{w}v{h}h-{w}z" for x, y, w, h in rects)
        parts.append(f'<path fill="{c}"{extra} d="{d}"/>')
    return "".join(parts)


class SVG:
    def __init__(self, w, h, title, desc=""):
        self.w, self.h = w, h
        self.title, self.desc = title, desc
        self.body = []
        self.css = []

    def add(self, canvas: Canvas, cls=None, style=None, dx=0, dy=0):
        attrs = ""
        if cls:
            attrs += f' class="{cls}"'
        if style:
            attrs += f' style="{style}"'
        inner = paths(canvas)
        if dx or dy:
            inner = f'<g transform="translate({dx} {dy})">{inner}</g>'
        self.body.append(f"<g{attrs}>{inner}</g>")

    def raw(self, s):
        self.body.append(s)

    def style(self, s):
        self.css.append(s)

    def render(self, scale=4):
        esc = lambda s: s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        css = "".join(self.css)
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" '
            f'width="{self.w * scale}" height="{self.h * scale}" shape-rendering="crispEdges" '
            f'role="img" aria-labelledby="t d">'
            f'<title id="t">{esc(self.title)}</title><desc id="d">{esc(self.desc)}</desc>'
            + (f"<style>{css}</style>" if css else "")
            + "".join(self.body)
            + "</svg>"
        )

    def save(self, path, scale=4):
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(self.render(scale))


# --------------------------------------------------------------------------
# Animation helpers (pure CSS inside the SVG: works when GitHub shows it as <img>)
# --------------------------------------------------------------------------
def frames_css(name, n):
    """Keyframes that show one of `n` stacked frames at a time."""
    pct = 100 / n
    return (f"@keyframes {name}{{0%{{opacity:1}}{pct:.3f}%{{opacity:0}}100%{{opacity:0}}}}")


def rng(seed):
    return random.Random(seed)


def lerp(a, b, t):
    return a + (b - a) * t


def hexmix(c1, c2, t):
    a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(lerp(x, y, t)):02x}" for x, y in zip(a, b))


def dist(x0, y0, x1, y1):
    return math.hypot(x1 - x0, y1 - y0)
