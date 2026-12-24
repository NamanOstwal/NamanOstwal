#!/usr/bin/env python3
"""Rebuilds every SVG in ../assets.

    pip install fonttools brotli uharfbuzz
    python tools/build_assets.py

All lettering is converted to vector outlines, because GitHub blocks web fonts
inside SVG images. To change wording or a rating, edit the values in the
"CONTENT" section at the bottom and run the script again.
"""
import json, math, random
from pathlib import Path
from xml.sax.saxutils import escape

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

HERE = Path(__file__).parent
OUT = HERE.parent / "assets"
ICONS = json.loads((HERE / "icons.json").read_text())

OBSIDIAN, SLATE = "#0D1117", "#161B22"
GOLD, EMBER, CYAN = "#E3B341", "#FF4E42", "#38BDF8"
TEXT, MUTED = "#E6EDF3", "#9DA7B3"
DARK = dict(gold=GOLD, ember=EMBER, cyan=CYAN, muted=MUTED)
LIGHT = dict(gold="#8A5A00", ember="#C2281D", cyan="#0369A1", muted="#57606A")


# ------------------------------------------------------------------ lettering
class Font:
    def __init__(self, file):
        tt = TTFont(HERE / "fonts" / file)
        tt.flavor = None
        tmp = HERE / f".{file}.ttf"
        tt.save(tmp)
        self.hb = hb.Font(hb.Face(hb.Blob(tmp.read_bytes())))
        tmp.unlink()
        self.glyphs, self.order = tt.getGlyphSet(), tt.getGlyphOrder()
        self.upm = tt["head"].unitsPerEm

    def shape(self, s, size, ls=0):
        buf = hb.Buffer()
        buf.add_str(s)
        buf.guess_segment_properties()
        hb.shape(self.hb, buf, {"kern": True, "liga": False})
        k, x, out = size / self.upm, 0, []
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            out.append((self.order[info.codepoint], x + pos.x_offset * k))
            x += pos.x_advance * k + ls
        return out, x - ls

    def width(self, s, size, ls=0):
        return self.shape(s, size, ls)[1]

    def outline(self, glyph, x, y, size):
        k = size / self.upm
        pen = SVGPathPen(self.glyphs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
        self.glyphs[glyph].draw(TransformPen(pen, (k, 0, 0, -k, x, y)))
        return pen.getCommands()


CINZEL = Font("cinzel-latin-700-normal.woff2")
CINZEL_X = Font("cinzel-latin-900-normal.woff2")
SANS = Font("alegreya-sans-latin-500-normal.woff2")
SANS_B = Font("alegreya-sans-latin-700-normal.woff2")
SANS_X = Font("alegreya-sans-latin-800-normal.woff2")


def T(x, y, s, size, font=SANS, fill=TEXT, anchor="start", ls=0, extra=""):
    run, w = font.shape(s, size, ls)
    x -= {"start": 0, "middle": w / 2, "end": w}[anchor]
    d = "".join(font.outline(g, x + gx, y, size) for g, gx in run)
    return f'<path fill="{fill}" d="{d}"{" " + extra if extra else ""}/>'


# -------------------------------------------------------------------- helpers
def doc(w, h, title, css, body, defs=""):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img">\n'
        f"<title>{escape(title)}</title>\n"
        f"<style>\n{css.strip()}\n@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}\n</style>\n"
        f"<defs>{defs}</defs>\n{body}\n</svg>\n"
    )


def save(name, svg):
    p = OUT / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(svg, encoding="utf-8")


def plate(w, h, c, i=1.0):
    """Rectangle with chamfered corners, like a forged plate."""
    return (f"M{c+i} {i}H{w-c-i}L{w-i} {c+i}V{h-c-i}L{w-c-i} {h-i}H{c+i}L{i} {h-c-i}V{c+i}Z")


def poly(pts, fill, extra=""):
    p = " ".join(f"{x:g},{y:g}" for x, y in pts)
    return f'<polygon points="{p}" fill="{fill}"{" " + extra if extra else ""}/>'


def diamond(x, y, r, fill, extra=""):
    return poly([(x, y - r), (x + r, y), (x, y + r), (x - r, y)], fill, extra)


def icon(key, x, y, size, color):
    i, k = ICONS[key], size / 24
    if i["t"] == "fill":
        return f'<path transform="translate({x:g} {y:g}) scale({k:g})" fill="{color}" d="{i["b"]}"/>'
    return (f'<g transform="translate({x:g} {y:g}) scale({k:g})" fill="none" stroke="{color}" '
            f'stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">{i["b"]}</g>')


EMBER_CSS = """
.e{opacity:0;animation:rise linear infinite}
@keyframes rise{0%{transform:translate(0,0);opacity:0}12%{opacity:.95}65%{opacity:.6}100%{transform:translate(var(--x),var(--y));opacity:0}}
"""


def embers(n, x0, x1, y, rise, seed, rmax=3.6):
    rnd, out = random.Random(seed), []
    for _ in range(n):
        x, r = rnd.uniform(x0, x1), rnd.uniform(1.3, rmax)
        dur = rnd.uniform(5, 10)
        col = rnd.choice([GOLD, GOLD, EMBER, EMBER, "#FF8A3D"])
        out.append(diamond(round(x, 1), y, round(r, 1), col,
                   f'class="e" style="--x:{rnd.uniform(-45, 45):.0f}px;--y:-{rnd.uniform(.6, 1)*rise:.0f}px;'
                   f'animation-duration:{dur:.1f}s;animation-delay:-{rnd.uniform(0, dur):.1f}s"'))
    return "".join(out)


