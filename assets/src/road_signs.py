"""Italian road signs for the object editor, generated as library assets (assets/library/cartello_*.glb).

The faces follow the Regolamento di esecuzione del Codice della Strada (DPR 16 dicembre 1992 n. 495, figures
II.x): shapes, colours (red, blue, yellow on white, white borders), the "normale" sizes (triangle 90 cm, disc and
octagon 60 cm) and the pictograms, redrawn here as simple shapes from the regulation's descriptions: no picture
of a real sign is used. Every sign stands on a 60 mm galvanised post with its lower edge 2.2 m above the ground
(urban pavements, art. 81); integrative panels (art. 83) hang below the sign they belong to.

Each asset has its face drawn in a texture with its own UVs, a grey aluminium back, the post and the clamps, a
light "_lo" copy (fewer segments, a smaller texture) and an icon for the editor's catalogue
(assets/library/icons/<name>.png). Origin on the ground at the post, the face towards +z: when the player places
it, it faces them.

Run through assets/src/library.py, which adds these to assets/library/index.json.
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import trimesh
from PIL import Image, ImageDraw, ImageFont
from shapely.geometry import Polygon
from shapely.geometry.polygon import orient
from trimesh.visual.material import PBRMaterial

OUT = Path(__file__).resolve().parent.parent / "library"
ICONS = OUT / "icons"
CATEGORY = "Cartelli stradali"
FONT = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
SS = 3                     # faces are drawn at 3x and scaled down (smooth edges)
BOTTOM = 2.2               # m, lower edge of the lowest plate above the ground
GAP = 0.04                 # m between stacked plates

RED, BLUE, WHITE, BLACK = (192, 28, 36), (20, 76, 150), (246, 246, 242), (28, 28, 28)
YELLOW, BROWN, GREY, ORANGE, GREEN = (246, 184, 12), (118, 68, 36), (132, 132, 132), (236, 96, 26), (24, 120, 64)


# ----------------------------------------------------------------------------- faces
def font(px: int):
    """the bold sans of the signs; DejaVu where Liberation is missing, PIL's own font as a last resort (a machine
    that publishes the world without either must still build the models that use these signs)"""
    for path in (FONT, "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(path, px)
        except OSError:
            pass
    return ImageFont.load_default(size=px)


class Face:
    """A sign face: coordinates in units of its height (y down), x from 0 to `aspect`."""

    def __init__(self, outline: Polygon, aspect: float, px: int):
        self.o, self.a = outline, aspect
        self.H = px * SS
        self.W = round(px * aspect) * SS
        self.im = Image.new("RGB", (self.W, self.H), WHITE)
        self.d = ImageDraw.Draw(self.im)

    def P(self, x, y):
        return (x * self.H, y * self.H)

    def fill(self, col, inset=0.0):
        """the outline, shrunk by `inset`, filled"""
        g = self.o.buffer(-inset, join_style="mitre") if inset else self.o
        if not g.is_empty:
            self.poly(list(g.exterior.coords), col)

    def poly(self, pts, col):
        self.d.polygon([self.P(*p) for p in pts], fill=col)

    def rect(self, x0, y0, x1, y1, col):
        self.d.rectangle([*self.P(x0, y0), *self.P(x1, y1)], fill=col)

    def circle(self, cx, cy, r, col):
        self.d.ellipse([*self.P(cx - r, cy - r), *self.P(cx + r, cy + r)], fill=col)

    def ring(self, cx, cy, r, w, col):
        self.d.ellipse([*self.P(cx - r, cy - r), *self.P(cx + r, cy + r)], outline=col, width=max(1, round(w * self.H)))

    def line(self, pts, w, col, caps=True):
        self.d.line([self.P(*p) for p in pts], fill=col, width=max(1, round(w * self.H)), joint="curve")
        if caps:
            for p in (pts[0], pts[-1]):
                self.circle(p[0], p[1], w / 2, col)

    def arrow(self, pts, w, col, head=2.4):
        """a band along pts ending in a triangular head at the last point"""
        (x0, y0), (x1, y1) = pts[-2], pts[-1]
        d = np.array([x1 - x0, y1 - y0], float)
        d /= np.linalg.norm(d)
        n = np.array([-d[1], d[0]])
        L = head * w * 0.75
        end = np.array([x1, y1]) - d * L
        self.line([*pts[:-1], tuple(end)], w, col, caps=False)
        self.poly([tuple(end + n * w * head / 2), tuple(np.array([x1, y1]) + d * 0.0), tuple(end - n * w * head / 2)], col)

    def text(self, s, cx, cy, size, col, squeeze=0.82, max_w=None):
        """text centred on (cx, cy), `size` units high caps, narrowed like the signs' alphabet"""
        f = font(max(4, round(size * self.H * 1.38)))
        x0, y0, x1, y1 = f.getbbox(s)
        m = Image.new("L", (x1 - x0 + 4, y1 - y0 + 4), 0)
        ImageDraw.Draw(m).text((2 - x0, 2 - y0), s, font=f, fill=255)
        w = m.width * squeeze
        if max_w and w > max_w * self.H:
            w = max_w * self.H
        m = m.resize((max(1, round(w)), m.height), Image.LANCZOS)
        px, py = self.P(cx, cy)
        self.im.paste(Image.new("RGB", m.size, col), (round(px - m.width / 2), round(py - m.height / 2)), m)

    def image(self, px_h: int) -> Image.Image:
        return self.im.resize((max(1, round(self.W / self.H * px_h)), px_h), Image.LANCZOS)


def rounded(pts, r):
    p = Polygon(pts)
    return p.buffer(-r, join_style="mitre").buffer(r, resolution=6) if r else p


TRI = 1 / math.cos(math.radians(30))          # width / height of an equilateral triangle


def outline(shape: str, aspect: float) -> Polygon:
    a = aspect
    if shape == "disc":
        return Polygon([(0.5 + 0.5 * math.cos(t), 0.5 + 0.5 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 73)[:-1]])
    if shape == "tri_up":
        return rounded([(0, 1), (a, 1), (a / 2, 0)], 0.04)
    if shape == "tri_down":
        return rounded([(0, 0), (a, 0), (a / 2, 1)], 0.04)
    if shape == "octagon":
        k = 0.5 / math.cos(math.pi / 8)
        return Polygon([(0.5 + k * math.cos(math.pi / 8 + i * math.pi / 4), 0.5 + k * math.sin(math.pi / 8 + i * math.pi / 4))
                        for i in range(8)])
    if shape == "diamond":
        return rounded([(0.5, 0), (1, 0.5), (0.5, 1), (0, 0.5)], 0.03)
    if shape == "arrow_r":
        return rounded([(0, 0), (a - 0.45, 0), (a, 0.5), (a - 0.45, 1), (0, 1)], 0.02)
    if shape == "arrow_l":
        return rounded([(0.45, 0), (a, 0), (a, 1), (0.45, 1), (0, 0.5)], 0.02)
    return rounded([(0, 0), (a, 0), (a, 1), (0, 1)], 0.04 if a < 2 else 0.03)


