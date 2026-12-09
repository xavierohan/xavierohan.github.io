"""Stick-figure thumbnails for the publication list, in the style of the ReGAIN page art.

Run:  python3 scripts/pub_art.py            (writes public/img/pubs/<key>.png, 4x resolution)
      python3 scripts/pub_art.py --svg-only (writes only the .svg sources to the scratch dir given by PUB_ART_TMP)

Each thumbnail is a 240x180 SVG, rendered to PNG with headless Chrome so the hand-written
Caveat labels are baked in.
"""
import os
import pathlib
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / 'public' / 'img' / 'pubs'
CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'

INK = '#2b2622'
ORANGE, PURPLE = '#f0a23b', '#8b6fd6'
BLUE, CORAL, GREEN, GREY = '#2f6fd6', '#e0533f', '#0e8a6d', '#c3bdb5'
PAPER = '#fbf8f3'
HEAD_R = 11
W, H = 240, 180

# ── stick figures (joints relative to the feet baseline; x right, y down) ──────────────────
POSES = {
    'stand':   dict(hip=(0, -25), neck=(0, -50), head=(0, -63),
                    arms=[[(0, -46), (-6, -35), (-8, -25)], [(0, -46), (6, -35), (8, -25)]],
                    legs=[[(0, -25), (-3, -12), (-6, 0)], [(0, -25), (3, -12), (6, 0)]]),
    'crouch':  dict(hip=(-3, -17), neck=(8, -39), head=(15, -50),
                    arms=[[(6, -36), (-3, -29), (-12, -24)], [(6, -36), (0, -27), (-8, -20)]],
                    legs=[[(-3, -17), (8, -10), (1, 0)], [(-3, -17), (11, -9), (6, 0)]]),
    'air':     dict(hip=(0, -48), neck=(7, -72), head=(13, -85),
                    arms=[[(5, -68), (-5, -63), (-14, -57)], [(5, -68), (-2, -60), (-10, -53)]],
                    legs=[[(0, -48), (12, -40), (3, -30)], [(0, -48), (14, -38), (6, -29)]]),
    'land':    dict(hip=(-2, -19), neck=(10, -40), head=(17, -51),
                    arms=[[(9, -37), (18, -33), (27, -31)], [(9, -37), (16, -31), (24, -28)]],
                    legs=[[(-2, -19), (8, -9), (4, 0)], [(-2, -19), (12, -9), (11, 0)]]),
    'scratch': dict(hip=(0, -25), neck=(0, -50), head=(0, -63),
                    arms=[[(0, -46), (-6, -35), (-8, -25)], [(0, -46), (12, -55), (11, -67)]],
                    legs=[[(0, -25), (-3, -12), (-6, 0)], [(0, -25), (3, -12), (6, 0)]]),
    'point':   dict(hip=(0, -25), neck=(0, -50), head=(0, -63),
                    arms=[[(0, -46), (-6, -35), (-8, -25)], [(0, -46), (13, -48), (25, -52)]],
                    legs=[[(0, -25), (-3, -12), (-6, 0)], [(0, -25), (3, -12), (6, 0)]]),
    'walk':    dict(hip=(0, -25), neck=(2, -50), head=(3, -63),
                    arms=[[(1, -46), (-7, -37), (-11, -29)], [(1, -46), (8, -37), (14, -31)]],
                    legs=[[(0, -25), (-6, -13), (-11, 0)], [(0, -25), (6, -12), (9, 0)]]),
    'jack':    dict(hip=(0, -25), neck=(0, -50), head=(0, -63),
                    arms=[[(0, -46), (-11, -55), (-19, -67)], [(0, -46), (11, -55), (19, -67)]],
                    legs=[[(0, -25), (-7, -12), (-14, 0)], [(0, -25), (7, -12), (14, 0)]]),
    # a generated jumping jack gone wrong: an extra arm, an elbow bent backwards, a knee the wrong way
    'jack_bad': dict(hip=(0, -25), neck=(0, -50), head=(0, -63),
                     arms=[[(0, -46), (-11, -55), (-19, -67)], [(0, -46), (14, -50), (8, -66)],
                           [(0, -46), (12, -38), (21, -31)]],
                     legs=[[(0, -25), (-7, -12), (-14, 0)], [(0, -25), (13, -15), (12, 0)]]),
    'carry':   dict(hip=(-2, -19), neck=(8, -41), head=(15, -52),
                    arms=[[(6, -38), (14, -30), (22, -27)], [(6, -38), (12, -28), (20, -24)]],
                    legs=[[(-2, -19), (6, -10), (3, 0)], [(-2, -19), (10, -9), (9, 0)]]),
}