# --------------------------------------------------------------- dragon crest
def crest():
    """Original geometric dragon: faceted wings, horned head, a blade for a body."""
    wrist, sh = (98, -112), (20, -18)
    tips = [(246, -128), (252, -34), (206, 46), (132, 88), (22, 62)]
    notch = [(204, -66), (186, 0), (134, 38), (76, 52)]
    tone = ["#3A2A12", "#4A2A14", "#5A2616", "#4A1C16"]
    wing = ""
    for i in range(4):
        wing += poly([wrist if i < 3 else sh, tips[i], notch[i], tips[i + 1]], tone[i],
                     'stroke="#E3B341" stroke-width="1.6" stroke-linejoin="round"')
        if i < 3:
            wing += poly([wrist, notch[i], tips[i + 1]], "#E3B341", 'opacity=".10"')
    wing = (poly([wrist, tips[3], sh], "#3B1814") + wing)
    # arm and finger bones
    wing += poly([(14, -26), (92, -122), (104, -110), (24, -6)], GOLD)
    wing += poly([(24, -6), (104, -110), (98, -112), (18, -18)], "#9C7420")
    for t in tips[:4]:
        dx, dy = t[0] - wrist[0], t[1] - wrist[1]
        n = math.hypot(dx, dy)
        px, py = -dy / n * 3.4, dx / n * 3.4
        wing += poly([(wrist[0] + px, wrist[1] + py), t, (wrist[0] - px, wrist[1] - py)], GOLD)
    wing += poly([(90, -118), (92, -154), (108, -114)], EMBER)
    horn = (poly([(8, -92), (24, -84), (50, -118), (46, -152), (34, -120)], GOLD)
            + poly([(24, -84), (50, -118), (46, -152), (38, -118)], "#9C7420")
            + poly([(22, -78), (50, -86), (28, -66)], "#9C7420"))
    half_head = (poly([(0, -100), (14, -92), (26, -72), (0, -62)], "#F0CB6B")
                 + poly([(26, -72), (18, -48), (0, -62)], "#C4932B")
                 + poly([(0, -62), (18, -48), (11, -24), (0, -16)], "#8F6A1E"))
    half_body = (poly([(0, -20), (20, -32), (32, -12), (24, 26), (0, 40)], "#5C2018")
                 + poly([(20, -32), (32, -12), (24, 26), (14, 4)], "#7E2A1E")
                 + poly([(0, 34), (15, 26), (11, 120), (0, 190)], "#C9D3DE")
                 + poly([(15, 26), (11, 120), (0, 190), (7, 110)], "#7C8896")
                 + poly([(0, 28), (40, 18), (48, 30), (36, 38), (0, 44)], GOLD)
                 + poly([(0, 36), (42, 25), (36, 38), (0, 44)], "#9C7420"))
    eye = poly([(6, -66), (19, -73), (16, -64)], CYAN, 'class="eye"')
    m = lambda s: s + f'<g transform="scale(-1 1)">{s}</g>'
    return (f'<g class="wr">{wing}</g><g transform="scale(-1 1)"><g class="wr">{wing}</g></g>'
            + m(horn) + m(half_body)
            + diamond(0, 0, 13, EMBER, 'class="core"') + diamond(0, 0, 6, "#FFD9A0")
            + m(half_head) + m(eye))


CREST_CSS = """
.wr{transform-origin:20px -18px;animation:beat 6s ease-in-out infinite}
@keyframes beat{0%,100%{transform:rotate(0)}50%{transform:rotate(5deg)}}
.eye{animation:eye 6s ease-in-out infinite}
@keyframes eye{0%,44%,52%,100%{opacity:1}48%{opacity:.15}}
.core{transform-origin:0 0;animation:core 3s ease-in-out infinite}
@keyframes core{0%,100%{transform:scale(1);opacity:.85}50%{transform:scale(1.35);opacity:1}}
"""