# ----------------------------------------------------------------------------- pictograms (s: size in units)
def pedestrian(f, cx, cy, s, col, flip=False):
    k = -1 if flip else 1

    def p(x, y):
        return (cx + k * x * s, cy + y * s)
    f.circle(*p(0.06, -0.4), 0.085 * s, col)
    f.line([p(0.04, -0.27), p(-0.01, 0.04)], 0.14 * s, col)
    f.line([p(0.0, 0.02), p(0.13, 0.24), p(0.22, 0.46)], 0.1 * s, col)
    f.line([p(-0.02, 0.02), p(-0.1, 0.25), p(-0.24, 0.43)], 0.1 * s, col)
    f.line([p(0.03, -0.21), p(0.15, -0.04), p(0.24, 0.06)], 0.075 * s, col)
    f.line([p(0.02, -0.21), p(-0.11, -0.05), p(-0.17, 0.08)], 0.075 * s, col)


def bicycle(f, cx, cy, s, col, bg):
    def p(x, y):
        return (cx + x * s, cy + y * s)
    for x in (-0.3, 0.3):
        f.ring(*p(x, 0.12), 0.21 * s, 0.05 * s, col)
    w = 0.055 * s
    f.line([p(-0.3, 0.12), p(-0.02, 0.12), p(-0.12, -0.16), p(-0.3, 0.12)], w, col)
    f.line([p(-0.02, 0.12), p(0.2, -0.12), p(0.3, 0.12)], w, col)
    f.line([p(-0.12, -0.16), p(0.2, -0.12)], w, col)
    f.line([p(0.2, -0.12), p(0.15, -0.24), p(0.24, -0.26)], w, col)
    f.line([p(-0.2, -0.2), p(-0.06, -0.2)], w * 1.2, col)


def car_rear(f, cx, cy, s, col, win=WHITE):
    def p(x, y):
        return (cx + x * s, cy + y * s)
    f.poly([p(-0.3, -0.04), p(0.3, -0.04), p(0.22, -0.32), p(-0.22, -0.32)], col)
    f.poly([p(-0.23, -0.08), p(0.23, -0.08), p(0.17, -0.27), p(-0.17, -0.27)], win)
    f.rect(*p(-0.44, -0.06), *p(0.44, 0.22), col)
    f.rect(*p(-0.42, 0.18), *p(-0.24, 0.36), col)
    f.rect(*p(0.24, 0.18), *p(0.42, 0.36), col)
    for x in (-0.3, 0.3):
        f.rect(*p(x - 0.07, 0.02), *p(x + 0.07, 0.08), win)


def car_side(f, cx, cy, s, col, bg):
    def p(x, y):
        return (cx + x * s, cy + y * s)
    f.poly([p(-0.5, 0.1), p(0.5, 0.1), p(0.5, -0.04), p(0.3, -0.08), p(0.16, -0.27), p(-0.2, -0.27), p(-0.32, -0.08),
            p(-0.5, -0.05)], col)
    f.poly([p(-0.17, -0.22), p(-0.04, -0.22), p(-0.04, -0.09), p(-0.26, -0.09)], bg)
    f.poly([p(0.02, -0.22), p(0.13, -0.22), p(0.23, -0.09), p(0.02, -0.09)], bg)
    for x in (-0.3, 0.3):
        f.circle(*p(x, 0.1), 0.13 * s, bg)
        f.circle(*p(x, 0.1), 0.1 * s, col)


def truck_side(f, cx, cy, s, col, bg):
    def p(x, y):
        return (cx + x * s, cy + y * s)
    f.rect(*p(-0.5, -0.32), *p(0.16, 0.1), col)
    f.poly([p(0.2, 0.1), p(0.5, 0.1), p(0.5, -0.06), p(0.42, -0.18), p(0.2, -0.18)], col)
    f.poly([p(0.3, -0.14), p(0.4, -0.14), p(0.45, -0.06), p(0.3, -0.06)], bg)
    for x in (-0.36, -0.14, 0.36):
        f.circle(*p(x, 0.13), 0.12 * s, bg)
        f.circle(*p(x, 0.13), 0.09 * s, col)


def bus_side(f, cx, cy, s, col, bg):
    def p(x, y):
        return (cx + x * s, cy + y * s)
    f.d.rounded_rectangle([*f.P(*p(-0.5, -0.3)), *f.P(*p(0.5, 0.14))], radius=0.06 * s * f.H, fill=col)
    for k in range(5):
        x = -0.42 + k * 0.17
        f.rect(*p(x, -0.22), *p(x + 0.13, -0.06), bg)
    for x in (-0.3, 0.3):
        f.circle(*p(x, 0.15), 0.12 * s, bg)
        f.circle(*p(x, 0.15), 0.09 * s, col)


def wheelchair(f, cx, cy, s, col, bg):
    def p(x, y):
        return (cx + x * s, cy + y * s)
    f.circle(*p(-0.04, -0.4), 0.08 * s, col)
    f.line([p(-0.06, -0.26), p(-0.06, 0.0), p(0.2, 0.0), p(0.3, 0.26)], 0.08 * s, col)
    f.line([p(-0.06, -0.16), p(0.12, -0.16)], 0.065 * s, col)
    f.d.arc([*f.P(*p(-0.36, -0.12)), *f.P(*p(0.12, 0.36))], 120, 420, fill=col, width=round(0.065 * s * f.H))


def curve(f, cx, cy, s, col, right=True, double=False, w=0.1):
    k = 1 if right else -1
    if double:
        t = np.linspace(0, 1, 40)
        pts = [(cx + k * 0.17 * s * math.sin(2 * math.pi * (tt - 0.0)) , cy + s * (0.42 - 0.84 * tt)) for tt in t]
    else:
        t = np.linspace(0, 1, 30)
        pts = [(cx - k * 0.1 * s + k * 0.3 * s * (1 - math.cos(tt * math.pi / 2)) ** 1.2, cy + s * (0.42 - 0.8 * math.sin(tt * math.pi / 2)))
               for tt in t]
    f.line(pts, w, col, caps=False)


def circle_arrows(f, cx, cy, r, w, col):
    """three arrows going round anticlockwise (as the traffic on a roundabout)"""
    for k in range(3):
        a0 = math.radians(20 + k * 120)
        ts = np.linspace(a0, a0 + math.radians(84), 16)     # angles grow anticlockwise (y up)
        pts = [(cx + r * math.cos(t), cy - r * math.sin(t)) for t in ts]
        f.arrow(pts, w, col, head=2.2)


def slash(f, col, w=0.09, back=False):
    """the red bar of a prohibition, top left to bottom right (top right to bottom left with back)"""
    a, b = (0.2, 0.2), (0.8, 0.8)
    if back:
        a, b = (0.8, 0.2), (0.2, 0.8)
    f.line([a, b], w, col, caps=False)


# ----------------------------------------------------------------------------- sign families
def danger(f, bg=WHITE):
    f.fill(WHITE); f.fill(RED, 0.022); f.fill(bg, 0.13)


def give_way(f):
    f.fill(WHITE); f.fill(RED, 0.022); f.fill(WHITE, 0.13)


def prohibition(f, bg=WHITE):
    f.fill(WHITE); f.fill(RED, 0.02); f.fill(bg, 0.14)


def mandatory(f):
    f.fill(WHITE); f.fill(BLUE, 0.022)


def info(f, col=BLUE):
    f.fill(WHITE); f.fill(col, 0.03)


def panel(f, border=BLACK, bg=WHITE):
    f.fill(border); f.fill(bg, 0.035)


C = 0.64        # centre of a pictogram in an up triangle (units of the height, y down)