def fig(pose, x, y, color, s=1.0, mood='smile', flip=False, limb=INK):
    """A stick figure standing with its feet at (x, y). flip=True makes it face left."""
    P = POSES[pose]
    T = lambda p: f'{p[0] * s:.1f},{p[1] * s:.1f}'
    sw = 3.3 * s
    tr = f'translate({x} {y})' + (' scale(-1 1)' if flip else '')
    g = [f'<g transform="{tr}" fill="none" stroke="{limb}" stroke-width="{sw:.1f}" stroke-linecap="round" stroke-linejoin="round">']
    for l in P['arms'] + P['legs']:
        g.append(f'<polyline points="{" ".join(T(p) for p in l)}"/>')
    (hx0, hy0), (nx, ny) = P['hip'], P['neck']
    g.append(f'<line x1="{hx0 * s:.1f}" y1="{hy0 * s:.1f}" x2="{nx * s:.1f}" y2="{ny * s:.1f}" stroke="{color}" stroke-width="{sw * 2:.1f}"/>')
    hx, hy, r = P['head'][0] * s, P['head'][1] * s, HEAD_R * s
    g.append(f'<circle cx="{hx:.1f}" cy="{hy:.1f}" r="{r:.1f}" fill="#fff"/>')
    for ex in (2.6, 7.0):
        g.append(f'<circle cx="{hx + ex * s:.1f}" cy="{hy - 1.8 * s:.1f}" r="{1.5 * s:.2f}" fill="{limb}" stroke="none"/>')
    if mood == 'smile':
        g.append(f'<path d="M{hx + 2.2 * s:.1f} {hy + 3 * s:.1f} q {2.6 * s:.1f} {2.6 * s:.1f} {5.2 * s:.1f} 0" stroke-width="{1.5 * s:.1f}"/>')
    elif mood == 'o':
        g.append(f'<circle cx="{hx + 4.8 * s:.1f}" cy="{hy + 4 * s:.1f}" r="{1.6 * s:.1f}" stroke-width="{1.3 * s:.1f}"/>')
    elif mood == 'flat':
        g.append(f'<path d="M{hx + 2.4 * s:.1f} {hy + 4.2 * s:.1f} q {2.4 * s:.1f} {-1.4 * s:.1f} {4.8 * s:.1f} 0" stroke-width="{1.4 * s:.1f}"/>')
    g.append('</g>')
    return ''.join(g)


# ── small drawing helpers ──────────────────────────────────────────────────────────────────
TEXT_SCALE = 1.2   # bump all hand-written labels so they read at thumbnail size


def hand(x, y, txt, col=INK, size=18, anchor='middle', rot=0):
    size = round(size * TEXT_SCALE, 1)
    t = f' transform="rotate({rot} {x} {y})"' if rot else ''
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="Caveat, cursive" font-size="{size}" fill="{col}"{t}>{txt}</text>'


def num(x, y, txt, size=9, col=INK, anchor='start'):
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="DM Sans, sans-serif" font-size="{size}" font-weight="600" fill="{col}">{txt}</text>'


def dash(d, col=INK, w=2):
    return f'<path d="{d}" stroke="{col}" stroke-width="{w}" stroke-dasharray="1.5 6.5" fill="none" stroke-linecap="round"/>'