# ----------------------------------------------------------------------- hero
def hero(name, role, focus, lines):
    W, H, LOOP = 1280, 420, 15.0
    slot, dt = LOOP / len(lines), 0.045
    X, Y, S = 72, 318, 31
    glyphs, caret, stops = "", [], []
    for n, line in enumerate(lines):
        run, w = SANS_B.shape(line, S)
        glyphs += f'<g class="ln{"" if n == 0 else " z"}" style="animation-delay:{n * slot - LOOP:.2f}s">'
        for i, (g, gx) in enumerate(run):
            d = SANS_B.outline(g, X + gx, Y, S)
            if d:
                delay = n * slot + i * dt - LOOP
                glyphs += f'<path class="t" style="animation-delay:{delay:.2f}s" d="{d}"/>'
            nxt = run[i + 1][1] if i + 1 < len(run) else w
            stops.append((n * slot + i * dt, nxt + 2))
        glyphs += '</g>'
        stops.append((n * slot + len(run) * dt, w + 6))
    hold = (slot - 0.35) / LOOP * 100
    caret_kf = "".join(f"{t / LOOP * 100:.2f}%{{transform:translateX({x:.0f}px)}}" for t, x in stops)
    first_w = SANS_B.width(lines[0], S) + 7
    css = EMBER_CSS + CREST_CSS + f"""
.t{{fill:{TEXT};animation:type {LOOP}s linear infinite}}
.z{{opacity:0}}
@keyframes type{{0%,45%{{opacity:1}}45.01%,100%{{opacity:0}}}}
.ln{{animation:ln {LOOP}s linear infinite}}
@keyframes ln{{0%,{hold:.2f}%{{opacity:1}}{hold + .01:.2f}%,100%{{opacity:0}}}}
.caret{{transform:translateX({first_w:.0f}px);animation:caret {LOOP}s step-end infinite}}
@keyframes caret{{{caret_kf}100%{{transform:translateX(0)}}}}
.blink{{animation:blink 1s step-end infinite}}
@keyframes blink{{50%{{opacity:.2}}}}
.sheen{{animation:sheen 9s ease-in-out infinite}}
@keyframes sheen{{0%,35%{{transform:translateX(-420px)}}75%,100%{{transform:translateX(1000px)}}}}
.glow{{animation:glow 5s ease-in-out infinite}}
@keyframes glow{{0%,100%{{opacity:.65}}50%{{opacity:1}}}}
.vein{{stroke-dasharray:90 230;animation:vein 8s linear infinite}}
@keyframes vein{{to{{stroke-dashoffset:-1280}}}}
.float{{animation:float 6s ease-in-out infinite}}
@keyframes float{{50%{{transform:translateY(-6px)}}}}
"""
    scale = '<path d="M0 0L22 12L44 0M22 12V36M0 0V24L22 36L44 24V0" fill="none" stroke="#E3B341" stroke-width="1"/>'
    size = 88
    while CINZEL_X.width(name, size, 2) > 618:
        size -= 1
    name_run, nw = CINZEL_X.shape(name, size, 2)
    name_d = "".join(CINZEL_X.outline(g, 68 + gx, 172, size) for g, gx in name_run)
    defs = (
        f'<clipPath id="p"><path d="{plate(W, H, 26)}"/></clipPath>'
        f'<clipPath id="n"><path d="{name_d}"/></clipPath>'
        '<linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FBE3A0"/>'
        '<stop offset=".5" stop-color="#E3B341"/><stop offset="1" stop-color="#A8741A"/></linearGradient>'
        '<linearGradient id="s" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
        '<stop offset=".5" stop-color="#fff" stop-opacity=".85"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
        '<radialGradient id="h"><stop offset="0" stop-color="#FF4E42" stop-opacity=".42"/>'
        '<stop offset=".5" stop-color="#E3802F" stop-opacity=".13"/><stop offset="1" stop-color="#E3802F" stop-opacity="0"/></radialGradient>'
        f'<pattern id="sc" width="44" height="48" patternUnits="userSpaceOnUse">{scale}<g transform="translate(22 24)">{scale}</g><g transform="translate(-22 24)">{scale}</g></pattern>'
        '<radialGradient id="mk" cx="990" cy="215" r="420" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#fff" stop-opacity=".16"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>'
        '<mask id="m"><rect width="1280" height="420" fill="url(#mk)"/></mask>'
    )
    body = (
        f'<g clip-path="url(#p)"><rect width="{W}" height="{H}" fill="{OBSIDIAN}"/>'
        f'<rect width="{W}" height="{H}" fill="url(#sc)" mask="url(#m)"/>'
        f'<ellipse class="glow" cx="990" cy="225" rx="400" ry="250" fill="url(#h)"/>'
        f'<ellipse cx="990" cy="440" rx="620" ry="110" fill="url(#h)"/>'
        f'<g transform="translate(1000 204) scale(1.04)"><g class="float">{crest()}</g></g>'
        f'{embers(30, 640, 1250, 424, 400, 7, 5)}{embers(7, 60, 620, 424, 150, 3, 2.6)}'
        f'<path fill="url(#g)" d="{name_d}"/>'
        f'<g clip-path="url(#n)"><rect class="sheen" x="0" y="80" width="220" height="110" fill="url(#s)"/></g>'
        + T(72, 78, "ADVENTURER'S CODEX", 21, SANS_X, EMBER, ls=5)
        + T(72, 226, role, 35, CINZEL, TEXT, ls=1)
        + T(72, 264, focus, 26, SANS, MUTED)
        + f'<g>{glyphs}</g><g class="caret"><rect class="blink" x="{X}" y="{Y - 25}" width="4" height="31" fill="{EMBER}"/></g>'
        f'<path d="M72 358H470" stroke="#E3B341" stroke-opacity=".35" stroke-width="1.5"/>{diamond(72, 358, 5, GOLD)}{diamond(470, 358, 5, GOLD)}'
        f"</g>"
        f'<path d="{plate(W, H, 26, 1.5)}" fill="none" stroke="#E3B341" stroke-opacity=".45" stroke-width="2"/>'
        f'<path class="vein" d="M27 418.5H1253" fill="none" stroke="#FF4E42" stroke-width="3" stroke-linecap="round"/>'
    )
    return doc(W, H, f"{name.title()}, {role}. {focus}. " + ". ".join(lines), css, body, defs)