def d_pericolo(f):
    danger(f); x = f.a / 2
    f.d.rounded_rectangle([*f.P(x - 0.045, 0.36), *f.P(x + 0.045, 0.72)], radius=0.03 * f.H, fill=BLACK)
    f.circle(x, 0.81, 0.05, BLACK)


def d_curva(right):
    def draw(f):
        danger(f); curve(f, f.a / 2, C, 0.48, BLACK, right)
    return draw


def d_doppia_curva(f):
    danger(f); curve(f, f.a / 2, C, 0.46, BLACK, double=True)


def d_incrocio(f):
    danger(f); x = f.a / 2
    f.rect(x - 0.045, 0.38, x + 0.045, 0.86, BLACK); f.rect(x - 0.22, C - 0.04, x + 0.22, C + 0.04, BLACK)


def d_strettoia(f):
    danger(f); x = f.a / 2
    for k in (-1, 1):
        f.line([(x + k * 0.16, 0.86), (x + k * 0.16, 0.74), (x + k * 0.07, 0.58), (x + k * 0.07, 0.4)], 0.06, BLACK, caps=False)


def d_dosso(f):
    danger(f); x = f.a / 2
    f.rect(x - 0.3, 0.76, x + 0.3, 0.8, BLACK)
    f.d.chord([*f.P(x - 0.18, 0.62), *f.P(x + 0.18, 0.9)], 180, 360, fill=BLACK)


def d_discesa(f):
    danger(f); x = f.a / 2
    f.poly([(x - 0.27, 0.84), (x + 0.27, 0.84), (x - 0.27, 0.58)], BLACK)
    f.text("10%", x + 0.04, 0.55, 0.12, BLACK)


def d_semaforo(f):
    danger(f); x = f.a / 2
    f.d.rounded_rectangle([*f.P(x - 0.085, 0.38), *f.P(x + 0.085, 0.86)], radius=0.04 * f.H, fill=BLACK)
    for y, col in ((0.46, RED), (0.62, YELLOW), (0.78, GREEN)):
        f.circle(x, y, 0.055, col)


def d_pedoni(f):
    danger(f); x = f.a / 2
    for k in range(4):
        f.rect(x - 0.28 + k * 0.15, 0.82, x - 0.2 + k * 0.15, 0.86, BLACK)
    pedestrian(f, x, 0.6, 0.4, BLACK)


def d_bambini(f):
    danger(f); x = f.a / 2
    pedestrian(f, x - 0.08, 0.63, 0.38, BLACK)
    pedestrian(f, x + 0.12, 0.69, 0.27, BLACK)


def d_ciclisti(f):
    danger(f); bicycle(f, f.a / 2, 0.68, 0.48, BLACK, WHITE)


def d_lavori(f):
    danger(f, YELLOW); x = f.a / 2
    pedestrian(f, x - 0.02, 0.6, 0.38, BLACK, flip=True)
    f.line([(x + 0.05, 0.6), (x + 0.2, 0.82)], 0.03, BLACK)
    f.poly([(x + 0.17, 0.8), (x + 0.25, 0.79), (x + 0.24, 0.86)], BLACK)
    f.d.chord([*f.P(x - 0.32, 0.74), *f.P(x - 0.08, 0.92)], 180, 360, fill=BLACK)


def d_doppio_senso(f):
    danger(f); x = f.a / 2
    f.arrow([(x - 0.08, 0.86), (x - 0.08, 0.42)], 0.05, BLACK)
    f.arrow([(x + 0.08, 0.42), (x + 0.08, 0.86)], 0.05, BLACK)


def d_rotatoria(f):
    danger(f); circle_arrows(f, f.a / 2, C + 0.02, 0.15, 0.045, BLACK)


def d_sdrucciolevole(f):
    danger(f); x = f.a / 2
    car_side(f, x, 0.56, 0.36, BLACK, WHITE)
    for k in (-1, 1):
        t = np.linspace(0, 1, 20)
        f.line([(x + k * 0.07 + 0.05 * math.sin(tt * 3 * math.pi), 0.68 + tt * 0.18) for tt in t], 0.03, BLACK, caps=False)


def d_vento(f):
    danger(f); x = f.a / 2
    f.line([(x - 0.18, 0.86), (x - 0.18, 0.42)], 0.03, BLACK)
    f.poly([(x - 0.17, 0.44), (x + 0.2, 0.5), (x + 0.2, 0.56), (x - 0.17, 0.6)], BLACK)
    for xx in (x - 0.05, x + 0.07):
        f.rect(xx, 0.4, xx + 0.05, 0.66, WHITE)


def d_animali(f):
    """animali domestici vaganti (a cow, II.23)"""
    danger(f); x = f.a / 2
    f.d.ellipse([*f.P(x - 0.2, 0.55), *f.P(x + 0.16, 0.72)], fill=BLACK)
    f.poly([(x + 0.12, 0.58), (x + 0.26, 0.54), (x + 0.28, 0.62), (x + 0.16, 0.66)], BLACK)
    for xx in (x - 0.16, x - 0.1, x + 0.06, x + 0.12):
        f.rect(xx - 0.02, 0.68, xx + 0.02, 0.85, BLACK)
    f.line([(x - 0.2, 0.6), (x - 0.25, 0.74)], 0.02, BLACK)


def p_precedenza(f):
    give_way(f)


def p_stop(f):
    f.fill(WHITE); f.fill(RED, 0.025)
    f.text("STOP", 0.5, 0.5, 0.25, WHITE, squeeze=0.9)


def p_diritto(f):
    f.fill(WHITE); f.fill(BLACK, 0.02); f.fill(WHITE, 0.035); f.fill(YELLOW, 0.17)


def p_fine_diritto(f):
    p_diritto(f)
    for k in range(-3, 4):
        d = k * 0.045
        f.line([(0.22 + d, 0.78 + d), (0.78 + d, 0.22 + d)], 0.012, BLACK, caps=False)


def p_incrocio_precedenza(f):
    danger(f); x = f.a / 2
    f.poly([(x - 0.06, 0.86), (x + 0.06, 0.86), (x + 0.03, 0.38), (x - 0.03, 0.38)], BLACK)
    f.rect(x - 0.22, C - 0.022, x + 0.22, C + 0.022, BLACK)


def p_dare_senso_alternato(f):
    prohibition(f)
    f.arrow([(0.38, 0.27), (0.38, 0.74)], 0.06, BLACK)
    f.arrow([(0.62, 0.74), (0.62, 0.27)], 0.06, RED)


def p_diritto_senso_alternato(f):
    info(f)
    f.arrow([(0.36, 0.22), (0.36, 0.76)], 0.07, RED)
    f.arrow([(0.62, 0.78), (0.62, 0.22)], 0.09, WHITE)


def v_transito(f):
    prohibition(f)


def v_senso_vietato(f):
    f.fill(WHITE); f.fill(RED, 0.02); f.rect(0.2, 0.42, 0.8, 0.58, WHITE)


def v_sorpasso(f):
    prohibition(f)
    car_rear(f, 0.34, 0.52, 0.32, RED)
    car_rear(f, 0.66, 0.52, 0.32, BLACK)


def v_limite(n):
    def draw(f):
        prohibition(f); f.text(str(n), 0.5, 0.5, 0.33, BLACK, squeeze=0.78 if n < 100 else 0.62)
    return draw