def arrow(x0, y0, x1, y1, col=INK, w=2):
    """A slightly curved hand-drawn arrow."""
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2 - 6
    import math
    a = math.atan2(y1 - my, x1 - mx)
    h1 = (x1 - 7 * math.cos(a - .5), y1 - 7 * math.sin(a - .5))
    h2 = (x1 - 7 * math.cos(a + .5), y1 - 7 * math.sin(a + .5))
    return (f'<g fill="none" stroke="{col}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round">'
            f'<path d="M{x0} {y0} Q {mx} {my} {x1} {y1}"/>'
            f'<path d="M{h1[0]:.1f} {h1[1]:.1f} L {x1} {y1} L {h2[0]:.1f} {h2[1]:.1f}"/></g>')


def ground(x0, x1, y):
    return (f'<path d="M{x0} {y} C {x0 + (x1 - x0) * .3} {y + 1.4}, {x0 + (x1 - x0) * .7} {y - 1.4}, {x1} {y}" '
            f'stroke="#ddd8d1" stroke-width="2" fill="none" stroke-linecap="round"/>')


def card(x, y, w, h, stroke=INK, fill='#fff', sw=1.8, rx=6):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'


def check(x, y, col=GREEN, s=1.0):
    return (f'<path d="M{x - 6 * s} {y} l {5 * s} {5 * s} l {9 * s} {-11 * s}" fill="none" stroke="{col}" '
            f'stroke-width="{3 * s}" stroke-linecap="round" stroke-linejoin="round"/>')


def dog(x, y, s=1.0, flip=False, col=INK):
    """A small fluffy dog standing with its feet at (x, y), facing right."""
    tr = f'translate({x} {y}) scale({-s if flip else s} {s})'
    return (f'<g transform="{tr}" fill="none" stroke="{col}" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round">'
            '<path d="M-16 -10 L -17 0 M -9 -10 L -9 0 M 6 -10 L 6 0 M 12 -10 L 13 0"/>'
            '<path d="M-20 -14 q 0 -10 14 -10 h 16 q 8 0 8 9 q 0 6 -8 6 h -22 q -8 0 -8 -5 z" fill="#fff"/>'
            '<path d="M-20 -16 q -8 -4 -6 -12" />'
            '<circle cx="20" cy="-28" r="8.5" fill="#fff"/>'
            '<path d="M14 -33 q -5 3 -3 11 q 4 -3 4 -9" fill="#fff"/>'
            f'<circle cx="23" cy="-30" r="1.3" fill="{col}" stroke="none"/>'
            f'<circle cx="28.5" cy="-26.5" r="1.6" fill="{col}" stroke="none"/>'
            '</g>')


def svg(body, bg=PAPER):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">'
            f'<rect width="{W}" height="{H}" fill="{bg}"/>{body}</svg>')


# ── 1. ReGAIN: the video, and its frame-by-frame temporal structure ───────────────────────
def regain():
    fw, fh, x0, y0 = 66, 42, 26, 18
    out = [f'<g transform="rotate(-6 60 90)">',
           f'<rect x="{x0 - 8}" y="{y0 - 5}" width="{fw + 16}" height="{3 * (fh + 6) + 4}" rx="6" fill="{INK}"/>']
    for k in range(7):
        yy = y0 - 2 + k * (3 * (fh + 6)) / 6
        out.append(f'<rect x="{x0 - 5.5}" y="{yy:.1f}" width="3.4" height="3.2" rx="1" fill="#fff" opacity=".85"/>')
        out.append(f'<rect x="{x0 + fw + 2.1}" y="{yy:.1f}" width="3.4" height="3.2" rx="1" fill="#fff" opacity=".85"/>')
    for k, pose in enumerate(['stand', 'crouch', 'air']):
        y = y0 + k * (fh + 6)
        out.append(f'<rect x="{x0}" y="{y}" width="{fw}" height="{fh}" rx="4" fill="#fff"/>')
        lift = -6 if pose == 'air' else 0
        out.append(fig(pose, x0 + fw / 2 - 3, y + fh - 4 + 9 * (pose == 'air') + lift, ORANGE, .38))
        out.append(num(x0 + 5, y + 11, k + 1, 8))
    out.append('</g>')
    # 3x3 frame-by-frame similarity grid
    c, gx, gy = 26, 140, 38
    vals = [[1, .55, .05], [.55, 1, .5], [.05, .5, 1]]
    def col(v):
        return f'rgb({int(255 - 31 * v)},{int(255 - 172 * v)},{int(253 - 190 * v)})'
    out.append('<g transform="rotate(4 180 80)">')
    for i in range(3):
        for j in range(3):
            out.append(f'<rect x="{gx + j * c + 1.5}" y="{gy + i * c + 1.5}" width="{c - 3}" height="{c - 3}" rx="4" fill="{col(vals[i][j])}"/>')
    out.append(f'<rect x="{gx - 2}" y="{gy - 2}" width="{3 * c + 4}" height="{3 * c + 4}" rx="7" fill="none" stroke="{INK}" stroke-width="1.8"/>')
    for k in range(3):
        out.append(num(gx + k * c + c / 2, gy - 7, k + 1, 9, anchor='middle'))
        out.append(num(gx - 9, gy + k * c + c / 2 + 3.5, k + 1, 9, anchor='middle'))
    out.append('</g>')
    out.append(dash('M100 64 C 106 56, 114 54, 120 56'))
    out.append(hand(170, 146, 'frame × frame', INK, 15))
    out.append(hand(168, 168, 'its temporal order', ORANGE, 15.5))
    return svg(''.join(out))


