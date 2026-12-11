"""Hand-drawn sprites and procedural props."""
from __future__ import annotations

from palette import *  # noqa: F401,F403
from pixel import Canvas

# --------------------------------------------------------------------------
# The hooded mage (region map, shaded automatically)
#   h hood  S face shadow  e eyes  b jaw bone  c cloak  r red trim
#   a sleeve  g bony hand
# --------------------------------------------------------------------------
MAGE = [
    "..........hhh",
    "........hhhhhh",
    "......hhhhhhhhh",
    ".....hhhhhhhhhhh",
    "....hhhhhhhhhhhhh",
    "....hhhhhhhhhhhhhh",
    "...hhhhhhhhSSSShhhh",
    "...hhhhhhhSSSSSSShhh",
    "...hhhhhhSSSSSSSSShh",
    "..hhhhhhhSSSeeSSeeShh",
    "..hhhhhhhSSSSSSSSSShh",
    "..hhhhhhhSSSSbbbbbShh",
    "..hhhhhhhhSSbSbSbSShh",
    "..hhhhhhhhhSSSSSSShhh",
    ".hhhhhhhhhhhhhhhhhhhhh",
    ".hhrrhhhhhhhhhhhhhhrrhh",
    ".hcrrrrrrrrrrrrrrrrrchh",
    ".cccccccccccccrcccccaaaa",
    "ccccccccccccccrccccaaaaaa",
    "ccccccccccccccrcccaaaaaagg",
    "ccccccccccccccrccaaaaaa.gg",
    "ccccccccccccccrrcaaaa....g",
    "cccccccccccccccrccc",
    ".ccccccccccccccrccc",
    ".cccccccccccccccrccc",
    ".cccccccccccccccrcccc",
    ".cccccccccccccccrcccc",
    "cccccccccccccccccrcccc",
    "cccccccccccccccccrccccc",
    "cccccccccccccccccrccccc",
    "ccccccccccccccccccrccccc",
    "ccccccccccccccccccrccccc",
    "ccccccccccccccccccrcccccc",
    "cccccccccccccccccccrccccc",
    "cccccccccccccccccccrcccccc",
    "ccccccccccccccccccccrccccc",
    "ccccccccccccccccccccrcccccc",
    "ccccccccccccccccccccrcccccc",
    "c.cccccc.ccccccccc.crcccc.cc",
    "c..cccc..ccc.cccc..crccc..cc",
    "....cc....c...cc....rc.....c",
]

HOOD = ["#120a1b", "#1f1230", "#2f1c47", "#4a2c6e", "#7b4fb0"]
CLOAK = ["#0d0714", "#170d22", "#241536", "#38214f", "#5a3680"]