def v_fine_limite(n):
    def draw(f):
        f.fill(WHITE); f.fill(BLACK, 0.015); f.fill(WHITE, 0.03)
        f.text(str(n), 0.5, 0.5, 0.33, GREY, squeeze=0.78)
        for k in range(-2, 3):
            d = k * 0.035
            f.line([(0.2 + d, 0.8 + d), (0.8 + d, 0.2 + d)], 0.012, BLACK, caps=False)
    return draw


def v_sosta(f):
    prohibition(f, BLUE); slash(f, RED, 0.1)


def v_fermata(f):
    prohibition(f, BLUE); slash(f, RED, 0.1); slash(f, RED, 0.1, back=True)


def v_pedoni(f):
    prohibition(f); pedestrian(f, 0.5, 0.52, 0.5, BLACK)


def v_biciclette(f):
    prohibition(f); bicycle(f, 0.5, 0.52, 0.55, BLACK, WHITE)


def v_autocarri(f):
    prohibition(f); truck_side(f, 0.5, 0.54, 0.56, BLACK, WHITE)


def v_altezza(f):
    prohibition(f)
    f.poly([(0.42, 0.2), (0.58, 0.2), (0.5, 0.3)], BLACK)
    f.poly([(0.42, 0.8), (0.58, 0.8), (0.5, 0.7)], BLACK)
    f.text("3,5 m", 0.5, 0.5, 0.16, BLACK, squeeze=0.8)


def v_massa(f):
    prohibition(f); f.text("3,5 t", 0.5, 0.5, 0.19, BLACK, squeeze=0.8)


def v_svolta(right):
    def draw(f):
        prohibition(f); k = 1 if right else -1
        f.arrow([(0.5 - k * 0.1, 0.78), (0.5 - k * 0.1, 0.45), (0.5 + k * 0.2, 0.45)], 0.08, BLACK, head=2.1)
        slash(f, RED, 0.08)
    return draw


def v_inversione(f):
    prohibition(f)
    t = np.linspace(0, math.pi, 20)
    pts = [(0.6, 0.76), (0.6, 0.46)] + [(0.5 + 0.1 * math.cos(tt), 0.46 - 0.1 * math.sin(tt)) for tt in t] + [(0.4, 0.7)]
    f.arrow(pts, 0.07, BLACK, head=2.1)
    slash(f, RED, 0.08)


def v_clacson(f):
    """divieto di segnalazioni acustiche (II.? : a horn, barred)"""
    prohibition(f)
    f.poly([(0.28, 0.44), (0.4, 0.44), (0.64, 0.3), (0.64, 0.7), (0.4, 0.56), (0.28, 0.56)], BLACK)
    slash(f, RED, 0.08)


def o_freccia(kind):
    def draw(f):
        mandatory(f); w = 0.1
        if kind == "diritto":
            f.arrow([(0.5, 0.8), (0.5, 0.2)], w, WHITE)
        elif kind in ("destra", "sinistra"):
            k = 1 if kind == "destra" else -1
            f.arrow([(0.5 - k * 0.3, 0.5), (0.5 + k * 0.3, 0.5)], w, WHITE)
        elif kind in ("preavviso_destra", "preavviso_sinistra"):
            k = 1 if kind.endswith("destra") else -1
            f.arrow([(0.5 - k * 0.1, 0.8), (0.5 - k * 0.1, 0.42), (0.5 + k * 0.28, 0.42)], w, WHITE, head=2.2)
        elif kind in ("diritto_destra", "diritto_sinistra"):
            k = 1 if kind.endswith("destra") else -1
            f.arrow([(0.5 - k * 0.08, 0.82), (0.5 - k * 0.08, 0.18)], w * 0.85, WHITE, head=2.2)
            f.arrow([(0.5 - k * 0.08, 0.6), (0.5 + k * 0.08, 0.5), (0.5 + k * 0.3, 0.5)], w * 0.85, WHITE, head=2.2)
        elif kind == "destra_sinistra":
            f.line([(0.5, 0.82), (0.5, 0.5)], w * 0.85, WHITE, caps=False)
            f.arrow([(0.5, 0.52), (0.78, 0.52)], w * 0.85, WHITE, head=2.2)
            f.arrow([(0.5, 0.52), (0.22, 0.52)], w * 0.85, WHITE, head=2.2)
        elif kind in ("passaggio_destra", "passaggio_sinistra"):
            k = 1 if kind.endswith("destra") else -1
            f.arrow([(0.5 - k * 0.2, 0.28), (0.5 + k * 0.17, 0.68)], w, WHITE)
        elif kind == "rotatoria":
            circle_arrows(f, 0.5, 0.5, 0.24, 0.07, WHITE)
    return draw


def o_pedonale(f):
    mandatory(f); pedestrian(f, 0.5, 0.5, 0.56, WHITE)


def o_ciclabile(f):
    mandatory(f); bicycle(f, 0.5, 0.52, 0.6, WHITE, BLUE)


def o_ciclopedonale(f):
    mandatory(f)
    f.rect(0.485, 0.12, 0.515, 0.88, WHITE)
    pedestrian(f, 0.33, 0.5, 0.42, WHITE)
    bicycle(f, 0.69, 0.52, 0.32, WHITE, BLUE)


def i_parcheggio(f):
    info(f); f.text("P", 0.5, 0.52, 0.6, WHITE, squeeze=1.0)


def i_attraversamento(f):
    info(f)
    f.poly([(0.5, 0.13), (0.88, 0.84), (0.12, 0.84)], WHITE)
    for k in range(4):
        f.rect(0.29 + k * 0.12, 0.76, 0.35 + k * 0.12, 0.8, BLACK)
    pedestrian(f, 0.5, 0.56, 0.38, BLACK)


def i_senso_unico(f):
    info(f); f.arrow([(0.5, 0.85), (0.5, 0.15)], 0.2, WHITE, head=1.9)


def i_senso_unico_parallelo(right):
    def draw(f):
        info(f); k = 1 if right else -1
        x0, x1 = (0.12, f.a - 0.1) if right else (f.a - 0.12, 0.1)
        f.arrow([(x0, 0.5), (x1, 0.5)], 0.42, WHITE, head=1.75)
        f.text("SENSO UNICO", f.a / 2 - k * 0.12, 0.5, 0.2, BLUE, squeeze=0.8)
    return draw


def i_senza_uscita(f):
    info(f)
    f.rect(0.42, 0.34, 0.58, 0.86, WHITE)
    f.rect(0.2, 0.18, 0.8, 0.34, RED)


def i_ospedale(f):
    info(f); f.rect(0.18, 0.18, 0.82, 0.82, WHITE); f.text("H", 0.5, 0.51, 0.48, BLUE, squeeze=1.0)


def i_informazioni(f):
    info(f); f.text("i", 0.5, 0.52, 0.58, WHITE, squeeze=1.0)


def i_bus(f):
    info(f); bus_side(f, 0.5, 0.44, 0.62, WHITE, BLUE); f.text("BUS", 0.5, 0.75, 0.15, WHITE)


def i_taxi(f):
    info(f); f.rect(0.12, 0.3, 0.88, 0.7, YELLOW); f.text("TAXI", 0.5, 0.5, 0.24, BLACK, squeeze=0.85)


