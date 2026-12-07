"""Blind embossing: relief pressed into the sheet with no ink (user, 2026-12-07).

python3 design/paper/emboss.py  ->  public/images/emboss-*.webp

A blind emboss is paper, not ink: a die raises (or presses in) the stock and the room light
does the rest. Each tile is the relief's lighting only, as an RGBA overlay on the paper token:
faces turned to the light (top left, the same side as the page's reading order) get a little
warm white, faces turned away a little warm shadow; flat paper stays fully transparent. No ink
colour, no screen, no plate: these are not printed elements and never go through the press.

The relief is built from shapes with Pillow and lit with SciPy (a Gaussian die bevel, then the
surface gradient against the light). The page's paper grain (one ::after layer above everything)
lies over the tiles, so the emboss takes the same fibre as the sheet.

Tiles (CSS px, rendered at 2×):
  emboss-venn     the three research circles as one raised die; overlaps stack higher
  emboss-01..03   Compact section numerals, debossed (pressed in), Bricolage 750
  emboss-seal     a round raised seal: double rim and the G/Z monogram
"""
import pathlib, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

S = 2                                      # device px per CSS px
root = pathlib.Path(__file__).resolve().parents[2]
font_path = root / 'design' / 'paper' / 'sources' / 'BricolageGrotesque-750-opsz96.ttf'
out_dir = root / 'public' / 'images'
rng = np.random.default_rng(20261207)

LIGHT = np.array([-1.0, -1.2]); LIGHT /= np.linalg.norm(LIGHT)     # toward the light: up and left
HIGHLIGHT = (255, 253, 247)                 # warm white of lit paper
SHADOW = (92, 74, 50)                       # warm shade of the same stock

def canvas(w, h):
    return Image.new('L', (w * S, h * S), 0)

def mask(img):
    return np.asarray(img, dtype=np.float64) / 255

def light(height, *, bevel, depth, hi=.62, sh=.30, deboss=False):
    """Lit relief of a height field (0..n levels) as RGBA. bevel: die softness (CSS px)."""
    h = ndimage.gaussian_filter(height, bevel * S)
    if deboss: h = -h
    gy, gx = np.gradient(h)
    s = -(gx * LIGHT[0] + gy * LIGHT[1]) * depth * S
    # Paper takes the die unevenly: a low-frequency press variation and a faint tooth.
    press = ndimage.gaussian_filter(rng.standard_normal(h.shape), 40 * S)
    press = 1 + .35 * press / (press.std() + 1e-9)
    tooth = 1 + .18 * ndimage.gaussian_filter(rng.standard_normal(h.shape), .7 * S) / .25
    s = s * np.clip(press, .55, 1.45) * np.clip(tooth, .6, 1.4)
    a_hi = np.clip(s, 0, 1) * hi
    a_sh = np.clip(-s, 0, 1) * sh
    rgba = np.zeros(h.shape + (4,))
    a = a_hi + a_sh
    for i in range(3):
        rgba[..., i] = np.where(a_hi >= a_sh, HIGHLIGHT[i], SHADOW[i])
    rgba[..., 3] = a
    return Image.fromarray(np.dstack([rgba[..., :3], rgba[..., 3:] * 255]).round().clip(0, 255).astype(np.uint8), 'RGBA')

def save(img, name):
    path = out_dir / f'{name}.webp'
    img.save(path, quality=86, method=6, alpha_quality=90)
    print('wrote', path, img.size)

# Venn: three equal circles, horizontal, middle one lowered (the home map's geometry, §14).
def venn():
    W, H, r, gap, drop = 760, 420, 150, 200, 24
    height = np.zeros((H * S, W * S))
    for i, dy in enumerate((0, drop, 0)):
        cx, cy = W / 2 + (i - 1) * gap, H / 2 - drop / 2 + dy
        im = canvas(W, H); ImageDraw.Draw(im).ellipse([(cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S], fill=255)
        height += mask(im)
    save(light(height, bevel=2.6, depth=7), 'emboss-venn')

def numeral(text, size=300):
    font = ImageFont.truetype(str(font_path), size * S)
    x0, y0, x1, y1 = font.getbbox(text)
    pad = 24
    W, H = (x1 - x0) // S + 2 * pad, (y1 - y0) // S + 2 * pad
    im = canvas(W, H)
    ImageDraw.Draw(im).text((pad * S - x0, pad * S - y0), text, font=font, fill=255)
    return light(mask(im), bevel=2.2, depth=6, deboss=True)

def seal():
    D = 220; c = D / 2
    im = canvas(D, D); d = ImageDraw.Draw(im)
    def ring(r, w):
        d.ellipse([(c - r) * S, (c - r) * S, (c + r) * S, (c + r) * S], outline=255, width=int(w * S))
    ring(104, 5); ring(92, 2)
    for k in range(48):                    # a milled inner rim, like a notary die
        a = k / 48 * 2 * math.pi
        x0, y0 = c + 80 * math.cos(a), c + 80 * math.sin(a)
        x1, y1 = c + 86 * math.cos(a), c + 86 * math.sin(a)
        d.line([x0 * S, y0 * S, x1 * S, y1 * S], fill=255, width=int(2 * S))
    font = ImageFont.truetype(str(font_path), 104 * S)
    for ch, dx, dy in (('G', -26, 4), ('Z', 26, -4)):   # the G/Z mark's spacing, §G/Z
        bx0, by0, bx1, by1 = font.getbbox(ch)
        d.text(((c + dx) * S - (bx0 + bx1) / 2, (c + dy) * S - (by0 + by1) / 2), ch, font=font, fill=255)
    height = mask(im)
    save(light(height, bevel=1.6, depth=6), 'emboss-seal')

venn()
for n in ('01', '02', '03'):
    save(numeral(n), f'emboss-{n}')
seal()