# ── 2. Semantic Richness or Geometric Reasoning: rotation is easy for familiar things only ─
GLYPH = 'M-8 10 V -10 L 8 -2 M -8 2 h 10'   # a simple made-up letter: a flag on a pole


def invariance():
    out = []
    rows = [(48, 'fam'), (122, 'unf')]
    for y, kind in rows:
        for i, (x, rot) in enumerate([(96, 0), (164, 90)]):
            out.append(card(x - 24, y - 24, 48, 48, sw=1.6))
            if kind == 'fam':
                out.append(f'<g transform="rotate({rot} {x} {y})">{fig("stand", x - 2, y + 18, ORANGE, .5)}</g>')
            else:
                out.append(f'<g transform="rotate({rot} {x} {y}) translate({x} {y})"><path d="{GLYPH}" fill="none" '
                           f'stroke="{INK}" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></g>')
        out.append(arrow(122, y, 138, y, INK, 2))
    out.append(check(212, 50, GREEN, 1.1))
    out.append(hand(212, 132, '?', CORAL, 34))
    out.append(fig('scratch', 34, 150, ORANGE, .95, mood='o'))
    out.append(hand(30, 66, 'same?', INK, 18))
    out.append(ground(10, 62, 151))
    return svg(''.join(out))


# ── 3. Generative Action Tell-Tales: real motion vs. a generated jumping jack gone wrong ──
def telltales():
    out = [ground(14, 226, 136)]
    out.append(fig('jack', 66, 134, GREEN, 1.15))
    out.append(fig('jack_bad', 172, 134, CORAL, 1.15, mood='flat'))
    out.append(f'<ellipse cx="190" cy="72" rx="21" ry="18" fill="none" stroke="{CORAL}" stroke-width="2" stroke-dasharray="1.5 5.5" stroke-linecap="round"/>')
    out.append(f'<ellipse cx="185" cy="118" rx="13" ry="15" fill="none" stroke="{CORAL}" stroke-width="2" stroke-dasharray="1.5 5.5" stroke-linecap="round"/>')
    out.append(hand(66, 162, 'real', GREEN, 20))
    out.append(hand(172, 162, 'generated', CORAL, 20))
    out.append(hand(222, 44, '?!', CORAL, 22))
    return svg(''.join(out))