# ------------------------------------------------------------------- headings
def heading(title, sub, pal):
    W, H = 900, 88
    tw = CINZEL.width(title, 38, 3)
    a, b = W / 2 - tw / 2 - 30, W / 2 + tw / 2 + 30
    css = """
.r{stroke-dasharray:46 400;animation:r 5s linear infinite}
@keyframes r{from{stroke-dashoffset:46}to{stroke-dashoffset:-400}}
.d{animation:d 2.5s ease-in-out infinite}
@keyframes d{0%,100%{opacity:.55}50%{opacity:1}}
"""
    defs = (f'<linearGradient id="l" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="{a:.0f}" y2="0"><stop offset="0" stop-color="{pal["gold"]}" stop-opacity="0"/><stop offset="1" stop-color="{pal["gold"]}" stop-opacity=".8"/></linearGradient>'
            f'<linearGradient id="k" gradientUnits="userSpaceOnUse" x1="{b:.0f}" y1="0" x2="{W}" y2="0"><stop offset="0" stop-color="{pal["gold"]}" stop-opacity=".8"/><stop offset="1" stop-color="{pal["gold"]}" stop-opacity="0"/></linearGradient>'
            f'<linearGradient id="m" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="{a:.0f}" y2="0"><stop offset="0" stop-color="{pal["ember"]}" stop-opacity="0"/><stop offset=".6" stop-color="{pal["ember"]}"/></linearGradient>'
            f'<linearGradient id="n" gradientUnits="userSpaceOnUse" x1="{b:.0f}" y1="0" x2="{W}" y2="0"><stop offset=".4" stop-color="{pal["ember"]}"/><stop offset="1" stop-color="{pal["ember"]}" stop-opacity="0"/></linearGradient>')
    body = (T(W / 2, 46, title, 38, CINZEL, pal["gold"], "middle", 3)
            + T(W / 2, 76, sub, 20, SANS_B, pal["muted"], "middle", 1)
            + f'<path d="M0 34L{a:.0f} 34.01" stroke="url(#l)" stroke-width="2"/><path d="M{b:.0f} 34.01L{W} 34" stroke="url(#k)" stroke-width="2"/>'
            f'<path class="r" d="M{a:.0f} 34.01L0 34" fill="none" stroke="url(#m)" stroke-width="3" stroke-linecap="round"/>'
            f'<path class="r" d="M{b:.0f} 34.01L{W} 34" fill="none" stroke="url(#n)" stroke-width="3" stroke-linecap="round"/>'
            + diamond(round(a), 34, 7, pal["ember"], 'class="d"') + diamond(round(b), 34, 7, pal["ember"], 'class="d"'))
    return doc(W, H, f"{title.title()}: {sub}", css, body, defs)


def divider(pal):
    W, H = 900, 40
    css = """
.r{stroke-dasharray:70 800;animation:r 6s linear infinite}
@keyframes r{from{stroke-dashoffset:70}to{stroke-dashoffset:-800}}
.d{transform-origin:450px 20px;animation:d 3s ease-in-out infinite}
@keyframes d{0%,100%{transform:scale(1)}50%{transform:scale(1.25)}}
"""
    defs = "".join(f'<linearGradient id="{i}" gradientUnits="userSpaceOnUse" x1="{x1}" y1="0" x2="{x2}" y2="0"><stop offset="0" stop-color="{pal["gold"]}" stop-opacity="0"/><stop offset="1" stop-color="{pal["gold"]}"/></linearGradient>' for i, x1, x2 in (("a", 60, 410), ("b", 840, 490)))
    body = (f'<path d="M60 20L410 20.01" stroke="url(#a)" stroke-width="2"/><path d="M490 20.01L840 20" stroke="url(#b)" stroke-width="2"/>'
            f'<path class="r" d="M424 20H60" fill="none" stroke="{pal["ember"]}" stroke-width="2.5" stroke-linecap="round"/>'
            f'<path class="r" d="M476 20H840" fill="none" stroke="{pal["ember"]}" stroke-width="2.5" stroke-linecap="round"/>'
            + poly([(414, 20), (432, 10), (438, 20), (432, 30)], pal["gold"]) + poly([(486, 20), (468, 10), (462, 20), (468, 30)], pal["gold"])
            + diamond(450, 20, 9, pal["ember"], 'class="d"'))
    return doc(W, H, "Divider", css, body, defs)


# --------------------------------------------------------------------- badges
def badge(label, ic, accent=GOLD, H=36, pulse=False):
    size = H * 0.45
    tw = SANS_X.width(label.upper(), size, 1.1)
    ix = H * 1.12
    W = round(ix + tw + H * 0.75)
    css = f".u{{animation:u 3s ease-in-out infinite}}@keyframes u{{0%,100%{{opacity:.35}}50%{{opacity:1}}}}" if pulse else ""
    c = H * 0.2
    body = (f'<path d="{plate(W, H, c, .75)}" fill="{SLATE}"/>'
            f'<path d="M{c + .75} .75H{ix}V{H - .75}H{c + .75}L.75 {H - c - .75:g}V{c + .75}Z" fill="{accent}" fill-opacity=".16"/>'
            f'<path d="{plate(W, H, c, .75)}" fill="none" stroke="{accent}" stroke-opacity="{.8 if pulse else .55}" stroke-width="1.5"/>'
            + (f'<path class="u" d="M{ix} {H - 1.2}H{W - c - 1}" stroke="{accent}" stroke-width="2.4"/>' if pulse else "")
            + icon(ic, ix * .53 - H * .25, H * .25, H * .5, accent)
            + T(ix + H * .32, H / 2 + size * .33, label.upper(), size, SANS_X, TEXT, ls=1.1))
    return doc(W, H, label, css, body)