def i_parcheggio_disabili(f):
    i_parcheggio(f)


def i_zona_pedonale(f):
    panel(f)
    f.circle(0.375, 0.36, 0.22, BLUE); pedestrian(f, 0.375, 0.36, 0.3, WHITE)
    f.text("AREA", 0.375, 0.71, 0.1, BLACK, max_w=0.62); f.text("PEDONALE", 0.375, 0.85, 0.1, BLACK, max_w=0.62)


def i_ztl(f):
    panel(f)
    f.circle(0.375, 0.36, 0.22, RED); f.circle(0.375, 0.36, 0.18, WHITE)
    f.text("ZONA TRAFFICO", 0.375, 0.71, 0.09, BLACK, max_w=0.62); f.text("LIMITATO", 0.375, 0.85, 0.09, BLACK, max_w=0.62)


def i_zona30(f):
    panel(f)
    f.text("ZONA", 0.375, 0.19, 0.12, BLACK)
    f.circle(0.375, 0.57, 0.27, RED); f.circle(0.375, 0.57, 0.205, WHITE); f.text("30", 0.375, 0.57, 0.17, BLACK, squeeze=0.78)


def i_centro_abitato(end):
    def draw(f):
        panel(f)
        f.text("CARLOFORTE", f.a / 2, 0.5, 0.26, BLACK, squeeze=0.82, max_w=f.a - 0.2)
        if end:
            f.line([(0.12, 0.85), (f.a - 0.12, 0.15)], 0.08, RED, caps=False)
    return draw


def direction(text, right, bg=WHITE, fg=BLACK):
    def draw(f):
        f.fill(fg if bg == WHITE else WHITE); f.fill(bg, 0.06)
        cx = (f.a - 0.45) / 2 + (0.0 if right else 0.45)
        f.text(text, cx, 0.52, 0.5, fg, squeeze=0.82, max_w=f.a - 0.8)
    return draw


# integrative panels (art. 83)
def x_text(*lines, size=0.26, col=BLACK):
    def draw(f):
        panel(f)
        n = len(lines)
        for k, s in enumerate(lines):
            f.text(s, f.a / 2, 0.5 + (k - (n - 1) / 2) * size * 1.35, size, col, max_w=f.a - 0.15)
    return draw


def x_rimozione(f):
    panel(f)
    f.text("ZONA RIMOZIONE", f.a / 2, 0.3, 0.2, BLACK, max_w=f.a - 0.15)
    f.text("0 - 24", f.a / 2, 0.68, 0.3, BLACK)


def x_disabili(f):
    panel(f); f.rect(0.15, 0.12, 0.88, 0.88, BLUE); wheelchair(f, 0.52, 0.55, 0.62, WHITE, BLUE)


# ----------------------------------------------------------------------------- catalogue
# name: (label, group, [(shape, aspect, height m, draw), ... top to bottom])
DISC, SQ = ("disc", 1.0, 0.6), ("square", 1.0, 0.6)
UP, DOWN = ("tri_up", TRI, 0.9 / TRI), ("tri_down", TRI, 0.9 / TRI)
RECT_X = ("rect", 2.2, 0.27)          # integrative panel under a 60 cm sign


def one(shape, draw):
    return [(*shape, draw)]