# ── 4. MMA-Bench: the video shows a bell, the audio says woof ──────────────────────────────
def mma():
    out = [f'<rect x="14" y="16" width="96" height="70" rx="7" fill="{INK}"/>',
           f'<rect x="20" y="22" width="84" height="58" rx="4" fill="#fff"/>']
    # a bell
    out.append(f'<g fill="#fff" stroke="{INK}" stroke-width="2.4" stroke-linejoin="round" stroke-linecap="round">'
               f'<path d="M50 70 q 0 -6 4 -8 q 0 -20 8 -24 q 8 4 8 24 q 4 2 4 8 z" fill="{ORANGE}" fill-opacity=".85"/>'
               f'<circle cx="62" cy="73" r="3" fill="{INK}"/><path d="M62 38 v -5"/></g>')
    out.append(hand(62, 102, 'sees a bell', INK, 15))
    # a speaker going woof
    out.append(f'<g fill="none" stroke="{INK}" stroke-width="2.4" stroke-linejoin="round" stroke-linecap="round">'
               f'<path d="M24 128 h 8 l 10 -9 v 30 l -10 -9 h -8 z" fill="#fff"/>'
               f'<path d="M50 126 q 5 8 0 16"/><path d="M57 121 q 9 13 0 26"/></g>')
    out.append(hand(90, 140, 'woof!', CORAL, 22))
    out.append(fig('scratch', 186, 150, PURPLE, 1.0, mood='o', flip=True))
    out.append(ground(150, 226, 151))
    out.append(hand(186, 54, 'see ≠ hear', INK, 18))
    out.append(dash('M114 52 C 132 56, 146 74, 160 84'))
    out.append(dash('M120 128 C 136 124, 150 116, 162 108'))
    return svg(''.join(out))


# ── 5. GUIDE: diffusion latents separate domains no one labeled ─────────────────────────────
def guide():
    import random
    rnd = random.Random(3)
    out = []
    # the same tree drawn in three styles (domains): a photo, a sketch, a cartoon
    styles = [('photo', CORAL), ('sketch', BLUE), ('cartoon', GREEN)]
    for k, (style, c) in enumerate(styles):
        x, y = 10, 6 + k * 50
        out.append(card(x, y, 44, 32, stroke=c, sw=2.2))
        tx, ty = x + 22, y + 28
        if style == 'photo':
            out.append(f'<rect x="{x + 2}" y="{y + 23}" width="40" height="7" rx="2" fill="#d7ecd9"/>'
                       f'<path d="M{tx} {ty} v -10" stroke="#8a6b4e" stroke-width="3" stroke-linecap="round"/>'
                       f'<circle cx="{tx}" cy="{ty - 15}" r="7.5" fill="#7fbf8a"/>')
        elif style == 'sketch':
            out.append(f'<g fill="none" stroke="{INK}" stroke-width="1.3" stroke-linecap="round">'
                       f'<path d="M{tx - 1.5} {ty} v -9 M {tx + 1.5} {ty} v -9"/>'
                       f'<path d="M{tx - 8} {ty - 13} q -1 -9 8 -9 q 9 0 8 9 q -2 4 -8 4 q -6 0 -8 -4 z"/></g>')
        else:
            out.append(f'<path d="M{tx} {ty} v -10" stroke="{INK}" stroke-width="3.4" stroke-linecap="round"/>'
                       f'<circle cx="{tx}" cy="{ty - 15}" r="8" fill="{ORANGE}" stroke="{INK}" stroke-width="2"/>'
                       f'<circle cx="{tx - 2.6}" cy="{ty - 16.5}" r="1.1" fill="{INK}"/><circle cx="{tx + 2.6}" cy="{ty - 16.5}" r="1.1" fill="{INK}"/>')
        out.append(hand(x + 22, y + 45, style, c, 12))
        out.append(dash(f'M58 {y + 16} C 64 {y + 16}, 66 {90 + (y + 16 - 90) * .4}, 70 {90 + (y + 16 - 90) * .3}'))
    # a small diffusion model (bow-tie)
    out.append(f'<path d="M72 62 L 90 80 L 90 100 L 72 118 Z M 110 62 L 92 80 L 92 100 L 110 118 Z" fill="#dbe6f6" '
               f'stroke="{INK}" stroke-width="1.8" stroke-linejoin="round"/>')
    out.append(hand(91, 140, 'diffusion', INK, 14))
    out.append(arrow(114, 90, 130, 90))
    # latent space: faint axes, then one tidy cluster per domain (colour matches its card)
    out.append(f'<path d="M134 24 V 128 H 236" fill="none" stroke="{GREY}" stroke-width="1.6" stroke-linecap="round"/>'
               f'<path d="M130.5 29 L 134 23 L 137.5 29 M 231 124.5 L 237 128 L 231 131.5" fill="none" stroke="{GREY}" '
               f'stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>')
    def cluster(cx, cy, shape, col, rx=17, ry=13, n=16):
        import math
        g = [f'<ellipse cx="{cx}" cy="{cy}" rx="{rx + 5}" ry="{ry + 5}" fill="{col}" fill-opacity=".12" '
             f'stroke="{col}" stroke-width="1.2" stroke-dasharray="3 3"/>']
        golden = math.pi * (3 - math.sqrt(5))
        for i in range(n):  # sunflower layout: evenly spread, denser in the middle
            r = math.sqrt((i + .5) / n)
            t = i * golden
            x = cx + r * rx * math.cos(t) + rnd.uniform(-.8, .8)
            y = cy + r * ry * math.sin(t) + rnd.uniform(-.8, .8)
            if shape == 'o':
                g.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.5" fill="{col}"/>')
            elif shape == 's':
                g.append(f'<rect x="{x - 2.3:.1f}" y="{y - 2.3:.1f}" width="4.6" height="4.6" rx=".6" fill="{col}"/>')
            else:
                g.append(f'<path d="M{x:.1f} {y - 3:.1f} l 2.9 5.1 h -5.8 z" fill="{col}"/>')
        return ''.join(g)
    out += [cluster(162, 46, 'o', CORAL), cluster(210, 76, 's', BLUE), cluster(163, 104, 't', GREEN)]
    out.append(hand(182, 150, 'hidden domains', INK, 15))
    out.append(hand(182, 168, 'no labels needed', ORANGE, 13.5))
    return svg(''.join(out))