def rank(platform, rating, title, ic, accent):
    W, H = 420, 176
    css = f"""
.s{{animation:s 7s ease-in-out infinite}}
@keyframes s{{0%,45%{{transform:translateX(-160px)}}85%,100%{{transform:translateX(560px)}}}}
.u{{animation:u 3.5s ease-in-out infinite}}
@keyframes u{{0%,100%{{opacity:.4}}50%{{opacity:1}}}}
"""
    defs = (f'<clipPath id="p"><path d="{plate(W, H, 18, 2)}"/></clipPath>'
            f'<linearGradient id="g"><stop offset="0" stop-color="{accent}" stop-opacity="0"/><stop offset=".5" stop-color="{accent}" stop-opacity=".22"/><stop offset="1" stop-color="{accent}" stop-opacity="0"/></linearGradient>')
    body = (f'<path d="{plate(W, H, 18, 1.5)}" fill="{OBSIDIAN}"/>'
            f'<g clip-path="url(#p)"><path class="s" d="M40 0H150L110 {H}H0Z" fill="url(#g)"/></g>'
            f'<path d="{plate(W, H, 18, 1.5)}" fill="none" stroke="{accent}" stroke-opacity=".6" stroke-width="2"/>'
            + icon(ic, 28, 26, 28, accent) + T(68, 48, platform, 25, SANS_B, TEXT)
            + T(W - 28, 47, "MAX RATING", 17, SANS_X, MUTED, "end", 1.5)
            + T(28, 116, rating, 62, CINZEL_X, accent)
            + T(28, 150, title, 25, SANS_B, TEXT, ls=.3)
            + f'<path class="u" d="M260 {H - 1.5}H{W - 20}" stroke="{accent}" stroke-width="3"/>'
            + "".join(diamond(W - 36 - i * 20, 142, 6, accent, f'class="u" style="animation-delay:-{i * .5}s"') for i in range(3)))
    return doc(W, H, f"{platform}: {title}, max rating {rating}", css, body, defs)


# ---------------------------------------------------------------- skills forge
def forge(left, right):
    W, H, cx = 1280, 230, 640
    css = """
.ham{transform-origin:812px 128px;animation:ham 2.4s cubic-bezier(.6,0,.9,.6) infinite}
@keyframes ham{0%,100%{transform:rotate(34deg)}42%{transform:rotate(38deg)}55%,60%{transform:rotate(0)}}
.sp{opacity:0;animation:sp 2.4s ease-out infinite}
@keyframes sp{0%,55%{transform:translate(0,0);opacity:0}57%{opacity:1}85%,100%{transform:translate(var(--x),var(--y));opacity:0}}
.hot{animation:hot 2.4s ease-out infinite}
@keyframes hot{0%,54%{opacity:.55}57%{opacity:1}100%{opacity:.55}}
.flow{stroke-dasharray:60 180;animation:flow 6s linear infinite}
@keyframes flow{to{stroke-dashoffset:-480}}
"""
    rnd = random.Random(5)
    sparks = ""
    for _ in range(18):
        a = rnd.uniform(math.pi * 1.04, math.pi * 1.96)
        d = rnd.uniform(60, 150)
        sparks += diamond(cx, 116, round(rnd.uniform(2, 4), 1), rnd.choice([GOLD, EMBER, "#FFD9A0"]),
                          f'class="sp" style="--x:{math.cos(a) * d * 1.25:.0f}px;--y:{math.sin(a) * d * .75:.0f}px"')
    anvil = (poly([(500, 134), (560, 126), (742, 126), (742, 150), (690, 160), (590, 160), (540, 152)], "#39424E")
             + poly([(500, 134), (560, 126), (742, 126), (742, 132), (556, 134)], "#6B7683")
             + poly([(590, 160), (690, 160), (672, 188), (608, 188)], "#2A313B")
             + poly([(608, 188), (672, 188), (712, 212), (568, 212)], "#39424E")
             + poly([(568, 212), (712, 212), (712, 220), (568, 220)], "#6B7683"))
    blade = (poly([(520, 119), (548, 111), (716, 111), (716, 125), (548, 125)], "#FF8A3D", 'class="hot"')
             + poly([(520, 119), (548, 111), (716, 111), (716, 117)], "#FFE1A8", 'class="hot"')
             + poly([(716, 104), (724, 104), (724, 132), (716, 132)], GOLD)
             + poly([(724, 114), (764, 114), (764, 122), (724, 122)], "#5A2616"))
    hammer = ('<g class="ham">' + poly([(660, 88), (816, 118), (814, 128), (658, 98)], "#7A4A22")
              + poly([(618, 62), (668, 72), (658, 118), (612, 110)], "#8D98A5") + poly([(618, 62), (668, 72), (666, 82), (617, 72)], "#C9D3DE") + "</g>")
    defs = (f'<clipPath id="p"><path d="{plate(W, H, 22, 1)}"/></clipPath>'
            '<radialGradient id="h"><stop offset="0" stop-color="#FF4E42" stop-opacity=".5"/><stop offset="1" stop-color="#FF4E42" stop-opacity="0"/></radialGradient>')

    def side(x, anchor, col, head, line):
        return T(x, 96, head, 21, SANS_X, col, anchor, 3) + T(x, 140, line, 34, CINZEL, TEXT, anchor)
    body = (f'<path d="{plate(W, H, 22, 1.5)}" fill="{OBSIDIAN}"/><g clip-path="url(#p)">'
            f'<ellipse class="hot" cx="{cx}" cy="130" rx="270" ry="120" fill="url(#h)"/>'
            f'<path class="flow" d="M0 212H560" stroke="{EMBER}" stroke-width="3" fill="none"/><path class="flow" d="M{W} 212H720" stroke="{EMBER}" stroke-width="3" fill="none"/>'
            f'<path d="M0 212H560M720 212H{W}" stroke="{GOLD}" stroke-opacity=".25" stroke-width="1.5"/>'
            f"{anvil}{blade}{hammer}{sparks}</g>"
            + side(56, "start", GOLD, *left) + side(W - 56, "end", CYAN, *right)
            + f'<path d="{plate(W, H, 22, 1.5)}" fill="none" stroke="{GOLD}" stroke-opacity=".45" stroke-width="2"/>')
    return doc(W, H, f"The forge. {left[0].title()}: {left[1]}. {right[0].title()}: {right[1]}", css, body, defs)


