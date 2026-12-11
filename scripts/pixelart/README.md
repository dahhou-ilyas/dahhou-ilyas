# Pixel-art generator

Every image of the profile README is drawn by code, pixel by pixel, and saved
as an animated SVG in `assets/` (one SVG unit = one pixel, CSS animations inside).

```bash
pip install pillow
python3 scripts/pixelart/generate.py            # all panels
python3 scripts/pixelart/generate.py banner     # a single panel
```

| File | What it holds |
|------|---------------|
| `generate.py` | the panels: banner, legend (about), forge & arcade (projects), spellbook (stack), dungeon frame, guild, buttons, footer |
| `sprites.py` | hand-drawn sprites (mage, raven, icons...) |
| `palette.py` | the dark-fantasy colour palette |
| `pixel.py` | tiny engine: canvas, pixel fonts, SVG export |
| `frame_snake.py` | used by the workflow: puts the contribution snake inside `dungeon-frame.svg` |
| `build_icons.py` | turns devicon logos into 18×18 pixel icons (`data/icons.png`); only needed to add a technology |

To change a text (about, projects, stack), edit the constants at the top of each
panel in `generate.py`, run the script and commit `assets/`.

Fonts: Jacquard 24 / Jacquard 12, Pixelify Sans, Tiny5 — SIL Open Font License
(licences in `fonts/`). Tech logos adapted from [devicon](https://github.com/devicons/devicon) (MIT).