# ── 6. Revelio: a sparse autoencoder on diffusion features, one neuron = one concept ───────
def revelio():
    out = []
    # horizontal hourglass: encoder -> sparse code -> decoder
    out.append(f'<path d="M18 38 L 58 64 L 58 116 L 18 142 Z" fill="#dbe6f6" stroke="{INK}" stroke-width="1.8" stroke-linejoin="round"/>')
    out.append(f'<path d="M126 38 L 86 64 L 86 116 L 126 142 Z" fill="#dbe6f6" stroke="{INK}" stroke-width="1.8" stroke-linejoin="round"/>')
    lit = {1: ORANGE, 4: PURPLE}
    for k in range(6):
        y = 58 + k * 11
        out.append(f'<rect x="65" y="{y}" width="14" height="9" rx="2" fill="{lit.get(k, "#fff")}" stroke="{INK}" stroke-width="1.4"/>')
    out.append(hand(38, 160, 'encode', INK, 14))
    out.append(hand(106, 160, 'decode', INK, 14))
    out.append(hand(72, 26, 'sparse code', INK, 15))
    # the orange neuron fires for fluffy white dogs
    out.append(card(150, 22, 78, 64, sw=1.6))
    out.append(dog(184, 76, 1.05))
    out.append(dash('M80 70 C 104 60, 124 54, 146 54', ORANGE))
    # the purple neuron fires for stripes
    out.append(card(150, 100, 78, 52, sw=1.6))
    for k in range(5):
        out.append(f'<path d="M{158 + k * 14} 144 l 12 -36" stroke="{PURPLE}" stroke-width="4" stroke-linecap="round"/>')
    out.append(dash('M80 103 C 104 112, 124 122, 146 124', PURPLE))
    out.append(hand(178, 173, 'one neuron, one idea', INK, 12.5))
    return svg(''.join(out))