# ------------------------------------------------------------ artifact headers
def artifact(tag, title, sub, metric, note, accent, sigil, css):
    W, H = 640, 236
    base = """
.u{animation:u 4s ease-in-out infinite}
@keyframes u{0%,100%{opacity:.35}50%{opacity:1}}
"""
    defs = (f'<radialGradient id="h"><stop offset="0" stop-color="{accent}" stop-opacity=".28"/><stop offset="1" stop-color="{accent}" stop-opacity="0"/></radialGradient>'
            f'<clipPath id="p"><path d="{plate(W, H, 20, 2)}"/></clipPath>')
    size = 38
    while CINZEL.width(title, size) > 365:
        size -= .5
    body = (f'<path d="{plate(W, H, 20, 1.5)}" fill="{OBSIDIAN}"/><g clip-path="url(#p)"><circle cx="530" cy="116" r="170" fill="url(#h)"/></g>'
            f'<g transform="translate(530 116)">{sigil}</g>'
            + T(32, 50, tag, 19, SANS_X, accent, ls=2)
            + T(32, 98, title, size, CINZEL, TEXT) + T(32, 131, sub, 23, SANS, MUTED)
            + T(32, 192, metric, 36, CINZEL_X, GOLD) + T(32, 217, note, 20, SANS_B, MUTED)
            + f'<path d="{plate(W, H, 20, 1.5)}" fill="none" stroke="{accent}" stroke-opacity=".55" stroke-width="2"/>'
            f'<path class="u" d="M{W - 1.5} 60V176" stroke="{accent}" stroke-width="3"/>')
    return doc(W, H, f"{title}. {sub}. {metric} {note}", base + css, body, defs)


def sigil_eye():
    bars = "".join(f'<rect class="b" x="{-62 + i * 14}" y="52" width="7" height="30" fill="{CYAN}" style="animation-delay:-{(i * .37) % 1.6:.2f}s"/>' for i in range(9))
    return (f'<path d="M-82 -14L-34 -56H34L82 -14L34 28H-34Z" fill="{SLATE}" stroke="{CYAN}" stroke-width="3" stroke-linejoin="round"/>'
            f'<circle cy="-14" r="31" fill="none" stroke="{GOLD}" stroke-width="3"/>'
            + poly([(0, -42), (11, -14), (0, 14), (-11, -14)], EMBER)
            + f'<g class="scan"><path d="M0 -72V44" stroke="{CYAN}" stroke-width="3"/><path d="M0 -72V44" stroke="{CYAN}" stroke-opacity=".25" stroke-width="13"/></g>{bars}',
            """
.scan{animation:scan 4.5s ease-in-out infinite}
@keyframes scan{0%,100%{transform:translateX(-78px)}50%{transform:translateX(78px)}}
.b{transform-origin:0 67px;animation:b 1.6s ease-in-out infinite}
@keyframes b{0%,100%{transform:scaleY(.25)}50%{transform:scaleY(1)}}
""")


def sigil_knight():
    sq = "".join(f'<rect class="q" x="{-80 + c * 40}" y="{-80 + r * 40}" width="40" height="40" fill="{GOLD}" style="animation-delay:-{((r * 3 + c * 5) % 8) * .6:.1f}s"/>'
                 for r in range(4) for c in range(4) if (r + c) % 2)
    k = lambda pts, f: poly([(round((x - 50) * 1.42, 1), round((y - 54) * 1.42, 1)) for x, y in pts], f)
    horse = (k([(41, 18), (36, 3), (52, 13)], EMBER) + k([(52, 13), (56, 0), (62, 16)], "#9C2A22")
             + k([(41, 18), (52, 13), (62, 16), (76, 30), (84, 52), (86, 86), (62, 86), (64, 56), (56, 38)], "#8F6A1E")
             + k([(41, 18), (56, 38), (64, 56), (62, 86), (34, 86), (38, 70), (52, 58), (54, 48), (44, 50)], GOLD)
             + k([(41, 18), (30, 30), (12, 50), (14, 60), (24, 64), (44, 50), (56, 38)], "#F0CB6B")
             + k([(12, 50), (14, 60), (24, 64), (30, 56), (22, 48)], "#C4932B")
             + k([(28, 88), (90, 88), (94, 100), (24, 100)], GOLD) + k([(24, 100), (94, 100), (94, 104), (24, 104)], "#8F6A1E"))
    eye = f'<circle class="u" cx="-16" cy="-26" r="4.5" fill="{EMBER}"/>'
    return (sq + horse + eye, """
.q{opacity:.08;animation:q 4.8s ease-in-out infinite}
@keyframes q{0%,60%,100%{opacity:.07}30%{opacity:.3}}
""")