def mage(rim=ARCANE[3]):
    """Return (body canvas, eyes canvas). Light comes from the staff (right)."""
    w = max(len(r) for r in MAGE)
    rows = [r.ljust(w, ".") for r in MAGE]
    h = len(rows)
    cv = Canvas(w + 2, h + 2)
    eyes = Canvas(w + 2, h + 2)

    def reg(x, y):
        if 0 <= y < h and 0 <= x < w:
            return rows[y][x]
        return "."

    body = set("hcar")
    for y in range(h):
        for x in range(w):
            r = rows[y][x]
            if r == ".":
                continue
            X, Y = x + 1, y + 1
            right_open = reg(x + 1, y) not in body | {"S", "e", "b", "g"}
            left_open = reg(x - 1, y) == "."
            top_open = reg(x, y - 1) == "."
            if r in "hca":
                pal = HOOD if r == "h" else CLOAK
                c = pal[2]
                if left_open:
                    c = pal[1]
                if top_open:
                    c = pal[3]
                if right_open:
                    c = pal[4] if r == "h" else pal[3]
                if reg(x + 1, y) in "Se" and r == "h":
                    c = pal[1]  # hood lip casts shadow into the face
                # folds in the cloak
                if r == "c" and y > 22 and (x + (y // 7)) % 6 == 0:
                    c = pal[1]
                cv.set(X, Y, c)
            elif r == "r":
                cv.set(X, Y, RED[2] if right_open or top_open else RED[1])
            elif r == "S":
                cv.set(X, Y, "#030105")
            elif r == "e":
                cv.set(X, Y, "#030105")
                eyes.set(X, Y, RED[3])
            elif r == "b":
                cv.set(X, Y, BONE[2])
            elif r == "g":
                cv.set(X, Y, BONE[1])
    cv.outline(OUTLINE)
    return cv, eyes


def staff(height):
    """Gnarled staff with a claw that holds the orb (orb drawn separately)."""
    cv = Canvas(9, height)
    for y in range(8, height):
        cv.set(3, y, WOOD[2])
        cv.set(4, y, WOOD[3] if y % 9 not in (0, 1) else WOOD[2])
        if y % 11 == 5:
            cv.set(5, y, WOOD[2])  # knot
    # claw prongs
    for x, y in [(1, 2), (1, 3), (1, 4), (2, 5), (2, 6), (3, 7),
                 (7, 2), (7, 3), (7, 4), (6, 5), (6, 6), (5, 7), (4, 7),
                 (2, 1), (6, 1)]:
        cv.set(x, y, WOOD[2])
    cv.outline(OUTLINE)
    return cv


def orb(r=3):
    cv = Canvas(2 * r + 3, 2 * r + 3)
    c = r + 1
    cv.disc(c, c, r, ARCANE[2])
    cv.disc(c + 0.6, c + 0.6, r - 1, ARCANE[1])
    cv.disc(c - 0.4, c - 0.4, r - 1.2, ARCANE[3])
    cv.set(c - 1, c - 1, ARCANE[5])
    cv.set(c - 1, c, ARCANE[4])
    return cv


FLAMES = [
    ["...a...", "..aA...", "..aAa..", ".aAWAa.", ".aAWAa.", "..aAa.."],
    ["....a..", "...Aa..", "..aAa..", ".aAWAa.", ".aAWAa.", "..aAa.."],
    ["..a....", "..aA...", ".aAAa..", ".aAWAa.", "..AWAa.", "..aAa.."],
]
FLAME_PAL = {"a": ARCANE[2], "A": ARCANE[3], "W": ARCANE[4]}

FIRE = [
    ["..a..", ".aA..", ".aYa.", "aYWYa", ".aYa."],
    ["...a.", "..Aa.", ".aYa.", "aYWYa", ".aYa."],
    [".a...", ".aA..", ".aYA.", "aYWYa", ".aYa."],
]
FIRE_PAL = {"a": EMBER[0], "A": EMBER[1], "Y": EMBER[2], "W": EMBER[3]}

BAT = [
    ["K.....K", "KK.K.KK", ".KKKKK.", "...K..."],
    ["...K...", ".KKKKK.", "KK...KK", "K.....K"],
]

TOMB = [
    "..KKKK..",
    ".KsSSsK.",
    "KsSSSSsK",
    "KsSKKSsK",
    "KsSSSSsK",
    "KsSKKSsK",
    "KsSSSSsK",
    "KsSSSSsK",
]
CROSS = [
    "..KK..",
    ".KsSK.",
    "KKsSKK",
    "KssSSK",
    "KKsSKK",
    ".KsSK.",
    ".KsSK.",
    ".KsSK.",
]
TOMB_PAL = {"K": OUTLINE, "s": STONE[3], "S": STONE[2]}

SKULL = [
    ".KKKKK.",
    "KbbbbbK",
    "KbKbKbK",
    "KbbbbbK",
    ".KbKbK.",
]
SKULL_PAL = {"K": OUTLINE, "b": BONE[1]}


def dead_tree(cv: Canvas, x, y, height, rnd, color=OUTLINE, spread=1.0):
    """Recursive gnarled tree growing up from (x, y)."""
    def branch(x0, y0, ang, length, thick, depth):
        import math
        x1 = x0 + math.cos(ang) * length
        y1 = y0 - math.sin(ang) * length
        for t in range(thick):
            cv.line(x0 + t, y0, x1 + t, y1, color)
        if depth <= 0 or length < 3:
            return
        n = 2 if depth > 1 else rnd.choice([1, 2])
        for i in range(n):
            na = ang + (rnd.uniform(0.35, 0.9) * spread) * (1 if i == 0 else -1)
            branch(x1, y1, na, length * rnd.uniform(0.55, 0.75), max(1, thick - 1), depth - 1)

    import math
    branch(x, y, math.pi / 2 + rnd.uniform(-0.15, 0.15), height * 0.45, 2, 4)


def torch(flame_frames=True):
    """Wall torch body (static). Fire frames come from FIRE."""
    cv = Canvas(9, 16)
    cv.rect(3, 7, 3, 2, GOLD[1])
    cv.rect(4, 9, 1, 6, WOOD[2])
    cv.rect(3, 6, 3, 1, GOLD[2])
    cv.set(2, 6, GOLD[1])
    cv.set(6, 6, GOLD[1])
    cv.outline(OUTLINE)
    return cv


def candle(h=6):
    cv = Canvas(5, h + 4)
    cv.rect(1, 3, 3, h, BONE[1])
    cv.rect(1, 3, 1, h, BONE[0])
    cv.rect(3, 3, 1, h, BONE[2])
    cv.set(2, 2, OUTLINE)
    cv.rect(0, h + 2, 5, 1, BONE[2])
    return cv


CANDLE_FLAME = [
    [".a.", "aYa", ".W."],
    ["a..", "aYa", ".W."],
    ["..a", "aYa", ".W."],
]


# --------------------------------------------------------------------------
# Hand-drawn replacements for logos that do not survive downscaling
# --------------------------------------------------------------------------
GOPHER = [
    "..cc........cc..",
    ".cCCc......cCCc.",
    ".cccccccccccccc.",
    "cccccccccccccccc",
    "ccwwwwccccwwwwcc",
    "cwwwwwwccwwwwwwc",
    "cwwwkkwccwwwkkwc",
    "cwwwkkwccwwwkkwc",
    "cwwwwwwccwwwwwwc",
    "ccwwwwcnncwwwwcc",
    "ccccccnkkncccccc",
    "cccccccnnccccccc",
    "cccccccwwccccccc",
    ".cccccccccccccc.",
    "..cccccccccccc..",
    "...cc......cc...",
]
GOPHER_PAL = {"c": "#00add8", "C": "#7fd8ee", "w": "#ffffff", "k": "#101018", "n": "#e8c9a0"}

DOLPHIN = [
    "..........bb....",
    "........bbbb....",
    "......bbbbbb....",
    "....bbbbbbbbb...",
    "..bbbbbbbbbbbb..",
    ".bbbbbbbbbbbbbb.",
    "bbkbbbbbbbbbbbbb",
    "bbbbbbBBBbbbbbbb",
    ".BBB.....BBbbbbb",
    "..........Bbbbb.",
    "...........bbbb.",
    "...........obbbo",
    "..........oo..oo",
    ".........oo....o",
]
DOLPHIN_PAL = {"b": "#00758f", "B": "#00546b", "k": "#ffffff", "o": "#f29111"}

LINKEDIN = [
    ".bbbbbbbbbb.",
    "bbbbbbbbbbbb",
    "bbwwbbbbbbbb",
    "bbwwbbbbbbbb",
    "bbbbbbbbbbbb",
    "bbwwbwwwwbbb",
    "bbwwbwwwwwbb",
    "bbwwbwwbbwwb",
    "bbwwbwwbbwwb",
    "bbwwbwwbbwwb",
    "bbbbbbbbbbbb",
    ".bbbbbbbbbb.",
]
LINKEDIN_PAL = {"b": "#0a66c2", "w": "#f4ead2"}

OCTOCAT = [
    "....bbbbb....",
    "..bbbbbbbbb..",
    ".bbKbbbbbKbb.",
    ".bbKKKKKKKbb.",
    "bbKKKKKKKKKbb",
    "bbKKKKKKKKKbb",
    "bbKKKKKKKKKbb",
    "bbbKKKKKKKbbb",
    "bKbbbKKKbbbbb",
    ".bKKbKKKbbbb.",
    ".bbbbKKKbbbb.",
    "..bbbKbKbbb..",
    "....bbbbb....",
]
OCTOCAT_PAL = {"b": "#f4ead2", "K": "#0d0714"}

RAVEN = [
    ".....KKK........",
    "....KKKKK.......",
    "...KeKKKKK......",
    "bbKKKKKKKK......",
    "...KKKKKKKK.....",
    "....KHKKKKKK....",
    "....KHHKKKKKKK..",
    ".....KHHKKKKKKKK",
    "......KKKKKKK.KK",
    ".......KKKKK...K",
    "........b..b....",
    ".......bb.bb....",
]
RAVEN_PAL = {"K": "#140e1e", "H": "#3a2d52", "b": "#8a8296", "e": None}

POTION = [
    "..KKK..",
    "..KbK..",
    "..KgK..",
    ".KgggK.",
    "KgGGGgK",
    "KGGWGGK",
    "KGGGGGK",
    ".KKKKK.",
]
POTION_PAL = {"K": OUTLINE, "b": WOOD[2], "g": "#4a4058", "G": SPECTRAL[2], "W": SPECTRAL[3]}

SWORDS = [
    "K.......K",
    "WK.....KW",
    ".WK...KW.",
    "..WK.KW..",
    "...WKW...",
    "..GKWKG..",
    ".GG...GG.",
    "KR.....RK",
    "K.......K",
]
SWORDS_PAL = {"K": OUTLINE, "W": BONE[0], "G": GOLD[2], "R": RED[2]}

SHIELD = [
    "KKKKKKK",
    "KrrGrrK",
    "KrGGGrK",
    "KrrGrrK",
    "KrrGrrK",
    ".KrrrK.",
    "..KrK..",
    "...K...",
]
SHIELD_PAL = {"K": OUTLINE, "r": RED[1], "G": GOLD[2]}

CRYSTAL = [
    "..KKK..",
    ".KaAaK.",
    "KaAWAaK",
    "KaAAAaK",
    ".KaaaK.",
    "..KKK..",
    ".KgggK.",
    "KKKKKKK",
]
CRYSTAL_PAL = {"K": OUTLINE, "a": ARCANE[2], "A": ARCANE[3], "W": ARCANE[4], "g": GOLD[1]}


# --------------------------------------------------------------------------
# Extra icons (character sheet + AI tools without a devicon)
# --------------------------------------------------------------------------
SCROLL = [
    "KKKKKKKK",
    "KPppppPK",
    ".KpkkpK.",
    ".KppppK.",
    ".KpkkpK.",
    "KPppppPK",
    "KKKKKKKK",
]
SCROLL_PAL = {"K": OUTLINE, "P": PARCH[3], "p": PARCH[1], "k": INK}

DIE = [
    "KKKKKKK",
    "KwwwwwK",
    "KwRwwwK",
    "KwwRwwK",
    "KwwwRwK",
    "KwwwwwK",
    "KKKKKKK",
]
DIE_PAL = {"K": OUTLINE, "w": BONE[0], "R": RED[2]}

PLUG = [
    "...kk....kk...",
    "...kk....kk...",
    "...kk....kk...",
    ".wwwwwwwwwwww.",
    ".wWWWWWWWWWWw.",
    ".wWWWWWWWWWWw.",
    ".wWWWWWWWWWWw.",
    "..wWWWWWWWWw..",
    "...wWWWWWWw...",
    "....wwWWww....",
    ".....wWWw.....",
    ".....wWWw..a..",
    "......ww..aAa.",
    "...........a..",
]
PLUG_PAL = {"k": "#6b6375", "w": "#3a3340", "W": BONE[1], "a": ARCANE[3], "A": ARCANE[5]}

VECTOR = [
    "...........aaa",
    "............aa",
    "...........a.a",
    "..........a...",
    "k........a....",
    "k.......a.....",
    "k......a......",
    "k.....a.......",
    "k....a........",
    "k...a.........",
    "k..a..........",
    "k.a...........",
    "ka............",
    "kkkkkkkkkkkkkk",
]
VECTOR_PAL = {"k": "#336791", "a": ARCANE[2]}