# ── 7. SCoPE: prompt details are added coarse to fine during generation ───────────────────
def scope():
    out = []
    xs = [10, 88, 166]
    labels = ['a park', '+ a tree', '+ a kid']
    for k, x in enumerate(xs):
        y = 44
        out.append(card(x, y, 64, 70, sw=1.6))
        out.append(f'<path d="M{x + 2} {y + 54} q 30 -6 60 0 v 14 h -60 z" fill="#d7ecd9" stroke="none"/>')
        out.append(f'<circle cx="{x + 50}" cy="{y + 14}" r="7" fill="{ORANGE}" opacity="{.35 if k == 0 else .9}"/>')
        if k >= 1:
            out.append(f'<path d="M{x + 20} {y + 56} v -16" stroke="#8a6b4e" stroke-width="3.4" stroke-linecap="round"/>'
                       f'<circle cx="{x + 20}" cy="{y + 32}" r="11" fill="#7fbf8a"/>')
        if k == 2:
            out.append(fig('walk', x + 44, y + 60, CORAL, .42))
            out.append(f'<path d="M{x + 30} {y + 18} q 3 -3 6 0 q 3 -3 6 0" fill="none" stroke="{INK}" stroke-width="1.6" stroke-linecap="round"/>')
        out.append(hand(x + 32, 34, labels[k], INK, 17))
        if k < 2:
            out.append(arrow(x + 66, y + 35, x + 86, y + 35, INK, 1.8))
    out.append(hand(120, 146, 'coarse → fine', ORANGE, 20))
    out.append(hand(120, 166, 'while it denoises', INK, 15))
    return svg(''.join(out))


# ── 8. Diversity vs. Recognizability ────────────────────────────────────────────────────────
def divrec():
    import random
    rnd = random.Random(7)
    out = []
    out.append(f'<rect x="120" y="14" width="106" height="66" rx="6" fill="#d7ecd9"/>')
    out.append(f'<path d="M34 16 V 146 H 230" fill="none" stroke="{INK}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>'
               f'<path d="M29 22 l 5 -7 l 5 7 M 223 141 l 7 5 l -7 5" fill="none" stroke="{INK}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>')
    out.append(hand(196, 170, 'diversity', INK, 18))
    out.append(hand(22, 82, 'recognizable', INK, 17, rot=-90))
    def box(x, y, spread, tight):
        g = [card(x, y, 42, 42, sw=1.5)]
        g.append(f'<path d="M{x + 6} {y + 30} L {x + 36} {y + 10} M {x + 10} {y + 8} L {x + 30} {y + 36}" stroke="{INK}" stroke-width="1.2" opacity=".55"/>')
        for _ in range(8):
            if tight:
                px, py = x + 21 + rnd.gauss(0, 1.6), y + 21 + rnd.gauss(0, 1.6)
            else:
                px, py = x + 21 + rnd.uniform(-spread, spread), y + 21 + rnd.uniform(-spread, spread)
            g.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="2.1" fill="{BLUE}"/>')
        g.append(f'<circle cx="{x + 21}" cy="{y + 21}" r="2.6" fill="{ORANGE}"/>')
        return ''.join(g)
    out.append(box(48, 26, 0, True))      # copies of the prototype
    out.append(box(152, 26, 9, False))    # the sweet spot
    out.append(box(152, 92, 19, False))   # too wild to recognise
    out.append(fig('stand', 210, 78, GREEN, .5))
    out.append(hand(70, 92, 'copies', INK, 15))
    out.append(hand(122, 136, 'too wild', INK, 15))
    return svg(''.join(out))


# ── 9. MAViC: which video is worth captioning? ──────────────────────────────────────────────
def mavic():
    out = []
    scenes = [('jack', None), ('walk', 'dog'), ('stand', None)]
    for k, (pose, extra) in enumerate(scenes):
        x, y = 14, 12 + k * 54
        hl = k == 1
        out.append(f'<rect x="{x}" y="{y}" width="74" height="46" rx="6" fill="{INK}"/>')
        out.append(f'<rect x="{x + 4}" y="{y + 4}" width="66" height="38" rx="3" fill="#fff"/>')
        out.append(fig(pose, x + (24 if extra else 37), y + 39, ORANGE if hl else GREY, .45))
        if extra:
            out.append(dog(x + 50, y + 39, .5))
            out.append(f'<path d="M{x + 30} {y + 22} q 6 4 13 9" stroke="{INK}" stroke-width="1.2" fill="none"/>')
        if hl:
            out.append(f'<rect x="{x - 4}" y="{y - 4}" width="82" height="54" rx="9" fill="none" stroke="{ORANGE}" stroke-width="2.6"/>')
    out.append(dash('M98 89 C 112 84, 118 76, 128 70', ORANGE))
    # caption bubble
    out.append(f'<path d="M134 34 h 86 q 8 0 8 8 v 40 q 0 8 -8 8 h -70 l -12 10 l 2 -10 h -6 q -8 0 -8 -8 v -40 q 0 -8 8 -8 z" '
               f'fill="#fff" stroke="{INK}" stroke-width="1.8" stroke-linejoin="round"/>')
    out.append(hand(177, 58, 'a man walks', INK, 16))
    out.append(hand(177, 76, 'his dog', INK, 16))
    out.append(hand(178, 132, 'caption', ORANGE, 19))
    out.append(hand(178, 152, 'this one!', ORANGE, 19))
    return svg(''.join(out))