def sigil_nodes():
    pts = [(math.cos(math.radians(a)) * 74, math.sin(math.radians(a)) * 74) for a in range(-90, 270, 60)]
    out = "".join(f'<path d="M0 0L{x:.1f} {y:.1f}" stroke="{GOLD}" stroke-opacity=".3" stroke-width="2.5"/>'
                  f'<path class="pk" d="M0 0L{x:.1f} {y:.1f}" stroke="{EMBER}" stroke-width="4" stroke-linecap="round" style="animation-delay:-{i * .5}s"/>' for i, (x, y) in enumerate(pts))
    out += f'<g class="ring"><path d="M0 -92A92 92 0 0 1 79.7 46M79.7 46" fill="none" stroke="{EMBER}" stroke-width="3" stroke-linecap="round"/><path d="M0 92A92 92 0 0 1 -79.7 -46" fill="none" stroke="{EMBER}" stroke-width="3" stroke-linecap="round"/></g>'
    out += "".join(diamond(round(x, 1), round(y, 1), 12, SLATE, f'stroke="{GOLD}" stroke-width="3"') for x, y in pts)
    hexa = [(math.cos(math.radians(a)) * 30, math.sin(math.radians(a)) * 30) for a in range(-90, 270, 60)]
    out += poly([(round(x, 1), round(y, 1)) for x, y in hexa], SLATE, f'stroke="{EMBER}" stroke-width="3.5"') + diamond(0, 0, 11, GOLD, 'class="u"')
    return out, """
.pk{stroke-dasharray:12 100;animation:pk 3s linear infinite}
@keyframes pk{from{stroke-dashoffset:12}to{stroke-dashoffset:-74}}
.ring{transform-origin:0 0;animation:ring 14s linear infinite}
@keyframes ring{to{transform:rotate(360deg)}}
"""


def sigil_bridge():
    def bubble(x, y, col, flip):
        s = -1 if flip else 1
        pts = [(-44, -26), (36, -26), (44, -18), (44, 18), (36, 26), (-14, 26), (-32, 44), (-30, 26), (-44, 26)]
        lines = "".join(f'<path d="M{-28 * s if s > 0 else -28} {ly}H{(-28 + w)}" stroke="{col}" stroke-width="5" stroke-linecap="round"/>' for ly, w in ((-9, 54), (8, 34)))
        return f'<g transform="translate({x} {y})">' + poly([(px * s, py) for px, py in pts], SLATE, f'stroke="{col}" stroke-width="3" stroke-linejoin="round"') + lines + "</g>"
    out = (f'<path d="M-28 -18V52H28" fill="none" stroke="{GOLD}" stroke-opacity=".35" stroke-width="3"/>'
           f'<path class="w" d="M-28 -18V52H34" fill="none" stroke="{EMBER}" stroke-width="4" stroke-linecap="round"/>'
           f'<path d="M30 10V-52H-10" fill="none" stroke="{GOLD}" stroke-opacity=".35" stroke-width="3"/>'
           f'<path class="w" d="M30 10V-52H-10" fill="none" stroke="{CYAN}" stroke-width="4" stroke-linecap="round" style="animation-delay:-1.5s"/>')
    return out + bubble(-34, -46, GOLD, False) + bubble(34, 40, CYAN, True), """
.w{stroke-dasharray:16 130;animation:w 3s linear infinite}
@keyframes w{from{stroke-dashoffset:16}to{stroke-dashoffset:-130}}
"""


# --------------------------------------------------------------------- footer
def footer(motto, sub):
    W, H = 1280, 200

    def wave(y, amp, n):
        L = W / n
        d = f"M0 {y}"
        for i in range(2 * n):
            x = i * L
            d += f"C{x + L * .25:.0f} {y - amp} {x + L * .25:.0f} {y - amp} {x + L * .5:.0f} {y}S{x + L * .75:.0f} {y + amp} {x + L:.0f} {y}"
        return d + f"V{H}H0Z"
    css = EMBER_CSS + """
.a{animation:w 16s linear infinite}.b{animation:w 11s linear infinite reverse}.c{animation:w 23s linear infinite}
@keyframes w{to{transform:translateX(-1280px)}}
""" + CREST_CSS
    defs = (f'<clipPath id="p"><path d="{plate(W, H, 22, 1)}"/></clipPath>'
            '<linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FF4E42" stop-opacity=".55"/><stop offset="1" stop-color="#5A1612" stop-opacity=".7"/></linearGradient>'
            '<linearGradient id="h" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#E3B341" stop-opacity=".45"/><stop offset="1" stop-color="#7A3A12" stop-opacity=".5"/></linearGradient>')
    body = (f'<path d="{plate(W, H, 22, 1)}" fill="{OBSIDIAN}"/><g clip-path="url(#p)">'
            f'<path class="c" d="{wave(150, 24, 2)}" fill="url(#g)" opacity=".5"/>'
            f'<path class="b" d="{wave(164, 20, 3)}" fill="url(#h)" opacity=".7"/>'
            f'<path class="a" d="{wave(178, 14, 4)}" fill="url(#g)"/>{embers(20, 30, 1250, 196, 170, 11, 3.2)}</g>'
            f'<g transform="translate(640 34) scale(.17)">{crest()}</g>'
            + T(640, 104, motto, 34, CINZEL, GOLD, "middle", 1)
            + T(640, 136, sub, 22, SANS_B, MUTED, "middle", .5)
            + f'<path d="{plate(W, H, 22, 1.5)}" fill="none" stroke="{GOLD}" stroke-opacity=".4" stroke-width="2"/>')
    return doc(W, H, f"{motto} {sub}", css, body, defs)


# ==================================================================== CONTENT
save("hero-banner.svg", hero(
    "NAMAN OSTWAL", "Software Engineer", "Backend, distributed systems and competitive programming",
    ["Two internships at Uber: Payments, Communications",
     "Codeforces Candidate Master, max rating 1941",
     "ACM ICPC Asia West Regionalist 2024"]))