SIGNS: dict[str, tuple[str, str, list]] = {
    # pericolo
    "cartello_pericolo_generico": ("Altri pericoli", "Pericolo", one(UP, d_pericolo)),
    "cartello_curva_destra": ("Curva pericolosa a destra", "Pericolo", one(UP, d_curva(True))),
    "cartello_curva_sinistra": ("Curva pericolosa a sinistra", "Pericolo", one(UP, d_curva(False))),
    "cartello_doppia_curva": ("Doppia curva", "Pericolo", one(UP, d_doppia_curva)),
    "cartello_incrocio": ("Intersezione con precedenza a destra", "Pericolo", one(UP, d_incrocio)),
    "cartello_strettoia": ("Strettoia simmetrica", "Pericolo", one(UP, d_strettoia)),
    "cartello_dosso": ("Dosso", "Pericolo", one(UP, d_dosso)),
    "cartello_discesa": ("Discesa pericolosa", "Pericolo", one(UP, d_discesa)),
    "cartello_semaforo": ("Semaforo", "Pericolo", one(UP, d_semaforo)),
    "cartello_pericolo_pedoni": ("Attraversamento pedonale", "Pericolo", one(UP, d_pedoni)),
    "cartello_bambini": ("Bambini", "Pericolo", one(UP, d_bambini)),
    "cartello_ciclisti": ("Attraversamento ciclabile", "Pericolo", one(UP, d_ciclisti)),
    "cartello_doppio_senso": ("Doppio senso di circolazione", "Pericolo", one(UP, d_doppio_senso)),
    "cartello_pericolo_rotatoria": ("Circolazione rotatoria", "Pericolo", one(UP, d_rotatoria)),
    "cartello_sdrucciolevole": ("Strada sdrucciolevole", "Pericolo", one(UP, d_sdrucciolevole)),
    "cartello_vento": ("Forte vento laterale", "Pericolo", one(UP, d_vento)),
    "cartello_animali": ("Animali domestici vaganti", "Pericolo", one(UP, d_animali)),
    # precedenza
    "cartello_dare_precedenza": ("Dare precedenza", "Precedenza", one(DOWN, p_precedenza)),
    "cartello_stop": ("Fermarsi e dare precedenza (STOP)", "Precedenza", one(("octagon", 1.0, 0.6), p_stop)),
    "cartello_diritto_precedenza": ("Diritto di precedenza", "Precedenza", one(("diamond", 1.0, 0.6), p_diritto)),
    "cartello_fine_precedenza": ("Fine del diritto di precedenza", "Precedenza", one(("diamond", 1.0, 0.6), p_fine_diritto)),
    "cartello_incrocio_precedenza": ("Intersezione con diritto di precedenza", "Precedenza", one(UP, p_incrocio_precedenza)),
    "cartello_dare_prec_alternato": ("Dare precedenza nel senso unico alternato", "Precedenza", one(DISC, p_dare_senso_alternato)),
    "cartello_prec_alternato": ("Diritto di precedenza nel senso unico alternato", "Precedenza", one(SQ, p_diritto_senso_alternato)),
    # divieto
    "cartello_divieto_transito": ("Divieto di transito", "Divieto", one(DISC, v_transito)),
    "cartello_senso_vietato": ("Senso vietato", "Divieto", one(DISC, v_senso_vietato)),
    "cartello_divieto_sorpasso": ("Divieto di sorpasso", "Divieto", one(DISC, v_sorpasso)),
    **{f"cartello_limite_{n}": (f"Limite di velocità {n} km/h", "Divieto", one(DISC, v_limite(n))) for n in (10, 20, 30, 50, 70, 90)},
    "cartello_fine_limite_30": ("Fine limite di velocità 30", "Divieto", one(DISC, v_fine_limite(30))),
    "cartello_fine_limite_50": ("Fine limite di velocità 50", "Divieto", one(DISC, v_fine_limite(50))),
    "cartello_divieto_sosta": ("Divieto di sosta", "Divieto", one(DISC, v_sosta)),
    "cartello_sosta_rimozione": ("Divieto di sosta con rimozione forzata", "Divieto",
                                 [(*DISC, v_sosta), (*RECT_X, x_rimozione)]),
    "cartello_sosta_residenti": ("Divieto di sosta eccetto residenti", "Divieto",
                                 [(*DISC, v_sosta), (*RECT_X, x_text("ECCETTO", "RESIDENTI", size=0.24))]),
    "cartello_divieto_fermata": ("Divieto di fermata", "Divieto", one(DISC, v_fermata)),
    "cartello_divieto_pedoni": ("Transito vietato ai pedoni", "Divieto", one(DISC, v_pedoni)),
    "cartello_divieto_bici": ("Transito vietato alle biciclette", "Divieto", one(DISC, v_biciclette)),
    "cartello_divieto_autocarri": ("Transito vietato agli autocarri", "Divieto", one(DISC, v_autocarri)),
    "cartello_altezza_max": ("Altezza massima 3,5 m", "Divieto", one(DISC, v_altezza)),
    "cartello_massa_max": ("Massa massima 3,5 t", "Divieto", one(DISC, v_massa)),
    "cartello_no_svolta_destra": ("Divieto di svolta a destra", "Divieto", one(DISC, v_svolta(True))),
    "cartello_no_svolta_sinistra": ("Divieto di svolta a sinistra", "Divieto", one(DISC, v_svolta(False))),
    "cartello_no_inversione": ("Divieto di inversione a U", "Divieto", one(DISC, v_inversione)),
    "cartello_no_clacson": ("Divieto di segnalazioni acustiche", "Divieto", one(DISC, v_clacson)),
    # obbligo
    "cartello_obbligo_diritto": ("Direzione obbligatoria diritto", "Obbligo", one(DISC, o_freccia("diritto"))),
    "cartello_obbligo_destra": ("Direzione obbligatoria a destra", "Obbligo", one(DISC, o_freccia("destra"))),
    "cartello_obbligo_sinistra": ("Direzione obbligatoria a sinistra", "Obbligo", one(DISC, o_freccia("sinistra"))),
    "cartello_preavviso_destra": ("Preavviso di direzione obbligatoria a destra", "Obbligo", one(DISC, o_freccia("preavviso_destra"))),
    "cartello_preavviso_sinistra": ("Preavviso di direzione obbligatoria a sinistra", "Obbligo", one(DISC, o_freccia("preavviso_sinistra"))),
    "cartello_diritto_destra": ("Direzioni consentite diritto e destra", "Obbligo", one(DISC, o_freccia("diritto_destra"))),
    "cartello_diritto_sinistra": ("Direzioni consentite diritto e sinistra", "Obbligo", one(DISC, o_freccia("diritto_sinistra"))),
    "cartello_destra_sinistra": ("Direzioni consentite destra e sinistra", "Obbligo", one(DISC, o_freccia("destra_sinistra"))),
    "cartello_passaggio_destra": ("Passaggio obbligatorio a destra", "Obbligo", one(DISC, o_freccia("passaggio_destra"))),
    "cartello_passaggio_sinistra": ("Passaggio obbligatorio a sinistra", "Obbligo", one(DISC, o_freccia("passaggio_sinistra"))),
    "cartello_rotatoria": ("Rotatoria", "Obbligo", one(DISC, o_freccia("rotatoria"))),
    "cartello_percorso_pedonale": ("Percorso pedonale", "Obbligo", one(DISC, o_pedonale)),
    "cartello_pista_ciclabile": ("Pista ciclabile", "Obbligo", one(DISC, o_ciclabile)),
    "cartello_ciclopedonale": ("Percorso pedonale e ciclabile", "Obbligo", one(DISC, o_ciclopedonale)),
    # indicazione
    "cartello_parcheggio": ("Parcheggio", "Indicazione", one(SQ, i_parcheggio)),
    "cartello_parcheggio_disabili": ("Parcheggio riservato ai disabili", "Indicazione",
                                     [(*SQ, i_parcheggio_disabili), ("rect", 1.0, 0.4, x_disabili)]),
    "cartello_attraversamento": ("Attraversamento pedonale", "Indicazione", one(SQ, i_attraversamento)),
    "cartello_senso_unico": ("Senso unico frontale", "Indicazione", one(SQ, i_senso_unico)),
    "cartello_senso_unico_dx": ("Senso unico parallelo (destra)", "Indicazione", one(("rect", 3.0, 0.3), i_senso_unico_parallelo(True))),
    "cartello_senso_unico_sx": ("Senso unico parallelo (sinistra)", "Indicazione", one(("rect", 3.0, 0.3), i_senso_unico_parallelo(False))),
    "cartello_senza_uscita": ("Strada senza uscita", "Indicazione", one(SQ, i_senza_uscita)),
    "cartello_ospedale": ("Ospedale", "Indicazione", one(SQ, i_ospedale)),
    "cartello_informazioni": ("Informazioni", "Indicazione", one(SQ, i_informazioni)),
    "cartello_fermata_bus": ("Fermata autobus", "Indicazione", one(SQ, i_bus)),
    "cartello_taxi": ("Stazione taxi", "Indicazione", one(SQ, i_taxi)),
    "cartello_area_pedonale": ("Area pedonale", "Indicazione", one(("rect", 0.75, 0.8), i_zona_pedonale)),
    "cartello_ztl": ("Zona a traffico limitato", "Indicazione", one(("rect", 0.75, 0.8), i_ztl)),
    "cartello_zona_30": ("Zona 30", "Indicazione", one(("rect", 0.75, 0.8), i_zona30)),
    "cartello_inizio_carloforte": ("Inizio centro abitato Carloforte", "Indicazione", one(("rect", 3.2, 0.42), i_centro_abitato(False))),
    "cartello_fine_carloforte": ("Fine centro abitato Carloforte", "Indicazione", one(("rect", 3.2, 0.42), i_centro_abitato(True))),
    # direzioni (white: urban places, brown: tourist sites)
    **{f"cartello_dir_{slug}_{side}": (f"{text} ({'destra' if side == 'dx' else 'sinistra'})", "Direzioni",
                                       one((f"arrow_{'r' if side == 'dx' else 'l'}", 5.0, 0.25),
                                           direction(text, side == "dx", bg, fg)))
       for slug, text, bg, fg in (("centro", "Centro", WHITE, BLACK), ("porto", "Porto", WHITE, BLACK),
                                  ("traghetti", "Imbarco traghetti", WHITE, BLACK), ("municipio", "Municipio", WHITE, BLACK),
                                  ("capo_sandalo", "Faro di Capo Sandalo", BROWN, WHITE), ("la_caletta", "La Caletta", BROWN, WHITE),
                                  ("le_colonne", "Le Colonne", BROWN, WHITE), ("cala_fico", "Cala Fico", BROWN, WHITE),
                                  ("la_punta", "Tonnara La Punta", BROWN, WHITE))
       for side in ("dx", "sx")},
    # cantiere
    "cartello_lavori": ("Lavori in corso (temporaneo)", "Cantiere e sicurezza", one(UP, d_lavori)),
}


# ----------------------------------------------------------------------------- geometry
MAT = {
    "back": PBRMaterial(name="sign_back", baseColorFactor=[158, 162, 166, 255], metallicFactor=0.55, roughnessFactor=0.5),
    "pole": PBRMaterial(name="sign_pole", baseColorFactor=[150, 154, 152, 255], metallicFactor=0.7, roughnessFactor=0.42),
    "cap": PBRMaterial(name="sign_cap", baseColorFactor=[30, 30, 32, 255], metallicFactor=0.0, roughnessFactor=0.6),
}