# ── 10. Adaptive Methods for Aggregated DG: sort the mixed pile into pseudo-domains ────────
def adaptive():
    import random
    rnd = random.Random(11)
    out = []
    cols = [CORAL, BLUE, GREEN]
    # a mixed, unlabeled pile
    out.append(f'<path d="M12 138 q 0 -46 38 -46 q 38 0 38 46 z" fill="#fff" stroke="{INK}" stroke-width="1.8" stroke-linejoin="round"/>')
    for _ in range(16):
        x, y = 50 + rnd.uniform(-26, 26), 126 + rnd.uniform(-22, 8)
        if (x - 50) ** 2 / 30 ** 2 + (y - 138) ** 2 / 40 ** 2 < 1:
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.4" fill="{GREY}"/>')
    out.append(hand(50, 164, 'data', INK, 17))
    out.append(fig('carry', 110, 138, ORANGE, .95))
    out.append(f'<circle cx="133" cy="110" r="3.6" fill="{BLUE}"/>')
    out.append(ground(92, 136, 139))
    # three bins
    for k, c in enumerate(cols):
        x = 152 + k * 27
        out.append(f'<path d="M{x} 104 l 3 34 h 18 l 3 -34" fill="#fff" stroke="{INK}" stroke-width="1.8" stroke-linejoin="round"/>')
        for j in range(3):
            out.append(f'<circle cx="{x + 7 + (j % 2) * 9}" cy="{131 - (j // 2) * 8 - (j % 2) * 2}" r="3.4" fill="{c}"/>')
    out.append(dash('M134 104 C 146 86, 172 80, 192 92', INK))
    out.append(hand(184, 164, 'pseudo-domains', INK, 14))
    out.append(hand(150, 52, 'no domain labels', ORANGE, 17))
    return svg(''.join(out))


ART = {
    'regain': regain, 'invariance': invariance, 'telltales': telltales, 'mma': mma, 'guide': guide,
    'revelio': revelio, 'scope': scope, 'divrec': divrec, 'mavic': mavic, 'adaptive': adaptive,
}

PAGE = ('<!doctype html><html><head><meta charset="utf-8">'
        '<link href="https://fonts.googleapis.com/css2?family=Caveat:wght@500&family=DM+Sans:wght@600&display=block" rel="stylesheet">'
        '<style>html,body{margin:0;padding:0;overflow:hidden;background:' + PAPER + '}svg{display:block}</style>'
        '</head><body>{svg}</body></html>')


def render(key, markup, out_dir):
    with tempfile.TemporaryDirectory() as td:
        html = pathlib.Path(td) / f'{key}.html'
        html.write_text(PAGE.replace('{svg}', markup))
        png = out_dir / f'{key}.png'
        subprocess.run([CHROME, '--headless=new', '--disable-gpu', '--hide-scrollbars', '--force-device-scale-factor=4',
                        f'--window-size={W},{H}', '--virtual-time-budget=5000', f'--screenshot={png}', html.as_uri()],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


if __name__ == '__main__':
    keys = [a for a in sys.argv[1:] if not a.startswith('--')] or list(ART)
    out_dir = pathlib.Path(os.environ.get('PUB_ART_OUT', OUT))
    out_dir.mkdir(parents=True, exist_ok=True)
    for k in keys:
        markup = ART[k]()
        (out_dir / f'{k}.svg').write_text(markup) if '--keep-svg' in sys.argv else None
        render(k, markup, out_dir)
        print('wrote', out_dir / f'{k}.png')