for slug, title, sub in [
    ("codex", "THE ADVENTURER'S CODEX", "About me"),
    ("arsenal", "ARCANE ARSENAL", "Tech stack"),
    ("artifacts", "FORGED ARTIFACTS", "Featured work"),
    ("chronicle", "GUILD CHRONICLE", "Experience and achievements"),
    ("telemetry", "LIVE TELEMETRY", "GitHub activity"),
]:
    save(f"headings/{slug}-dark.svg", heading(title, sub, DARK))
    save(f"headings/{slug}-light.svg", heading(title, sub, LIGHT))
save("divider.svg", divider(DARK))
save("divider-light.svg", divider(LIGHT))

for slug, label, ic in [("codex", "Codex", "codex"), ("arsenal", "Arsenal", "arsenal"), ("artifacts", "Artifacts", "artifacts"),
                        ("chronicle", "Chronicle", "chronicle"), ("telemetry", "Telemetry", "telemetry")]:
    save(f"nav/{slug}.svg", badge(label, ic, GOLD, 34))
for slug, label, ic, col in [("linkedin", "LinkedIn", "linkedin", CYAN), ("email", "Email", "mail", EMBER), ("github", "GitHub", "github", GOLD),
                             ("alphaone", "Play AlphaOne", "globe", GOLD), ("portfolio", "Portfolio", "globe", CYAN)]:
    save(f"nav/{slug}.svg", badge(label, ic, col, 42, pulse=True))

for slug, label, ic, col in [
    # Primary Runes: languages
    ("cpp", "C++", "cpp", GOLD), ("go", "Go", "go", GOLD), ("python", "Python", "python", GOLD), ("java", "Java", "java", GOLD),
    ("javascript", "JavaScript", "js", GOLD), ("typescript", "TypeScript", "ts", GOLD), ("sql", "SQL", "sql", GOLD),
    ("html", "HTML", "html", GOLD), ("css", "CSS", "css", GOLD),
    # Spellcraft: frameworks and AI
    ("react", "React.js", "react", EMBER), ("nodejs", "Node.js", "node", EMBER), ("nextjs", "Next.js", "next", EMBER),
    ("fastapi", "FastAPI", "fastapi", EMBER), ("tailwind", "Tailwind CSS", "tailwind", EMBER), ("webassembly", "WebAssembly", "wasm", EMBER),
    ("reinforcement-learning", "Reinforcement Learning", "rl", EMBER),
    # The Forge: cloud, DevOps, systems
    ("aws", "AWS", "aws", CYAN), ("docker", "Docker", "docker", CYAN), ("ci-cd", "CI/CD", "cicd", CYAN), ("cadence", "Cadence", "workflow", CYAN),
    ("linux", "Linux", "linux", CYAN), ("bazel", "Bazel", "bazel", CYAN), ("grafana", "Grafana", "grafana", CYAN),
    ("distributed-systems", "Distributed Systems", "dist", CYAN), ("microservices", "Microservices", "micro", CYAN), ("system-design", "System Design", "sysd", CYAN),
    # Artificer's Tools
    ("git", "Git", "git", GOLD), ("postman", "Postman", "postman", GOLD), ("jira", "Jira", "jira", GOLD),
    ("claude-code", "Claude Code", "claude", GOLD), ("cursor", "Cursor", "cursor", GOLD),
    # Ancient Lore: CS fundamentals
    ("data-structures", "Data Structures", "ds", EMBER), ("algorithms", "Algorithms", "algo", EMBER), ("ood", "Object-Oriented Design", "ood", EMBER),
    ("operating-systems", "Operating Systems", "os", EMBER), ("networking", "Networking", "net", EMBER),
    ("concurrency", "Concurrency", "conc", EMBER), ("multi-threading", "Multi-threading", "multi", EMBER),
]:
    save(f"badges/{slug}.svg", badge(label, ic, col, 34))

save("ranks/codeforces.svg", rank("Codeforces", "1941", "Candidate Master", "codeforces", GOLD))
save("ranks/codechef.svg", rank("CodeChef", "2082", "5-star coder", "codechef", EMBER))
save("ranks/leetcode.svg", rank("LeetCode", "2169", "Guardian", "leetcode", CYAN))

save("skills-forge.svg", forge(("PRIMARY RUNES", "C++, Go, Python, Java"), ("THE FORGE", "AWS, Docker, Bazel")))

s, c = sigil_eye()
save("artifacts/mediaforensics.svg", artifact("PROJECT", "MediaForensics", "Deepfake and tampering detection", "3 media types", "image, video and audio in one service", CYAN, s, c))
s, c = sigil_knight()
save("artifacts/alphaone.svg", artifact("PROJECT", "AlphaOne", "C++ chess engine, live in the browser", "~1900 ELO", "at search depth 7", GOLD, s, c))
s, c = sigil_nodes()
save("artifacts/payments-orchestrator.svg", artifact("UBER INTERNSHIP, 2025", "Payments Orchestrator", "Go microservice on Cadence workflows", "94.2% to 99.7%", "funding-run success rate", EMBER, s, c))
s, c = sigil_bridge()
save("artifacts/web-chat.svg", artifact("UBER INTERNSHIP, 2026", "Web Chat Migration", "GraphQL to RPC, one shared contract", "20+ web apps", "on a unified backend contract", CYAN, s, c))

save("footer.svg", footer("Calculate deep. Ship the best move.", "Thanks for reading the codex. The gate is open: say hello."))
print(sum(1 for _ in OUT.rglob("*.svg")), "SVGs,", sum(p.stat().st_size for p in OUT.rglob("*.svg")) // 1024, "KB")