def plate(o: Polygon, aspect: float, h: float, y_top: float, z: float):
    """front (UV-mapped, +z) and back/rim meshes of a plate with outline o (units), h m high, top at y_top"""
    o = orient(o, 1.0)
    pts = np.array(o.exterior.coords)[:-1]
    X = (pts[:, 0] - aspect / 2) * h
    Y = y_top - pts[:, 1] * h
    n = len(pts)
    c = np.array([X.mean(), Y.mean()])
    verts = np.vstack([[c[0], c[1]], np.c_[X, Y]])
    fan = np.array([[0, 1 + i, 1 + (i + 1) % n] for i in range(n)])
    # winding: counter-clockwise seen from +z
    a = np.cross(np.c_[verts[fan[:, 1]] - verts[fan[:, 0]], np.zeros(n)], np.c_[verts[fan[:, 2]] - verts[fan[:, 0]], np.zeros(n)])[:, 2]
    if a.sum() < 0:
        fan = fan[:, [0, 2, 1]]
    uv = np.c_[(verts[:, 0] / h + aspect / 2) / aspect, (verts[:, 1] - (y_top - h)) / h]
    front = trimesh.Trimesh(np.c_[verts, np.full(n + 1, z)], fan, process=False)
    front.metadata["uv"] = uv
    t = 0.012
    back = trimesh.Trimesh(np.c_[verts, np.full(n + 1, z - t)], fan[:, [0, 2, 1]], process=False)
    ring = []
    for i in range(n):
        j = (i + 1) % n
        p0, p1 = verts[1 + i], verts[1 + j]
        ring.append(trimesh.Trimesh([[*p0, z], [*p1, z], [*p1, z - t], [*p0, z - t]], [[0, 2, 1], [0, 3, 2]], process=False))
    return front, [back, *ring]


UP_Y = trimesh.transformations.rotation_matrix(-math.pi / 2, (1, 0, 0))     # trimesh's +z axis to +y


def post(top: float, seg: int):
    p = trimesh.creation.cylinder(radius=0.03, height=top, sections=seg).apply_transform(UP_Y)
    p.apply_translation((0, top / 2, 0))
    cap = trimesh.creation.cylinder(radius=0.033, height=0.03, sections=seg).apply_transform(UP_Y)
    cap.apply_translation((0, top + 0.015, 0))
    return p, cap


def save(name: str, parts: list[tuple[PBRMaterial, list[trimesh.Trimesh]]], path: Path | None = None) -> dict:
    """one geometry per material (textured parts carry their uv in metadata) into OUT/<name>.glb, or into path"""
    scene = trimesh.Scene()
    tris = 0
    for k, (mat, meshes) in enumerate(parts):
        if getattr(mat, "baseColorTexture", None) is not None:
            vs, fs, uvs, off = [], [], [], 0
            for mm in meshes:
                vs.append(np.asarray(mm.vertices)); fs.append(np.asarray(mm.faces) + off)
                uvs.append(np.asarray(mm.metadata["uv"], float)); off += len(mm.vertices)
            m = trimesh.Trimesh(np.vstack(vs), np.vstack(fs), process=False)
            m.visual = trimesh.visual.TextureVisuals(uv=np.vstack(uvs), material=mat)
        else:
            m = trimesh.util.concatenate(meshes)
            m.visual = trimesh.visual.TextureVisuals(material=mat)
        geom = f"{name}_{mat.name}_{k}"
        scene.add_geometry(m, node_name=geom, geom_name=geom)
        tris += len(m.faces)
    path = path or OUT / f"{name}.glb"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(scene.export(file_type="glb"))
    lo, hi = scene.bounds
    return {"name": name, "triangles": tris, "size_m": [round(float(v), 2) for v in (hi - lo)]}


def icon(faces: list[tuple[Face, Polygon]], px=96) -> Image.Image:
    """the top plate's face, cut to its shape, on a transparent square"""
    f, o = faces[0]
    im = f.image(px).convert("RGBA")
    mask = Image.new("L", (f.W, f.H), 0)
    ImageDraw.Draw(mask).polygon([f.P(*p) for p in o.exterior.coords], fill=255)
    im.putalpha(mask.resize(im.size, Image.LANCZOS))
    w = max(im.width, im.height)
    out = Image.new("RGBA", (w, w), (0, 0, 0, 0))
    out.paste(im, ((w - im.width) // 2, (w - im.height) // 2), im)
    return out.resize((px, px), Image.LANCZOS) if w != px else out


def faces_of(plates: list) -> list[tuple[Face, Polygon]]:
    """the drawn face and the outline of every plate"""
    faces = []
    for shape, aspect, h, draw in plates:
        o = outline(shape, aspect)
        f = Face(o, aspect, 160 if aspect >= 2.5 else 256)
        draw(f)
        faces.append((f, o))
    return faces


def sign_parts(name: str, plates: list, faces: list, lo: bool = False) -> list:
    """the plates stacked on one post, lower edge at BOTTOM, faces along +z: [(material, meshes)]"""
    total = sum(h for _, _, h, _ in plates) + GAP * (len(plates) - 1)
    y = BOTTOM + total
    parts = []
    backs, clamps = [], []
    for k, ((shape, aspect, h, _), (f, o)) in enumerate(zip(plates, faces)):
        oo = o.simplify(0.02) if lo else o
        front, back = plate(oo, aspect, h, y, 0.045)
        tex = f.image(64 if lo else (128 if aspect >= 2.5 else 256))
        parts.append((PBRMaterial(name=f"{name}_{k}", baseColorTexture=tex, metallicFactor=0.0, roughnessFactor=0.55), [front]))
        backs += back
        for yy in (y - h * 0.22, y - h * 0.78) if h > 0.35 else (y - h / 2,):
            clamps.append(trimesh.creation.box((0.09, 0.05, 0.03), trimesh.transformations.translation_matrix((0, yy, 0.025))))
        y -= h + GAP
    pole, cap = post(BOTTOM + total + 0.04, 6 if lo else 16)
    return parts + [(MAT["back"], backs + clamps), (MAT["pole"], [pole]), (MAT["cap"], [cap])]


def build_sign(name: str, plates: list) -> dict:
    faces = faces_of(plates)
    entry = None
    for lo in (False, True):
        e = save(name + ("_lo" if lo else ""), sign_parts(name, plates, faces, lo))
        entry = entry or e
    ICONS.mkdir(parents=True, exist_ok=True)
    icon(faces).save(ICONS / f"{name}.png", optimize=True)
    return entry


# ----------------------------------------------------------------------------- road furniture
def _lathe(profile, seg):
    pts = np.array(profile, float)
    return trimesh.creation.revolve(pts, sections=seg).apply_transform(UP_Y)


def specchio(lo=False) -> list:
    """traffic mirror (specchio parabolico) for blind corners of the old town: 60 cm convex disc in a red and white
    frame on a post, 2.6 m"""
    seg = 10 if lo else 32
    yc, r = 2.75, 0.3
    dome = trimesh.creation.icosphere(subdivisions=1 if lo else 3, radius=1.0)
    dome = dome.slice_plane((0, 0, 0.9), (0, 0, 1))
    dome.apply_translation((0, 0, -0.9))
    dome.apply_scale((r / math.sqrt(1 - 0.81), r / math.sqrt(1 - 0.81), 1.0))
    dome.apply_translation((0, yc, 0.08))
    frame = trimesh.creation.torus(r + 0.02, 0.03, major_sections=seg, minor_sections=6 if lo else 10)
    frame.apply_translation((0, yc, 0.08))
    back = trimesh.creation.cylinder(radius=r + 0.04, height=0.06, sections=seg)
    back.apply_translation((0, yc, 0.045))
    hood = trimesh.creation.box((2 * r + 0.1, 0.03, 0.14), trimesh.transformations.translation_matrix((0, yc + r + 0.06, 0.1)))
    pole, cap = post(yc + 0.1, 6 if lo else 16)
    arm = trimesh.creation.box((0.06, 0.06, 0.08), trimesh.transformations.translation_matrix((0, yc, 0.02)))
    mirror = PBRMaterial(name="mirror", baseColorFactor=[176, 192, 208, 255], metallicFactor=0.25, roughnessFactor=0.12)
    red = PBRMaterial(name="mirror_frame", baseColorFactor=[212, 60, 40, 255], metallicFactor=0.1, roughnessFactor=0.5)
    white = PBRMaterial(name="mirror_back", baseColorFactor=[236, 236, 232, 255], metallicFactor=0.1, roughnessFactor=0.5)
    return [(mirror, [dome]), (red, [frame, hood]), (white, [back]), (MAT["back"], [arm]), (MAT["pole"], [pole]), (MAT["cap"], [cap])]


def cono(lo=False) -> list:
    """traffic cone, 50 cm, orange with two white retroreflective bands, on a black square base"""
    seg = 8 if lo else 24
    orange = PBRMaterial(name="cone_orange", baseColorFactor=[240, 96, 24, 255], metallicFactor=0.0, roughnessFactor=0.55)
    white = PBRMaterial(name="cone_white", baseColorFactor=[244, 244, 240, 255], metallicFactor=0.0, roughnessFactor=0.4)
    black = PBRMaterial(name="cone_base", baseColorFactor=[28, 28, 30, 255], metallicFactor=0.0, roughnessFactor=0.8)

    def r(y):
        return 0.14 - (0.14 - 0.025) * (y - 0.03) / 0.47

    bands = [(0.03, 0.17, orange), (0.17, 0.25, white), (0.25, 0.31, orange), (0.31, 0.37, white), (0.37, 0.5, orange)]
    out = {}
    for y0, y1, mat in bands:
        prof = [(0, y0), (r(y0), y0), (r(y1), y1), (0, y1)]
        out.setdefault(mat.name, (mat, []))[1].append(_lathe(prof, seg))
    base = trimesh.creation.box((0.34, 0.03, 0.34), trimesh.transformations.translation_matrix((0, 0.015, 0)))
    return [*out.values(), (black, [base])]


def transenna(lo=False) -> list:
    """pedestrian barrier for works (transenna), 1.5 m: red and white striped plank on two steel frames"""
    a = 1.5
    w, h = 512, 64
    im = Image.new("RGB", (w, h), WHITE)
    d = ImageDraw.Draw(im)
    for k in range(-2, 12):
        x = k * 56
        d.polygon([(x, h), (x + 28, h), (x + 28 + h, 0), (x + h, 0)], fill=RED)
    tex = PBRMaterial(name="transenna_band", baseColorTexture=im if not lo else im.resize((128, 16)), metallicFactor=0.0, roughnessFactor=0.5)
    steel = PBRMaterial(name="transenna_frame", baseColorFactor=[200, 202, 200, 255], metallicFactor=0.6, roughnessFactor=0.45)
    y0, y1 = 0.78, 0.98
    fronts = []
    for z, flip in ((0.025, False), (-0.025, True)):
        q = [(-a / 2, y0, z), (a / 2, y0, z), (a / 2, y1, z), (-a / 2, y1, z)]
        f = [[0, 1, 2], [0, 2, 3]] if not flip else [[0, 2, 1], [0, 3, 2]]
        m = trimesh.Trimesh(q, f, process=False)
        m.metadata["uv"] = [(0, 0), (1, 0), (1, 1), (0, 1)]
        fronts.append(m)
    frame = [trimesh.creation.box((a, 0.2, 0.04), trimesh.transformations.translation_matrix((0, (y0 + y1) / 2, 0)))]
    for x in (-a / 2 + 0.05, a / 2 - 0.05):
        frame.append(trimesh.creation.box((0.04, 1.0, 0.04), trimesh.transformations.translation_matrix((x, 0.5, 0))))
        frame.append(trimesh.creation.box((0.04, 0.03, 0.5), trimesh.transformations.translation_matrix((x, 0.015, 0))))
    return [(tex, fronts), (steel, frame)]


def delineatore(lo=False) -> list:
    """curve delineator: red panel with white chevrons (II.468), 60 x 60 cm on a post, the chevrons pointing +x"""
    o = outline("square", 1.0)
    f = Face(o, 1.0, 128)
    f.fill(RED)
    for dx in (-0.22, 0.12):
        f.poly([(0.25 + dx, 0.12), (0.45 + dx, 0.12), (0.75 + dx, 0.5), (0.45 + dx, 0.88), (0.25 + dx, 0.88), (0.55 + dx, 0.5)], WHITE)
    y = 1.0 + 0.6
    front, back = plate(o, 1.0, 0.6, y, 0.045)
    pole, cap = post(y + 0.04, 6 if lo else 16)
    tex = PBRMaterial(name="delineatore", baseColorTexture=f.image(64 if lo else 128), metallicFactor=0.0, roughnessFactor=0.55)
    clamp = trimesh.creation.box((0.09, 0.05, 0.03), trimesh.transformations.translation_matrix((0, y - 0.3, 0.025)))
    return [(tex, [front]), (MAT["back"], back + [clamp]), (MAT["pole"], [pole]), (MAT["cap"], [cap])], f, o


FURNITURE = {
    "cartello_specchio": ("Specchio parabolico", "Cantiere e sicurezza", specchio),
    "cono_stradale": ("Cono stradale", "Cantiere e sicurezza", cono),
    "transenna_lavori": ("Transenna bianca e rossa", "Cantiere e sicurezza", transenna),
    "cartello_delineatore": ("Delineatore di curva", "Cantiere e sicurezza", delineatore),
}


def build_all() -> list[dict]:
    """every sign and piece of road furniture: GLB, light copy and icon; the index entries"""
    index = []
    for name, (label, group, plates) in SIGNS.items():
        e = build_sign(name, plates)
        index.append({**e, "label": label, "category": CATEGORY, "group": group})
    for name, (label, group, fn) in FURNITURE.items():
        e = None
        for lo in (False, True):
            r = fn(lo)
            parts = r[0] if isinstance(r, tuple) else r
            out = save(name + ("_lo" if lo else ""), parts)
            e = e or out
            if isinstance(r, tuple) and not lo:
                icon([(r[1], r[2])]).save(ICONS / f"{name}.png", optimize=True)
        index.append({**e, "label": label, "category": CATEGORY, "group": group})
    return index


if __name__ == "__main__":
    for e in build_all():
        print(f"{e['name']:36s} {e['triangles']:6d} tris  {e['size_m']}  {e['label']}")
