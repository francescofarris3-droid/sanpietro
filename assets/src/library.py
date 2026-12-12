"""Reusable street furniture of Carloforte, generated as GLB files (metres, +Y up, origin on the ground).

Modelled from the owner's photos of the waterfront and Piazza Carlo Emanuele III (November 2026).
Dimensions are estimates from the photos (no measurements on site): every model keeps its
main sizes as named constants so they can be corrected.

Materials named `lamp_light` are lamp glass: the client makes them glow at night.

Run: python assets/src/library.py  ->  assets/library/<name>.glb
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from PIL import Image
import trimesh
from shapely.geometry import Polygon
from trimesh.visual.material import PBRMaterial

OUT = Path(__file__).resolve().parent.parent / "library"

TEX = Path(__file__).resolve().parent.parent / "textures"
MATERIALS = {
    "cast_iron": PBRMaterial(name="cast_iron", baseColorFactor=[58, 62, 62, 255], metallicFactor=0.55, roughnessFactor=0.5),
    "black_steel": PBRMaterial(name="black_steel", baseColorFactor=[34, 36, 38, 255], metallicFactor=0.5, roughnessFactor=0.45),
    "lamp_light": PBRMaterial(name="lamp_light", baseColorFactor=[236, 232, 218, 255], metallicFactor=0.0, roughnessFactor=0.3),
    "granite": PBRMaterial(name="granite", baseColorFactor=[196, 194, 188, 255], metallicFactor=0.0, roughnessFactor=0.75),
    "sandstone": PBRMaterial(name="sandstone", baseColorFactor=[203, 166, 110, 255], metallicFactor=0.0, roughnessFactor=0.9),
    "marble": PBRMaterial(name="marble", baseColorFactor=[234, 230, 220, 255], metallicFactor=0.0, roughnessFactor=0.45),
    "canvas": PBRMaterial(name="canvas", baseColorFactor=[236, 229, 210, 255], metallicFactor=0.0, roughnessFactor=0.9, doubleSided=True),
    "rattan": PBRMaterial(name="rattan", baseColorFactor=[38, 38, 40, 255], metallicFactor=0.0, roughnessFactor=0.8),
    "rattan_light": PBRMaterial(name="rattan_light", baseColorFactor=[196, 182, 150, 255], metallicFactor=0.0, roughnessFactor=0.85),
    "umbrella": PBRMaterial(name="umbrella", baseColorFactor=[205, 200, 190, 255], metallicFactor=0.0, roughnessFactor=0.9, doubleSided=True),
    "wood_dark": PBRMaterial(name="wood_dark", baseColorFactor=[92, 66, 44, 255], metallicFactor=0.0, roughnessFactor=0.8),
    "plaster_yellow": PBRMaterial(name="plaster_yellow", baseColorFactor=[238, 210, 138, 255], metallicFactor=0.0, roughnessFactor=0.92),
    "stucco_white": PBRMaterial(name="stucco_white", baseColorFactor=[240, 236, 224, 255], metallicFactor=0.0, roughnessFactor=0.85),
    "stained_glass": PBRMaterial(name="stained_glass", baseColorFactor=[58, 84, 118, 255], metallicFactor=0.1, roughnessFactor=0.2),
    "terracotta": PBRMaterial(name="terracotta", baseColorFactor=[184, 104, 70, 255], metallicFactor=0.0, roughnessFactor=0.9),
    "foliage": PBRMaterial(name="foliage", baseColorFactor=[62, 96, 50, 255], metallicFactor=0.0, roughnessFactor=0.85),
    "foliage_light": PBRMaterial(name="foliage_light", baseColorFactor=[104, 132, 64, 255], metallicFactor=0.0, roughnessFactor=0.85),
    "wood_light": PBRMaterial(name="wood_light", baseColorFactor=[168, 124, 84, 255], metallicFactor=0.0, roughnessFactor=0.75),
    "white_plastic": PBRMaterial(name="white_plastic", baseColorFactor=[236, 236, 232, 255], metallicFactor=0.0, roughnessFactor=0.5),
    "canvas_dark": PBRMaterial(name="canvas_dark", baseColorFactor=[58, 58, 60, 255], metallicFactor=0.0, roughnessFactor=0.9, doubleSided=True),
    "alu_grey": PBRMaterial(name="alu_grey", baseColorFactor=[168, 172, 176, 255], metallicFactor=0.6, roughnessFactor=0.45),
    "bench_wood": PBRMaterial(name="bench_wood", baseColorFactor=[96, 58, 36, 255], metallicFactor=0.0, roughnessFactor=0.7),
    "porphyry_brick": PBRMaterial(name="porphyry_brick", baseColorFactor=[150, 112, 108, 255], metallicFactor=0.0, roughnessFactor=0.85),
    "grass": PBRMaterial(name="grass", baseColorFactor=[86, 118, 58, 255], metallicFactor=0.0, roughnessFactor=0.95),
    "travertine": PBRMaterial(name="travertine", baseColorFactor=[226, 214, 192, 255], metallicFactor=0.0, roughnessFactor=0.8),
    "dark_iron": PBRMaterial(name="dark_iron", baseColorFactor=[40, 40, 42, 255], metallicFactor=0.5, roughnessFactor=0.55),
    # textures from the owner's photo IMG_4154 (assets/textures, CC BY-SA 4.0): rusty base plate, iron neck
    "rust_tex": PBRMaterial(name="rust_tex", baseColorTexture=Image.open(TEX / "bitta_ruggine.jpg"), metallicFactor=0.0,
                            roughnessFactor=0.85),
    "iron_tex": PBRMaterial(name="iron_tex", baseColorTexture=Image.open(TEX / "bitta_ferro.jpg"), metallicFactor=0.15,
                            roughnessFactor=0.45),
    "yellow_paint": PBRMaterial(name="yellow_paint", baseColorFactor=[226, 186, 28, 255], metallicFactor=0.2, roughnessFactor=0.5),
    "arm_white": PBRMaterial(name="arm_white", baseColorFactor=[236, 236, 232, 255], metallicFactor=0.1, roughnessFactor=0.4),
    "arm_red": PBRMaterial(name="arm_red", baseColorFactor=[196, 34, 30, 255], metallicFactor=0.1, roughnessFactor=0.45),
    "steel_box": PBRMaterial(name="steel_box", baseColorFactor=[150, 152, 150, 255], metallicFactor=0.5, roughnessFactor=0.45),
    "rust": PBRMaterial(name="rust", baseColorFactor=[112, 58, 34, 255], metallicFactor=0.3, roughnessFactor=0.85),
    "painted_iron": PBRMaterial(name="painted_iron", baseColorFactor=[34, 38, 44, 255], metallicFactor=0.4, roughnessFactor=0.35),
    "rust_wood": PBRMaterial(name="rust_wood", baseColorFactor=[110, 66, 40, 255], metallicFactor=0.1, roughnessFactor=0.7),
    "glass_top": PBRMaterial(name="glass_top", baseColorFactor=[60, 70, 72, 255], metallicFactor=0.2, roughnessFactor=0.1),
}


# ----------------------------------------------------------------------------- generated textures (bars of Via
# Vittorio Emanuele, owner's photos IMG_4229-4232)
from PIL import ImageDraw, ImageFont  # noqa: E402

FONT_DIR = Path("/usr/share/fonts/truetype/liberation")


def _font(name, size):
    try:
        return ImageFont.truetype(str(FONT_DIR / name), size)
    except OSError:
        return ImageFont.load_default()


def _woven(rgb, n=128):
    """resin chair weave: small basket-weave cells, darker gaps"""
    rnd = np.random.default_rng(3)
    a = np.zeros((n, n, 3), np.float32)
    c = 8
    for y in range(n):
        for x in range(n):
            cx, cy = x // c, y // c
            hor = (cx + cy) % 2 == 0
            t = ((x % c) / c) if hor else ((y % c) / c)
            v = 0.72 + 0.28 * math.sin(math.pi * t)
            gap = (x % c == 0) or (y % c == 0)
            a[y, x] = np.array(rgb) * (0.55 if gap else v)
    a += rnd.normal(0, 4, a.shape)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def _mosaic(n=256):
    """round table top: marble-like mosaic of pale beige, sage and grey tiles (IMG_4230)"""
    rnd = np.random.default_rng(7)
    im = Image.new("RGB", (n, n), (120, 112, 100))
    d = ImageDraw.Draw(im)
    pal = [(214, 204, 182), (196, 186, 160), (178, 186, 164), (206, 200, 192), (222, 214, 196), (160, 166, 150)]
    s = 14
    for y in range(0, n, s):
        for x in range(0, n, s):
            col = pal[rnd.integers(len(pal))]
            j = rnd.integers(-12, 12, 3)
            d.rectangle([x + 1, y + 1, x + s - 2, y + s - 2], fill=tuple(int(np.clip(c + k, 0, 255)) for c, k in zip(col, j)))
    d.ellipse([3, 3, n - 4, n - 4], outline=(70, 62, 52), width=6)
    return im


def _fabric_text(text, w=1024, h=256, size=110, color=(46, 36, 30), bg=(217, 198, 162)):
    """canopy front: beige canvas with the name in dark italics (IMG_4232)"""
    im = Image.new("RGB", (w, h), bg)
    d = ImageDraw.Draw(im)
    rnd = np.random.default_rng(len(text))
    for _ in range(4000):
        x, y = rnd.integers(0, w), rnd.integers(0, h)
        k = int(rnd.integers(-10, 10))
        d.point((x, y), fill=tuple(int(np.clip(c + k, 0, 255)) for c in bg))
    f = _font("LiberationSerif-BoldItalic.ttf", size)
    tw = d.textlength(text, font=f)
    d.text(((w - tw) / 2, h * 0.32), text, font=f, fill=color)
    return im


def _sign_cipollina(w=256, h=384):
    """hanging wooden sign: 1835 / BAR CIPOLLINA, cream letters on dark wood (IMG_4232)"""
    rnd = np.random.default_rng(5)
    a = np.zeros((h, w, 3), np.float32)
    for y in range(h):
        a[y, :] = np.array([92, 62, 40]) * (0.85 + 0.15 * math.sin(y * 0.21 + math.sin(y * 0.05) * 3))
    a += rnd.normal(0, 5, a.shape)
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    d.rectangle([6, 6, w - 7, h - 7], outline=(222, 206, 170), width=5)
    f1, f2 = _font("LiberationSerif-Bold.ttf", 70), _font("LiberationSerif-Bold.ttf", 44)
    for txt, f, y in (("1835", f1, 40), ("BAR", f2, 150), ("CIPOLLINA", f2, 215)):
        tw = d.textlength(txt, font=f)
        d.text(((w - tw) / 2, y), txt, font=f, fill=(232, 218, 186))
    return im.rotate(0)


def _leaves(tint=(1.0, 1.0, 1.0)):
    im = Image.open(Path(__file__).resolve().parent.parent.parent / "client" / "public" / "textures" / "ficus_foglie.png").convert("RGBA")
    a = np.asarray(im).astype(np.float32)
    a[..., :3] *= np.array(tint, np.float32)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))



def _sign_keep_right(n=256):
    """Italian 'passaggio obbligatorio a destra' (Fig. II 82/b): blue disc, white rim, white arrow down to the right;
    transparent outside the disc (IMG_4345)"""
    from PIL import Image, ImageDraw
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([2, 2, n - 3, n - 3], fill=(240, 240, 236, 255))
    d.ellipse([10, 10, n - 11, n - 11], fill=(24, 74, 160, 255))
    c, w = n / 2, n * 0.075
    a = (c - n * 0.2, c - n * 0.2); b = (c + n * 0.16, c + n * 0.16)
    d.line([a, b], fill=(245, 245, 242, 255), width=int(2 * w))
    t = n * 0.2                                       # arrow head at the lower right
    d.polygon([(c + n * 0.27, c + n * 0.27), (c + n * 0.27 - 2 * t, c + n * 0.27), (c + n * 0.27, c + n * 0.27 - 2 * t)],
              fill=(245, 245, 242, 255))
    return im


def _granite_speckle(n=512):
    """speckled grey granite (IMG_4349): light grey ground, grains of black mica, dark grey and white quartz a few
    millimetres across (the texture covers 0.6 m)"""
    from PIL import Image, ImageFilter
    rng = np.random.default_rng(21)
    a = np.full((n, n, 3), 172.0) + rng.normal(0, 6, (n, n, 1))
    for colour, count, r in (((40, 40, 42), 2600, (1.0, 2.6)), ((105, 104, 102), 3200, (1.0, 3.0)),
                             ((222, 220, 214), 1800, (1.0, 2.2)), ((150, 140, 128), 1500, (1.0, 2.5))):
        for _ in range(count):
            x, y = rng.integers(0, n, 2); rr = rng.uniform(*r)
            x0, x1, y0, y1 = int(x - rr), int(x + rr) + 1, int(y - rr), int(y + rr) + 1
            yy, xx = np.mgrid[y0:y1, x0:x1]
            m_ = (xx - x) ** 2 + (yy - y) ** 2 <= rr * rr
            a[yy[m_] % n, xx[m_] % n] = colour
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.5))
    return im


def _wood_weathered(n=512):
    """weathered bench boards (IMG_4349): grey-brown, the grain in long streaks along the board, darker joints"""
    from PIL import Image, ImageFilter
    rng = np.random.default_rng(8)
    rows = np.cumsum(rng.normal(0, 1, n)) * 0.6
    base = np.array([132, 120, 104], float)
    a = np.empty((n, n, 3))
    for y in range(n):
        streak = 1 + 0.08 * np.sin(np.arange(n) * 0.02 + rows[y]) + rng.normal(0, 0.035, n)
        a[y] = base[None, :] * streak[:, None] * (0.92 + 0.08 * np.sin(y * 0.9 + rows[y]))
    for _ in range(40):                                       # dark checks and knots
        x, y = rng.integers(0, n, 2); L_ = rng.integers(20, 120)
        a[y % n, x:x + L_] *= 0.7
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6))



def _trachyte_blocks(n=512):
    """the crane's pedestal on Molo Tagliafico (owner's video IMG_4361): pinkish-brown trachyte, porous, in squared
    blocks (courses 0.33 m, the texture covers 1 m)"""
    from PIL import Image, ImageFilter
    rng = np.random.default_rng(4361)
    a = np.zeros((n, n, 3)) + np.array([176, 140, 124], float) + rng.normal(0, 7, (n, n, 1))
    for _ in range(2600):                                    # pores
        x, y = rng.integers(0, n, 2); r = rng.uniform(1, 3.5)
        yy, xx = np.ogrid[-4:5, -4:5]
        m_ = xx * xx + yy * yy <= r * r
        a[(y + np.nonzero(m_)[0] - 4) % n, (x + np.nonzero(m_)[1] - 4) % n] *= 0.72
    course = n // 3
    for k in range(3):
        a[k * course:k * course + 3] *= 0.6                  # bed joints
        off = (k % 2) * n // 4
        for j in range(2):
            x = (off + j * n // 2) % n
            a[k * course:(k + 1) * course, x:x + 3] *= 0.6    # head joints, staggered
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7))


def _planks_white(n=256):
    """the prefab cabin of the moorers (IMG_4361): white horizontal planks, 0.12 m, with shadow lines"""
    from PIL import Image
    a = np.full((n, n, 3), 236.0)
    for k in range(0, n, n // 8):
        a[k:k + 3] = 186
    return Image.fromarray(a.astype(np.uint8))


def _louvres_brown(n=256):
    """brown louvered shutter (IMG_4361)"""
    from PIL import Image
    a = np.full((n, n, 3), (110, 74, 44), float)
    for k in range(0, n, 16):
        a[k:k + 5] *= 0.62
    a[:, :10] *= 0.8; a[:, -10:] *= 0.8
    return Image.fromarray(a.astype(np.uint8))


def _flag_it(w=240, h=160):
    from PIL import Image
    a = np.zeros((h, w, 3), np.uint8)
    a[:, :w // 3] = (0, 140, 70); a[:, w // 3:2 * w // 3] = (244, 244, 240); a[:, 2 * w // 3:] = (205, 33, 42)
    return Image.fromarray(a)

def _stripes_yb(n=256, k=8):
    """yellow and black diagonal stripes of a painted kerb nose"""
    from PIL import Image
    a = np.zeros((n, n, 3), np.uint8)
    yy, xx = np.mgrid[0:n, 0:n]
    band = ((xx + yy) // (n // k)) % 2 == 0
    a[band] = (222, 184, 30); a[~band] = (28, 28, 26)
    return Image.fromarray(a)

MATERIALS.update({
    "concrete_pot": PBRMaterial(name="concrete_pot", baseColorFactor=[184, 180, 170, 255], metallicFactor=0.0, roughnessFactor=0.95),
    "concrete_bench": PBRMaterial(name="concrete_bench", baseColorFactor=[196, 192, 184, 255], metallicFactor=0.0, roughnessFactor=0.9),
    "sign_keep_right": PBRMaterial(name="sign_keep_right", baseColorTexture=_sign_keep_right(), alphaMode="MASK", alphaCutoff=0.5,
                                   metallicFactor=0.0, roughnessFactor=0.6, doubleSided=True),
    "stripes_yb": PBRMaterial(name="stripes_yb", baseColorTexture=_stripes_yb(), metallicFactor=0.0, roughnessFactor=0.7),
    "wood_weathered": PBRMaterial(name="wood_weathered", baseColorTexture=_wood_weathered(), metallicFactor=0.0, roughnessFactor=0.9),
    "canvas_brown": PBRMaterial(name="canvas_brown", baseColorFactor=[70, 58, 48, 255], metallicFactor=0.0, roughnessFactor=0.9, doubleSided=True),
    "alu_light": PBRMaterial(name="alu_light", baseColorFactor=[188, 190, 190, 255], metallicFactor=0.6, roughnessFactor=0.4),
    "textilene_grey": PBRMaterial(name="textilene_grey", baseColorFactor=[92, 94, 96, 255], metallicFactor=0.0, roughnessFactor=0.85, doubleSided=True),
    "table_beige": PBRMaterial(name="table_beige", baseColorFactor=[214, 200, 172, 255], metallicFactor=0.0, roughnessFactor=0.6),
    "planter_black": PBRMaterial(name="planter_black", baseColorFactor=[38, 38, 40, 255], metallicFactor=0.1, roughnessFactor=0.7),
    "chalkboard": PBRMaterial(name="chalkboard", baseColorFactor=[34, 38, 36, 255], metallicFactor=0.0, roughnessFactor=0.9),
    "chalk": PBRMaterial(name="chalk", baseColorFactor=[226, 224, 214, 255], metallicFactor=0.0, roughnessFactor=0.9),
    "silver_iron": PBRMaterial(name="silver_iron", baseColorFactor=[176, 178, 176, 255], metallicFactor=0.55, roughnessFactor=0.45),
    "banner_napoleone": PBRMaterial(name="banner_napoleone", baseColorTexture=_fabric_text("Bar Napoleone", w=1024, h=512, size=120,
                                    color=(236, 234, 228), bg=(96, 98, 102)), metallicFactor=0.0, roughnessFactor=0.9, doubleSided=True),
    "steel_satin": PBRMaterial(name="steel_satin", baseColorFactor=[196, 198, 200, 255], metallicFactor=0.8, roughnessFactor=0.3),
    "trachyte_blocks": PBRMaterial(name="trachyte_blocks", baseColorTexture=_trachyte_blocks(), metallicFactor=0.0, roughnessFactor=0.95),
    "iron_grey": PBRMaterial(name="iron_grey", baseColorFactor=[104, 108, 108, 255], metallicFactor=0.55, roughnessFactor=0.55),
    "iron_black": PBRMaterial(name="iron_black", baseColorFactor=[40, 42, 42, 255], metallicFactor=0.5, roughnessFactor=0.55),
    "kerb_yellow": PBRMaterial(name="kerb_yellow", baseColorFactor=[220, 196, 96, 255], metallicFactor=0.0, roughnessFactor=0.85),
    "plank_white": PBRMaterial(name="plank_white", baseColorTexture=_planks_white(), metallicFactor=0.0, roughnessFactor=0.8),
    "shutter_brown": PBRMaterial(name="shutter_brown", baseColorTexture=_louvres_brown(), metallicFactor=0.0, roughnessFactor=0.7),
    "sign_ormeggiatori": PBRMaterial(name="sign_ormeggiatori", baseColorTexture=_fabric_text("ORMEGGIATORI", w=1024, h=192, size=120,
                                     color=(240, 240, 236), bg=(58, 60, 62)), metallicFactor=0.0, roughnessFactor=0.6, doubleSided=True),
    "flag_it": PBRMaterial(name="flag_it", baseColorTexture=_flag_it(), metallicFactor=0.0, roughnessFactor=0.9, doubleSided=True),
    "bin_green": PBRMaterial(name="bin_green", baseColorFactor=[44, 104, 60, 255], metallicFactor=0.0, roughnessFactor=0.6),
    "bin_blue": PBRMaterial(name="bin_blue", baseColorFactor=[38, 74, 150, 255], metallicFactor=0.0, roughnessFactor=0.6),
    "bin_beige": PBRMaterial(name="bin_beige", baseColorFactor=[214, 198, 160, 255], metallicFactor=0.0, roughnessFactor=0.6),
    "bin_grey": PBRMaterial(name="bin_grey", baseColorFactor=[70, 72, 74, 255], metallicFactor=0.0, roughnessFactor=0.6),
    "lifebuoy": PBRMaterial(name="lifebuoy", baseColorFactor=[220, 110, 60, 255], metallicFactor=0.0, roughnessFactor=0.7),
    "granite_speckle": PBRMaterial(name="granite_speckle", baseColorTexture=_granite_speckle(), metallicFactor=0.0, roughnessFactor=0.8),
    "pole_grey": PBRMaterial(name="pole_grey", baseColorFactor=[150, 154, 156, 255], metallicFactor=0.5, roughnessFactor=0.45),
    "palm_leaf": PBRMaterial(name="palm_leaf", baseColorFactor=[74, 104, 52, 255], metallicFactor=0.0, roughnessFactor=0.8, doubleSided=True),
})
MATERIALS.update({
    "resin_black": PBRMaterial(name="resin_black", baseColorTexture=_woven((52, 52, 54)), metallicFactor=0.0, roughnessFactor=0.6),
    "resin_beige": PBRMaterial(name="resin_beige", baseColorTexture=_woven((178, 164, 146)), metallicFactor=0.0, roughnessFactor=0.65),
    "mosaic_top": PBRMaterial(name="mosaic_top", baseColorTexture=_mosaic(), metallicFactor=0.0, roughnessFactor=0.35),
    "bamboo": PBRMaterial(name="bamboo", baseColorFactor=[196, 166, 112, 255], metallicFactor=0.0, roughnessFactor=0.5),
    "canvas_beige": PBRMaterial(name="canvas_beige", baseColorFactor=[198, 176, 138, 255], metallicFactor=0.0, roughnessFactor=0.9,
                                doubleSided=True),
    "parasol_canvas": PBRMaterial(name="parasol_canvas", baseColorFactor=[226, 218, 198, 255], metallicFactor=0.0,
                                  roughnessFactor=0.9, doubleSided=True),
    "frame_grey": PBRMaterial(name="frame_grey", baseColorFactor=[52, 54, 56, 255], metallicFactor=0.5, roughnessFactor=0.5),
    "glass_clear": PBRMaterial(name="glass_clear", baseColorFactor=[200, 215, 220, 60], metallicFactor=0.1, roughnessFactor=0.05,
                               alphaMode="BLEND", doubleSided=True),
    "warm_bulb": PBRMaterial(name="warm_bulb", baseColorFactor=[255, 236, 180, 255], emissiveFactor=[1.0, 0.85, 0.5],
                             metallicFactor=0.0, roughnessFactor=0.5),
    "text_caffetteria": PBRMaterial(name="text_caffetteria", baseColorTexture=_fabric_text("Caffetteria"), metallicFactor=0.0,
                                    roughnessFactor=0.9, doubleSided=True),
    "text_bar": PBRMaterial(name="text_bar", baseColorTexture=_fabric_text("Bar Cipollina dal 1835", size=76), metallicFactor=0.0,
                            roughnessFactor=0.9, doubleSided=True),
    "text_pasticceria": PBRMaterial(name="text_pasticceria", baseColorTexture=_fabric_text("Pasticceria Gelateria", size=80),
                                    metallicFactor=0.0, roughnessFactor=0.9, doubleSided=True),
    "sign_cipollina": PBRMaterial(name="sign_cipollina", baseColorTexture=_sign_cipollina(), metallicFactor=0.0, roughnessFactor=0.7,
                                  doubleSided=True),
    "leaves": PBRMaterial(name="leaves", baseColorTexture=_leaves(), alphaMode="MASK", alphaCutoff=0.5, doubleSided=True,
                          metallicFactor=0.0, roughnessFactor=0.8),
    "leaves_variegated": PBRMaterial(name="leaves_variegated", baseColorTexture=_leaves((1.25, 1.3, 1.0)), alphaMode="MASK",
                                     alphaCutoff=0.5, doubleSided=True, metallicFactor=0.0, roughnessFactor=0.8),
    "pot_black": PBRMaterial(name="pot_black", baseColorFactor=[36, 36, 36, 255], metallicFactor=0.0, roughnessFactor=0.7),
    "wood_pole": PBRMaterial(name="wood_pole", baseColorFactor=[132, 92, 58, 255], metallicFactor=0.0, roughnessFactor=0.6),
    "trunk": PBRMaterial(name="trunk", baseColorFactor=[150, 136, 112, 255], metallicFactor=0.0, roughnessFactor=0.85),
})


# ----------------------------------------------------------------------------- geometry helpers

# Level of detail: 1.0 for the full model, lower for the light "_lo" copy used beyond 35 m (client props.ts).
LOD = 1.0


def _n(v, lo):
    return max(lo, int(round(v * LOD)))


def lathe(profile, seg=32, mod=None, cap_top=True, cap_bottom=True) -> trimesh.Trimesh:
    seg = _n(seg, 6)
    """Surface of revolution around +Y. profile: [(radius, y), ...] bottom to top.
    mod(theta, y) -> radius multiplier (flutes, lobes)."""
    prof = np.asarray(profile, float)
    th = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    verts = []
    for r, y in prof:
        for t in th:
            k = mod(t, y) if mod else 1.0
            verts.append((r * k * math.cos(t), y, r * k * math.sin(t)))
    faces = []
    n = len(prof)
    for i in range(n - 1):
        for j in range(seg):
            a, b = i * seg + j, i * seg + (j + 1) % seg
            c, d = a + seg, b + seg
            faces += [(a, c, b), (b, c, d)]
    verts = list(verts)
    if cap_bottom and prof[0][0] > 1e-4:
        verts.append((0, prof[0][1], 0))
        ci = len(verts) - 1
        faces += [(ci, j, (j + 1) % seg) for j in range(seg)]
    if cap_top and prof[-1][0] > 1e-4:
        verts.append((0, prof[-1][1], 0))
        ci = len(verts) - 1
        base = (n - 1) * seg
        faces += [(ci, base + (j + 1) % seg, base + j) for j in range(seg)]
    m = trimesh.Trimesh(np.array(verts), np.array(faces), process=True)
    m.fix_normals()
    return m


def tube(points, radius, sides=8, radius_end=None) -> trimesh.Trimesh:
    """Tube along a 3D polyline (parallel-transport frames), optional taper."""
    sides = _n(sides, 3)
    if LOD < 1 and len(points) > 6:
        points = list(points)[::2] + ([points[-1]] if (len(points) - 1) % 2 else [])
    P = np.asarray(points, float)
    n = len(P)
    radii = np.linspace(radius, radius if radius_end is None else radius_end, n)
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
    ref = np.array([0, 0, 1.0]) if abs(T[0][2]) < 0.9 else np.array([1.0, 0, 0])
    N = np.cross(T[0], ref); N /= np.linalg.norm(N)
    verts, faces = [], []
    for i in range(n):
        if i > 0:
            v = np.cross(T[i - 1], T[i])
            s = np.linalg.norm(v)
            if s > 1e-8:
                v /= s
                ang = math.atan2(s, np.dot(T[i - 1], T[i]))
                N = N * math.cos(ang) + np.cross(v, N) * math.sin(ang) + v * np.dot(v, N) * (1 - math.cos(ang))
        B = np.cross(T[i], N)
        for k in range(sides):
            a = 2 * math.pi * k / sides
            verts.append(P[i] + radii[i] * (math.cos(a) * N + math.sin(a) * B))
    for i in range(n - 1):
        for k in range(sides):
            a, b = i * sides + k, i * sides + (k + 1) % sides
            faces += [(a, b, a + sides), (b, b + sides, a + sides)]
    verts.append(P[0]); verts.append(P[-1])
    s0, s1 = len(verts) - 2, len(verts) - 1
    faces += [(s0, (k + 1) % sides, k) for k in range(sides)]
    last = (n - 1) * sides
    faces += [(s1, last + k, last + (k + 1) % sides) for k in range(sides)]
    m = trimesh.Trimesh(np.array(verts), np.array(faces), process=True)
    m.fix_normals()
    return m


def spline(ctrl, samples=24):
    """Catmull-Rom through control points."""
    C = np.asarray(ctrl, float)
    C = np.vstack([C[0] * 2 - C[1], C, C[-1] * 2 - C[-2]])
    out = []
    for i in range(1, len(C) - 2):
        p0, p1, p2, p3 = C[i - 1], C[i], C[i + 1], C[i + 2]
        for t in np.linspace(0, 1, max(2, samples // (len(C) - 3)), endpoint=False):
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(C[-2])
    return np.array(out)


def box(sx, sy, sz, at=(0, 0, 0), rot_y=0.0) -> trimesh.Trimesh:
    m = trimesh.creation.box((sx, sy, sz))
    if rot_y:
        m.apply_transform(trimesh.transformations.rotation_matrix(rot_y, [0, 1, 0]))
    m.apply_translation(at)
    return m


def disc(r, thick, at, axis="y", seg=24) -> trimesh.Trimesh:
    seg = _n(seg, 6)
    m = trimesh.creation.cylinder(radius=r, height=thick, sections=seg)
    if axis == "y":
        m.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [1, 0, 0]))
    elif axis == "x":
        m.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [0, 1, 0]))
    m.apply_translation(at)
    return m


def volute(cx, cy, r0, turns=1.4, start=0.0, sign=1, n=40):
    """Spiral in the XY plane winding inwards (scrollwork)."""
    pts = []
    for i in range(n):
        t = i / (n - 1)
        a = start + sign * t * turns * 2 * math.pi
        r = r0 * (1 - 0.75 * t)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a), 0))
    return pts


class Model:
    def __init__(self):
        self.parts: dict[str, list[trimesh.Trimesh]] = {}

    def add(self, mat: str, *meshes):
        self.parts.setdefault(mat, []).extend(meshes)

    def rotated_copy(self, angle):
        m = Model()
        R = trimesh.transformations.rotation_matrix(angle, [0, 1, 0])
        for k, v in self.parts.items():
            m.parts[k] = [x.copy().apply_transform(R) for x in v]
        return m

    def merge(self, other: "Model"):
        for k, v in other.parts.items():
            self.add(k, *v)

    def save(self, name: str) -> dict:
        scene = trimesh.Scene()
        tris = 0
        for mat, meshes in self.parts.items():
            material = MATERIALS[mat]
            if getattr(material, "baseColorTexture", None) is not None:
                # textured: the mesh's own UVs (metadata "uv": signs, mosaics) or planar UVs per face along its
                # main axis, 0.3 m per tile
                vs, fs, uvs, off = [], [], [], 0
                for mm in meshes:
                    if "uv" in mm.metadata:
                        v, f, uv = mm.vertices, mm.faces, np.asarray(mm.metadata["uv"], float)
                    else:
                        c = mm.copy()
                        c.unmerge_vertices()
                        v, f = c.vertices, c.faces
                        ax = np.argmax(np.abs(c.face_normals), axis=1)
                        uv = np.zeros((len(v), 2))
                        for k, a in enumerate(ax):
                            i = f[k]
                            uv[i] = v[i][:, [1, 2]] if a == 0 else (v[i][:, [0, 2]] if a == 1 else v[i][:, [0, 1]])
                        uv = uv / mm.metadata.get("tile", 0.3)
                    vs.append(np.asarray(v)); fs.append(np.asarray(f) + off); uvs.append(uv); off += len(v)
                m = trimesh.Trimesh(np.vstack(vs), np.vstack(fs), process=False)
                m.visual = trimesh.visual.TextureVisuals(uv=np.vstack(uvs), material=material)
            else:
                m = trimesh.util.concatenate(meshes)
                m.visual = trimesh.visual.TextureVisuals(material=material)
            scene.add_geometry(m, node_name=f"{name}_{mat}", geom_name=f"{name}_{mat}")
            tris += len(m.faces)
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / f"{name}.glb").write_bytes(scene.export(file_type="glb"))
        lo, hi = scene.bounds
        return {"name": name, "triangles": tris, "size_m": [round(float(v), 2) for v in (hi - lo)]}


# ----------------------------------------------------------------------------- shared parts

def flutes(n=16, depth=0.07):
    return lambda t, y: 1 + depth * math.cos(n * t)


def acanthus(y0, y1, n=8, depth=0.12):
    def f(t, y):
        if y0 <= y <= y1:
            w = math.sin(math.pi * (y - y0) / (y1 - y0))
            return 1 + depth * w * (0.5 + 0.5 * math.cos(n * t))
        return 1.0
    return f


def bell_lamp(m: Model, x, y_bottom, z, r=0.34, h=0.39):
    """Cast-iron shade as in the photos: rounded cylindrical head, trumpet flare to a wide skirt with a
    small lip, flat diffuser underneath."""
    k = h / 0.39
    prof = [(r, 0), (r * 1.015, 0.012 * k), (r * 0.97, 0.028 * k), (r * 0.8, 0.05 * k), (r * 0.59, 0.085 * k),
            (r * 0.47, 0.12 * k), (r * 0.43, 0.17 * k), (r * 0.43, 0.22 * k), (r * 0.41, 0.25 * k), (r * 0.35, 0.29 * k),
            (r * 0.25, 0.32 * k), (r * 0.15, 0.34 * k), (r * 0.09, 0.36 * k), (r * 0.1, 0.38 * k), (0.0, h)]
    shade = lathe(prof, seg=32)
    shade.apply_translation((x, y_bottom, z))
    m.add("cast_iron", shade)
    m.add("lamp_light", disc(r * 0.9, 0.02, (x, y_bottom + 0.02, z)))
    m.add("cast_iron", lathe([(0.03, h), (0.04, h + 0.03), (0.02, h + 0.07), (0.0, h + 0.08)], seg=10).apply_translation((x, y_bottom, z)))


def ornate_base(m: Model, kind="round"):
    """Cast-iron column base: moulded foot, fluted drum, acanthus bulb (photo 14)."""
    prof = [(0.34, 0), (0.34, 0.1), (0.29, 0.15), (0.29, 0.2), (0.24, 0.26), (0.19, 0.33), (0.18, 0.68), (0.21, 0.72),
            (0.25, 0.8), (0.26, 0.95), (0.22, 1.08), (0.15, 1.16), (0.17, 1.2), (0.22, 1.32), (0.23, 1.45), (0.17, 1.56),
            (0.1, 1.64), (0.11, 1.7), (0.085, 1.74)]

    def mod(t, y):
        k = 1.0
        if 0.33 < y < 0.68:
            k *= 1 + 0.05 * math.cos(20 * t)
        if 0.78 < y < 1.06 or 1.22 < y < 1.5:
            k *= acanthus(0.78, 1.5, n=10, depth=0.2)(t, y)
            k *= 1 + 0.03 * math.cos(40 * t)
        return k
    m.add("cast_iron", lathe(prof, seg=48, mod=mod))
    return 1.74


def fluted_shaft(m: Model, y0, y1, r0=0.085, r1=0.065, rings=()):
    m.add("cast_iron", lathe([(r0, y0), (r1, y1)], seg=40, mod=flutes(16, 0.06), cap_top=False, cap_bottom=False))
    for y in rings:
        m.add("cast_iron", lathe([(r1 * 1.05, y - 0.05), (r1 * 1.45, y - 0.02), (r1 * 1.45, y + 0.03), (r1 * 1.05, y + 0.06)], seg=24))


def cage(m: Model, y0, y1, r=0.11, n=4):
    """Thin decorative rods around the stem between the arms' collars (photos 1, 11)."""
    for k in range(n):
        a = k * 2 * math.pi / n + math.pi / n
        pts = spline([(r * 0.5 * math.cos(a), y0, r * 0.5 * math.sin(a)), (r * math.cos(a), (y0 * 2 + y1) / 3, r * math.sin(a)),
                      (r * math.cos(a), (y0 + y1 * 2) / 3, r * math.sin(a)), (r * 0.5 * math.cos(a), y1, r * 0.5 * math.sin(a))], 16)
        m.add("cast_iron", tube(pts, 0.012, 5))


def finial(m: Model, y, height=0.5):
    """Ring, ball and spike (photos 1, 11)."""
    m.add("cast_iron", lathe([(0.0, y), (0.06, y + 0.01), (0.06, y + 0.04), (0.04, y + 0.05), (0.07, y + 0.08),
                              (0.105, y + 0.14), (0.08, y + 0.21), (0.03, y + 0.24), (0.035, y + 0.25), (0.012, y + height),
                              (0.0, y + height + 0.02)], seg=20))


def scroll_arm(m: Model, angle, ya, reach, lamp_drop=0.12, rosette=True, radius=0.028, root_drop=0.55):
    """Arm as in photos 1 and 11, in its plane (x outwards), then rotated by `angle` around Y:
    a vertical root bar beside the stem (pendant drop below), a large round arc over the top coming
    down on the outer side to the lamp, and an inner spiral ending in a rosette."""
    a = Model()
    x0 = 0.11
    rc = (reach - x0) / 2
    cx, cy = x0 + rc, ya + 0.12
    a.add("cast_iron", tube([(x0, ya - root_drop, 0), (x0, cy, 0)], radius * 0.9, 8))
    a.add("cast_iron", lathe([(0.0, -0.1), (0.025, -0.07), (0.03, -0.03), (0.02, 0.0)], seg=10).apply_translation((x0, ya - root_drop, 0)))
    arc = [(cx - rc * math.cos(t), cy + rc * math.sin(t), 0) for t in np.linspace(0, math.pi, 28)]
    arc += [(reach + 0.004, cy - 0.12, 0), (reach, cy - 0.3, 0)]
    a.add("cast_iron", tube(arc, radius, 9))
    for t in (0.3, 0.62, 0.8):  # leaf bosses along the arc
        bx, by = cx - rc * math.cos(t * math.pi), cy + rc * math.sin(t * math.pi)
        boss = trimesh.creation.icosphere(1, radius * 1.25); boss.apply_translation((bx, by, 0)); a.add("cast_iron", boss)
    inner = spline([(x0, ya - 0.18, 0), (x0 + rc * 0.55, ya - 0.25, 0), (x0 + rc * 1.35, ya - 0.12, 0), (x0 + rc * 1.6, ya + 0.05, 0),
                    (cx + rc * 0.35, cy + rc * 0.3, 0), (cx, cy + rc * 0.42, 0), (cx - rc * 0.3, cy + rc * 0.15, 0),
                    (cx - rc * 0.15, cy - rc * 0.1, 0), (cx + rc * 0.05, cy, 0)], 60)
    a.add("cast_iron", tube(inner, radius * 0.55, 6))
    if rosette:
        a.add("cast_iron", disc(rc * 0.32, 0.03, (cx - 0.02, cy + 0.02, 0), axis="z", seg=18))
        a.add("cast_iron", disc(rc * 0.17, 0.06, (cx - 0.02, cy + 0.02, 0), axis="z", seg=12))
    hook_y = cy - 0.3
    a.add("cast_iron", lathe([(0.0, -0.02), (0.03, 0.0), (0.035, 0.03), (0.0, 0.06)], seg=10).apply_translation((reach, hook_y - 0.04, 0)))
    a.add("cast_iron", tube([(reach, hook_y, 0), (reach, hook_y - lamp_drop, 0)], 0.016, 6))
    bell_lamp(a, reach, hook_y - lamp_drop - 0.42, 0, r=0.37, h=0.42)
    m.merge(a.rotated_copy(angle))


# ----------------------------------------------------------------------------- assets

def lamp_lungomare_double() -> Model:
    """Photo 1: tall waterfront lamp, square pedestal, two scroll arms, central finial. ~7.4 m."""
    m = Model()
    m.add("cast_iron", box(0.66, 0.1, 0.66, (0, 0.05, 0)), box(0.5, 0.84, 0.5, (0, 0.52, 0)),
          box(0.6, 0.06, 0.6, (0, 0.97, 0)), box(0.66, 0.05, 0.66, (0, 1.02, 0)))
    for s in (-1, 1):  # recessed panels on the pedestal
        m.add("cast_iron", box(0.36, 0.55, 0.02, (0, 0.55, s * 0.255)), box(0.02, 0.55, 0.36, (s * 0.255, 0.55, 0)))
    base = [(0.2, 1.045), (0.22, 1.09), (0.17, 1.14), (0.24, 1.36), (0.25, 1.55), (0.18, 1.74), (0.1, 1.9), (0.13, 1.95),
            (0.13, 2.02), (0.095, 2.06)]
    m.add("cast_iron", lathe(base, seg=44, mod=acanthus(1.14, 1.8, n=8, depth=0.14)))
    fluted_shaft(m, 2.06, 5.4, 0.095, 0.07, rings=(3.1, 5.4))
    m.add("cast_iron", lathe([(0.06, 5.45), (0.05, 6.85)], seg=16, cap_top=False, cap_bottom=False))
    for y in (5.85, 6.35, 6.8):
        m.add("cast_iron", lathe([(0.05, y - 0.03), (0.075, y), (0.075, y + 0.04), (0.05, y + 0.07)], seg=16))
    finial(m, 6.87, 0.55)
    for ang in (0.0, math.pi):
        scroll_arm(m, ang, 6.4, 0.95, lamp_drop=0.1, radius=0.03, root_drop=0.85)
    return m


def lamp_lungomare_swan() -> Model:
    """Photos 5, 9, 10: lamp along the tree row: ornate base, fluted shaft, one swan-neck arm with a
    scroll, bell lamp hanging forward (-Z). ~5.6 m."""
    m = Model()
    top = ornate_base(m)
    fluted_shaft(m, top, 4.7, 0.085, 0.065, rings=(2.8, 4.7))
    neck = spline([(0, 4.7, 0), (0, 5.05, 0), (0, 5.3, -0.15), (0, 5.42, -0.45), (0, 5.4, -0.8), (0, 5.3, -1.08),
                   (0, 5.16, -1.16), (0, 5.06, -1.1), (0, 5.08, -1.0), (0, 5.15, -1.02)], 60)
    m.add("cast_iron", tube(neck, 0.032, 9, radius_end=0.022))
    curl = [(p[2], p[1], 0) for p in volute(-0.32, 5.12, 0.11, turns=1.3, start=math.pi * 0.5, sign=1)]
    curl = [(0, y, x) for x, y, _ in curl]
    m.add("cast_iron", tube(curl, 0.014, 6))
    m.add("cast_iron", tube([(0, 5.22, -1.05), (0, 5.0, -1.05)], 0.015, 6))
    bell_lamp(m, 0, 4.62, -1.05, r=0.3, h=0.36)
    return m


def lamp_piazza_four() -> Model:
    """Photos 10, 11, 14, 16: square lamp, big acanthus base, four scroll arms, central finial. ~6.4 m."""
    m = Model()
    top = ornate_base(m)
    fluted_shaft(m, top, 4.6, 0.085, 0.065, rings=(3.0, 4.6))
    m.add("cast_iron", lathe([(0.055, 4.65), (0.045, 5.75)], seg=16, cap_top=False, cap_bottom=False))
    for y in (4.95, 5.35, 5.7):
        m.add("cast_iron", lathe([(0.045, y - 0.03), (0.07, y), (0.07, y + 0.04), (0.045, y + 0.07)], seg=16))
    finial(m, 5.77, 0.5)
    for k in range(4):
        big = k % 2 == 0
        scroll_arm(m, k * math.pi / 2, 5.35 if big else 5.05, 0.95 if big else 0.72, lamp_drop=0.08 if big else 0.06,
                   radius=0.03 if big else 0.026, root_drop=0.7 if big else 0.55)
    return m


def lamp_quay_lantern() -> Model:
    """Photos 3, 4: quay lamp with two upright glass lanterns on a scrolled crossbar. ~4.2 m."""
    m = Model()
    m.add("cast_iron", lathe([(0.2, 0), (0.2, 0.08), (0.15, 0.12), (0.13, 0.5), (0.16, 0.56), (0.1, 0.7), (0.07, 0.75)], seg=32,
                             mod=lambda t, y: 1 + (0.06 * math.cos(12 * t) if 0.12 < y < 0.5 else 0)))
    fluted_shaft(m, 0.75, 3.35, 0.07, 0.055, rings=(1.6, 3.35))
    for s in (-1, 1):
        arm = spline([(0, 3.2, 0), (s * 0.2, 3.36, 0), (s * 0.38, 3.42, 0), (s * 0.45, 3.4, 0)], 20)
        m.add("cast_iron", tube(arm, 0.02, 6))
        m.add("cast_iron", tube(volute(s * 0.18, 3.25, 0.08, 1.2, math.pi, -s), 0.012, 5))
        x = s * 0.45
        m.add("cast_iron", lathe([(0.06, 3.4), (0.1, 3.44), (0.1, 3.47)], seg=6))
        glass = lathe([(0.1, 3.47), (0.15, 3.55), (0.17, 3.85), (0.12, 3.92)], seg=6, cap_bottom=False, cap_top=False)
        glass.apply_translation((x, 0, 0)); m.add("lamp_light", glass)
        for k in range(6):  # lantern frame ribs
            a = k * math.pi / 3
            rib = [(x + 0.15 * math.cos(a), 3.55, 0.15 * math.sin(a)), (x + 0.17 * math.cos(a), 3.85, 0.17 * math.sin(a))]
            m.add("cast_iron", tube(rib, 0.008, 4))
        roof = lathe([(0.2, 3.92), (0.17, 3.98), (0.07, 4.08), (0.03, 4.12), (0.02, 4.2), (0, 4.22)], seg=6)
        roof.apply_translation((x, 0, 0)); m.add("cast_iron", roof)
    finial(m, 3.42, 0.3)
    return m


def bin_cast_iron() -> Model:
    """Photo 8: cylindrical cast-iron litter bin with ribbed body and domed lid with a knob. ~1.2 m."""
    m = Model()
    body = [(0.27, 0), (0.3, 0.03), (0.28, 0.07), (0.27, 0.12), (0.27, 0.78), (0.3, 0.82), (0.3, 0.86)]
    m.add("cast_iron", lathe(body, seg=48, mod=lambda t, y: 1 + (0.035 * math.cos(24 * t) if 0.12 < y < 0.78 else 0)))
    m.add("cast_iron", lathe([(0.28, 0.44), (0.3, 0.46), (0.3, 0.5), (0.28, 0.52)], seg=32))
    lid = [(0.36, 0.86), (0.36, 0.9), (0.33, 0.93), (0.27, 0.99), (0.19, 1.04), (0.1, 1.08), (0.05, 1.1), (0.04, 1.15),
           (0.06, 1.17), (0.05, 1.2), (0.0, 1.21)]
    m.add("cast_iron", lathe(lid, seg=40, mod=lambda t, y: 1 + (0.03 * math.cos(16 * t) if 0.93 < y < 1.06 else 0)))
    return m


def granite_cube() -> Model:
    """Photos 9, 10: light granite cube seats/bollards along the tree row. 0.42 m."""
    m = Model()
    m.add("granite", box(0.42, 0.4, 0.42, (0, 0.2, 0)), box(0.4, 0.02, 0.4, (0, 0.41, 0)))
    return m


def bollard_quay() -> Model:
    """Photos 3, 4: cast-iron quay post with a ball top and a ring for the chain. ~0.95 m."""
    m = Model()
    m.add("cast_iron", lathe([(0.1, 0), (0.1, 0.05), (0.075, 0.09), (0.065, 0.78), (0.085, 0.8), (0.085, 0.84), (0.05, 0.86),
                              (0.07, 0.9), (0.06, 0.95), (0.0, 0.97)], seg=20))
    for s in (-1, 1):
        ring = trimesh.creation.torus(0.035, 0.008, major_sections=12, minor_sections=6)
        ring.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [0, 1, 0]))
        ring.apply_translation((s * 0.075, 0.8, 0))
        m.add("cast_iron", ring)
    return m


def bitta() -> Model:
    """Owner's photo IMG_4154 (lungomare): cast-iron mushroom mooring bitt on the granite quay edge. Rusty square
    base plate ~0.42 x 0.38 m with four bolt holes, short round neck, dark painted cap, oval in plan (wider along
    the quay edge, local x). ~0.42 m tall."""
    m = Model()
    # base: a low plate with sloping sides and bolt bosses at the corners
    m.add("rust_tex", box(0.44, 0.06, 0.40, (0, 0.03, 0)), box(0.40, 0.05, 0.36, (0, 0.085, 0)))
    for sx in (-1, 1):
        for sz in (-1, 1):
            m.add("dark_iron", lathe([(0.025, 0.095), (0.025, 0.11), (0.0, 0.112)], seg=8).apply_translation((sx * 0.14, 0, sz * 0.125)))
    # neck: slightly flared at the foot
    m.add("iron_tex", lathe([(0.11, 0.10), (0.085, 0.14), (0.08, 0.26), (0.09, 0.28)], seg=24, cap_top=False, cap_bottom=False))
    # cap: flattened dome, oval
    cap = lathe([(0.09, 0.26), (0.17, 0.275), (0.2, 0.31), (0.195, 0.35), (0.16, 0.39), (0.09, 0.415), (0.0, 0.42)], seg=32)
    cap.apply_scale([1.2, 1.0, 0.9])
    m.add("iron_tex", cap)
    return m


def barrier_yellow() -> Model:
    """Owner's photos IMG_4225, 4226 (ferry berth): painted yellow steel tube barrier, two legs and two rails,
    1.6 m long along local x, 1.0 m tall."""
    m = Model()
    L, H, r = 1.6, 1.0, 0.03
    m.add("yellow_paint", tube([(0, 0, 0), (0, H - 0.08, 0), (0.08, H, 0), (L - 0.08, H, 0), (L, H - 0.08, 0), (L, 0, 0)], r, 10),
          tube([(0, 0.5, 0), (L, 0.5, 0)], r * 0.8, 8))
    for x in (0, L):
        m.add("dark_iron", lathe([(0.06, 0), (0.06, 0.012), (0.0, 0.014)], seg=10).apply_translation((x, 0, 0)))
    return m


def barrier_arm() -> Model:
    """Owner's photos IMG_4223, 4225 (ferry berth): road barrier, a steel cabinet with the drive and a white arm with
    red bands, 6.6 m along local x at 0.95 m, resting on a forked post at the far end."""
    m = Model()
    m.add("steel_box", box(0.36, 0.95, 0.30, (0, 0.475, 0)), box(0.42, 0.04, 0.36, (0, 0.97, 0)))
    m.add("dark_iron", box(0.40, 0.03, 0.34, (0, 0.015, 0)))
    L, y = 6.6, 0.98
    m.add("arm_white", box(L, 0.07, 0.05, (L / 2 + 0.2, y, 0.2)))
    for k in range(int(L / 0.8)):
        m.add("arm_red", box(0.3, 0.072, 0.052, (0.6 + k * 0.8, y, 0.2)))
    m.add("dark_iron", box(0.12, 0.12, 0.10, (0.2, y, 0.2)))          # hub on the cabinet's side
    # forked rest post at the far end
    m.add("yellow_paint", tube([(L + 0.15, 0, 0.2), (L + 0.15, y - 0.06, 0.2)], 0.035, 10))
    for dz in (-0.06, 0.06):
        m.add("yellow_paint", tube([(L + 0.15, y - 0.06, 0.2), (L + 0.15, y + 0.08, 0.2 + dz)], 0.012, 6))
    return m



# ----------------------------------------------------------------------------- bars of Via Vittorio Emanuele
# (owner's photos IMG_4229-4232, December 2026)

def uv_quad(p0, p1, p2, p3, uv=((0, 0), (1, 0), (1, 1), (0, 1))) -> trimesh.Trimesh:
    """a quad with its own UVs (p0..p3 counter-clockwise seen from the front)"""
    m = trimesh.Trimesh(np.array([p0, p1, p2, p3], float), [[0, 1, 2], [0, 2, 3]], process=False)
    m.metadata["uv"] = np.array(uv, float)
    return m


def _resin_chair(mat) -> Model:
    m = Model()
    seat = box(0.46, 0.05, 0.44, (0, 0.45, 0))
    back = box(0.46, 0.42, 0.04, (0, 0.7, -0.21))
    back.apply_transform(trimesh.transformations.rotation_matrix(-0.12, [1, 0, 0], [0, 0.48, -0.21]))
    m.add(mat, seat, back)
    for sx in (-1, 1):
        m.add(mat, box(0.05, 0.05, 0.42, (sx * 0.235, 0.66, -0.01)), box(0.04, 0.2, 0.04, (sx * 0.235, 0.56, 0.17)))
        for sz in (-1, 1):
            leg = tube([(sx * 0.2, 0.44, sz * 0.18), (sx * 0.23, 0.0, sz * 0.21)], 0.02, 8)
            m.add(mat, leg)
    for mm in m.parts[mat]:
        mm.metadata["tile"] = 0.12
    return m


def chair_resin_black() -> Model:
    """IMG_4232: black woven-resin armchair of Bar Cipollina (seat 0.45 m)."""
    return _resin_chair("resin_black")


def chair_resin_beige() -> Model:
    """IMG_4229, 4230: beige woven-resin armchair of the cafe with the umbrellas (Via Vittorio Emanuele 4-8)."""
    return _resin_chair("resin_beige")


def table_mosaic() -> Model:
    """IMG_4229, 4230: round table 0.7 m with a pale mosaic top on curved bamboo legs, a napkin holder."""
    m = Model()
    top = lathe([(0.0, 0.715), (0.35, 0.715), (0.35, 0.745), (0.0, 0.745)], seg=32)
    m.add("bamboo", top)
    disc = trimesh.creation.cylinder(radius=0.345, height=0.004, sections=32)
    disc.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [1, 0, 0]))
    disc.apply_translation((0, 0.748, 0))
    v = disc.vertices
    disc.metadata["uv"] = np.c_[v[:, 0] / 0.7 + 0.5, v[:, 2] / 0.7 + 0.5]
    m.add("mosaic_top", disc)
    for k in range(4):
        a = k * math.pi / 2 + math.pi / 4
        c, s_ = math.cos(a), math.sin(a)
        m.add("bamboo", tube([(c * 0.24, 0.71, s_ * 0.24), (c * 0.3, 0.4, s_ * 0.3), (c * 0.26, 0.0, s_ * 0.26)], 0.018, 8))
        for y in (0.2, 0.5):
            m.add("bamboo", lathe([(0.022, y - 0.012), (0.026, y), (0.022, y + 0.012)], seg=8, cap_top=False, cap_bottom=False)
                  .apply_translation((c * (0.29 if y < 0.3 else 0.29), 0, s_ * 0.29)))
    m.add("bamboo", tube([(0.28, 0.25, 0), (0, 0.25, 0.28), (-0.28, 0.25, 0), (0, 0.25, -0.28), (0.28, 0.25, 0)], 0.012, 6))
    m.add("dark_iron", box(0.1, 0.11, 0.06, (0.08, 0.8, 0.05)))
    return m


def table_black() -> Model:
    """IMG_4232: Bar Cipollina's round black table 0.6 m on a pedestal with a cross foot, a napkin holder."""
    m = Model()
    m.add("black_steel", lathe([(0.0, 0.72), (0.3, 0.72), (0.3, 0.75), (0.0, 0.75)], seg=28),
          lathe([(0.04, 0.05), (0.035, 0.72), (0.0, 0.72)], seg=12))
    for a in (0, math.pi / 2):
        m.add("black_steel", box(0.6, 0.04, 0.07, (0, 0.03, 0), rot_y=a))
    m.add("dark_iron", box(0.1, 0.11, 0.06, (0.06, 0.805, 0.04)))
    return m


def parasol_large() -> Model:
    """IMG_4229, 4230: large square cafe umbrella 3.4 m, beige canvas with a valance, wooden pole on a round base.
    Origin at the foot of the pole."""
    m = Model()
    S, ye, ya = 1.7, 2.35, 2.95
    c = [(-S, ye, -S), (S, ye, -S), (S, ye, S), (-S, ye, S)]
    apex = (0, ya, 0)
    for i in range(4):
        a, b = c[i], c[(i + 1) % 4]
        m.add("parasol_canvas", trimesh.Trimesh([a, b, apex], [[0, 1, 2], [0, 2, 1]], process=False))
        m.add("parasol_canvas", trimesh.Trimesh([a, b, (b[0], ye - 0.24, b[2]), (a[0], ye - 0.24, a[2])],
                                                [[0, 1, 2], [0, 2, 3], [0, 2, 1], [0, 3, 2]], process=False))
        m.add("wood_pole", tube([(0, 2.25, 0), (a[0] * 0.98, ye - 0.02, a[2] * 0.98)], 0.015, 6))
    m.add("wood_pole", tube([(0, 0.0, 0), (0, ya + 0.12, 0)], 0.028, 10),
          lathe([(0.03, ya + 0.08), (0.06, ya + 0.14), (0.0, ya + 0.2)], seg=10))
    m.add("dark_iron", lathe([(0.0, 0.0), (0.32, 0.0), (0.3, 0.06), (0.06, 0.09), (0.0, 0.09)], seg=20))
    return m


def bench_black_metal() -> Model:
    """IMG_4230, 4231: black metal bench, 1.5 m, perforated seat and back in a diamond pattern."""
    m = Model()
    L = 1.5
    m.add("black_steel", box(L, 0.03, 0.42, (0, 0.44, 0)))
    back = box(L, 0.42, 0.03, (0, 0.72, -0.2))
    back.apply_transform(trimesh.transformations.rotation_matrix(-0.15, [1, 0, 0], [0, 0.5, -0.2]))
    m.add("black_steel", back)
    for x in (-L / 2 + 0.06, L / 2 - 0.06):
        m.add("black_steel", box(0.05, 0.44, 0.05, (x, 0.22, 0.17)), box(0.05, 0.9, 0.05, (x, 0.45, -0.19)),
              box(0.05, 0.04, 0.42, (x, 0.64, 0.0)))
    return m


def _leaf_ball(mat, cx, cy, cz, rx, ry, rz, n, size, seed_=1):
    """foliage: n leaf-textured cards on an ellipsoid"""
    rnd = np.random.default_rng(seed_)
    out = []
    for _ in range(n):
        d = rnd.normal(size=3)
        d /= np.linalg.norm(d)
        p = np.array([cx + d[0] * rx, cy + d[1] * ry, cz + d[2] * rz])
        q = trimesh.creation.box((size, size, 0.001))
        R = trimesh.transformations.random_rotation_matrix(rnd.random(3))
        q.apply_transform(R)
        q.apply_translation(p)
        quad = uv_quad(*q.vertices[[0, 4, 6, 2]])     # the -z face of the flat box: a full card
        out.append(quad)
    return out


def _pot(r_top=0.3, r_bot=0.22, h=0.5):
    return lathe([(0.0, 0.0), (r_bot, 0.0), (r_top, h), (r_top + 0.02, h), (r_top + 0.02, h - 0.04), (0.0, h - 0.04)], seg=24)


def pot_topiary() -> Model:
    """IMG_4231, 4232: ficus clipped as a ball on a braided trunk, in a round black pot (1.7 m)."""
    m = Model()
    m.add("pot_black", _pot(0.26, 0.19, 0.48))
    for k in range(3):
        a = k * 2 * math.pi / 3
        m.add("trunk", tube([(math.cos(a + t * 6) * 0.03, 0.4 + t * 0.95, math.sin(a + t * 6) * 0.03) for t in np.linspace(0, 1, 9)],
                            0.018, 6))
    m.add("leaves", *_leaf_ball("leaves", 0, 1.5, 0, 0.36, 0.32, 0.36, 70, 0.32, 3))
    return m


def pot_ficus_variegated() -> Model:
    """IMG_4232: variegated ficus tree (light green and cream leaves) in a big round black pot at Bar Cipollina, 2.6 m."""
    m = Model()
    m.add("pot_black", _pot(0.34, 0.25, 0.58))
    for k, (dx, dz) in enumerate(((0.04, 0.0), (-0.03, 0.03), (0.0, -0.04))):
        m.add("trunk", tube([(dx * (1 - t * 0.5) + math.sin(t * 5 + k) * 0.02, 0.5 + t * 1.3, dz + math.cos(t * 5 + k) * 0.02)
                             for t in np.linspace(0, 1, 8)], 0.03 - k * 0.005, 6))
    m.add("leaves_variegated", *_leaf_ball("leaves_variegated", 0, 2.1, 0, 0.75, 0.55, 0.7, 170, 0.38, 5))
    return m


def planter_rect_ficus() -> Model:
    """IMG_4230, 4231: long black planter with a bushy ficus benjamina, 1.6 m."""
    m = Model()
    m.add("pot_black", box(1.0, 0.36, 0.42, (0, 0.18, 0)), box(1.06, 0.04, 0.48, (0, 0.36, 0)), box(1.08, 0.04, 0.5, (0, 0.02, 0)))
    m.add("trunk", tube([(0, 0.34, 0), (0.05, 0.8, 0.02)], 0.03, 6), tube([(0.1, 0.34, 0.05), (-0.1, 0.9, -0.03)], 0.025, 6))
    m.add("leaves", *_leaf_ball("leaves", 0, 1.05, 0, 0.55, 0.45, 0.4, 120, 0.34, 7))
    return m


def sign_cipollina() -> Model:
    """IMG_4232: the wooden sign of Bar Cipollina ("1835 BAR CIPOLLINA") hanging from a wrought-iron bracket.
    Origin on the wall at the bracket's foot, the sign out along +z (local), 0.55 x 0.82 m."""
    m = Model()
    zc, y0, y1, w = 0.55, -0.95, -0.13, 0.27
    for x in (-0.024, 0.024):      # both faces of the board
        sgn = 1 if x > 0 else -1
        m.add("sign_cipollina", uv_quad((x, y0, zc - w), (x, y0, zc + w), (x, y1, zc + w), (x, y1, zc - w),
                                        uv=((1, 0), (0, 0), (0, 1), (1, 1)))
              if sgn > 0 else uv_quad((x, y0, zc + w), (x, y0, zc - w), (x, y1, zc - w), (x, y1, zc + w),
                                      uv=((1, 0), (0, 0), (0, 1), (1, 1))))
    m.add("rust_wood", box(0.035, 0.84, 0.58, (0, (y0 + y1) / 2, zc)))
    m.add("dark_iron", tube([(0, 0.0, 0.0), (0, 0.0, 0.9)], 0.015, 6), tube([(0, -0.35, 0.0), (0, 0.0, 0.45)], 0.012, 6))
    for zz in (zc - 0.2, zc + 0.2):
        m.add("dark_iron", tube([(0, 0.0, zz), (0, y1, zz)], 0.006, 4))
    m.add("dark_iron", trimesh.creation.torus(0.07, 0.008, major_sections=14, minor_sections=4)
          .apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [0, 1, 0])).apply_translation((0, -0.15, 0.2)))
    return m


def canopy_cipollina() -> Model:
    """IMG_4231, 4232: the outdoor room of Bar Cipollina: dark steel posts and beams, three barrel-vaulted beige
    canopies with their names on the front ("Caffetteria" 6 m, "Bar Cipollina dal 1835" and "Pasticceria
    Gelateria" 3.2 m each), glass walls on the two narrow bays, fairy lights under the front. Local x along the
    street (from the east end), z out from the facade (0) to the street (4.3), origin at the east corner on the wall."""
    m = Model()
    D, H, R = 4.3, 2.55, 0.62
    xs = [0.0, 6.0, 9.2, 12.4]
    for x in xs:
        for z in (0.12, D):
            m.add("frame_grey", box(0.09, H, 0.09, (x, H / 2, z)))
        m.add("frame_grey", box(0.07, 0.12, D, (x, H - 0.06, D / 2)))
    m.add("frame_grey", box(xs[-1], 0.14, 0.08, (xs[-1] / 2, H - 0.07, D)), box(xs[-1], 0.1, 0.08, (xs[-1] / 2, H - 0.05, 0.12)))
    texts = ["text_caffetteria", "text_bar", "text_pasticceria"]
    for k in range(3):
        x0, x1 = xs[k] + 0.04, xs[k + 1] - 0.04
        w, cx = x1 - x0, (x0 + x1) / 2
        prof = [(cx + (w / 2) * math.cos(t), H + R * math.sin(t)) for t in np.linspace(math.pi, 0, 17)]
        # the vault: the arch swept from the wall to 0.15 m past the front
        for (ax, ay), (bx, by) in zip(prof[:-1], prof[1:]):
            m.add("canvas_beige", trimesh.Trimesh([(ax, ay, 0.0), (bx, by, 0.0), (bx, by, D + 0.15), (ax, ay, D + 0.15)],
                                                  [[0, 2, 1], [0, 3, 2], [0, 1, 2], [0, 2, 3]], process=False))
        # the front: the name in the arch, a fan of triangles with UVs from position
        vs = [(cx, H, D + 0.16)] + [(px, py, D + 0.16) for px, py in prof]
        fs = [[0, i + 1, i] for i in range(1, len(prof))]
        tm = trimesh.Trimesh(vs, fs + [[0, i, i + 1] for i in range(1, len(prof))], process=False)
        v = np.array(vs)
        tm.metadata["uv"] = np.c_[(v[:, 0] - x0) / w, (v[:, 1] - H) / R * 0.95 + 0.02]
        m.add(texts[k], tm)
        # valance under the beam
        m.add("canvas_beige", box(w, 0.22, 0.02, (cx, H - 0.2, D + 0.06)))
        if k > 0:            # glass walls of the narrow bays (front) with a thin frame
            m.add("glass_clear", box(w - 0.1, H - 0.35, 0.01, (cx, (H - 0.35) / 2 + 0.08, D)))
            m.add("frame_grey", box(w, 0.05, 0.05, (cx, 0.08, D)), box(0.04, H - 0.3, 0.04, (cx, (H - 0.3) / 2 + 0.08, D)))
    m.add("glass_clear", box(0.01, H - 0.35, D - 0.3, (xs[-1], (H - 0.35) / 2 + 0.08, D / 2 + 0.05)))
    # fairy lights hanging under the front beam of the big bay
    for i in range(46):
        x = 0.2 + i * 0.125
        drop = 0.25 + 0.35 * ((i * 7) % 5) / 4
        m.add("dark_iron", tube([(x, H - 0.12, D - 0.03), (x, H - 0.12 - drop, D - 0.03)], 0.003, 3))
        m.add("warm_bulb", trimesh.creation.icosphere(0, 0.018).apply_translation((x, H - 0.12 - drop, D - 0.03)))
    return m


def gazebo() -> Model:
    """Photos 7, 13-16: square café gazebo, black steel frame with scrollwork frieze, pyramid canvas
    roof with an iron finial. 4 x 4 m, eaves 2.5 m."""
    m = Model()
    S, H, F = 4.0, 2.45, 0.32  # size, post height, frieze height
    h = S / 2 - 0.04
    for sx in (-1, 1):
        for sz in (-1, 1):
            m.add("black_steel", box(0.08, H + F, 0.08, (sx * h, (H + F) / 2, sz * h)))
    for y in (H, H + F):
        for s in (-1, 1):
            m.add("black_steel", box(S, 0.07, 0.07, (0, y, s * h)), box(0.07, 0.07, S, (s * h, y, 0)))
    # frieze: vertical bars and scroll motifs (photo 14: "fleur" scrolls between bars)
    for side in range(4):
        R = trimesh.transformations.rotation_matrix(side * math.pi / 2, [0, 1, 0])
        part = Model()
        for i in range(4):
            x0 = -h + (i + 0.5) * (S / 4)
            part.add("black_steel", box(0.05, F, 0.05, (-h + i * S / 4, H + F / 2, h)))
            for s in (-1, 1):
                v = volute(x0 + s * 0.16, H + F * 0.55, 0.09, 1.1, math.pi / 2 * (1 - s), s)
                part.add("black_steel", tube([(x, y, h) for x, y, _ in v], 0.009, 5))
            part.add("black_steel", tube([(x0 - 0.4, H + 0.04, h), (x0, H + F - 0.05, h), (x0 + 0.4, H + 0.04, h)], 0.01, 5))
        for k, v in part.parts.items():
            m.add(k, *[x.copy().apply_transform(R) for x in v])
    # canvas: slightly concave pyramid with a short valance
    apex = (0, 4.05, 0)
    rows = 8
    verts, faces = [], []
    corners = [(-S / 2 - 0.05, H + F, -S / 2 - 0.05), (S / 2 + 0.05, H + F, -S / 2 - 0.05), (S / 2 + 0.05, H + F, S / 2 + 0.05),
               (-S / 2 - 0.05, H + F, S / 2 + 0.05)]
    for c in range(4):
        a, b = np.array(corners[c]), np.array(corners[(c + 1) % 4])
        base = len(verts)
        for i in range(rows + 1):
            t = i / rows
            sag = 0.18 * math.sin(math.pi * t) * (1 - t)
            for j in range(rows + 1 - i):
                u = j / rows
                p = a * (1 - t - u) + b * u + np.array(apex) * t
                p = p - np.array([0, sag, 0])
                verts.append(p)
        idx = lambda i, j: base + sum(rows + 1 - k for k in range(i)) + j
        for i in range(rows):
            for j in range(rows - i):
                faces.append((idx(i, j), idx(i, j + 1), idx(i + 1, j)))
                if j < rows - i - 1:
                    faces.append((idx(i, j + 1), idx(i + 1, j + 1), idx(i + 1, j)))
    roof = trimesh.Trimesh(np.array(verts), np.array(faces), process=True)
    roof.fix_normals()
    m.add("canvas", roof)
    for s in (-1, 1):
        m.add("canvas", box(S + 0.1, 0.14, 0.01, (0, H + F - 0.07, s * (S / 2 + 0.05))), box(0.01, 0.14, S + 0.1, (s * (S / 2 + 0.05), H + F - 0.07, 0)))
    m.add("black_steel", tube([(0, 4.0, 0), (0, 4.45, 0)], 0.015, 6))
    for s in (-1, 1):
        m.add("black_steel", tube([(x, y, 0) for x, y, _ in volute(s * 0.07, 4.25, 0.07, 1.2, math.pi / 2 * (1 + s), -s)], 0.008, 5))
    return m


def cafe_table() -> Model:
    """Photos 13, 14: square black table with a glass top."""
    m = Model()
    m.add("rattan", box(0.06, 0.7, 0.06, (0, 0.35, 0)), box(0.5, 0.03, 0.5, (0, 0.02, 0)))
    m.add("glass_top", box(0.75, 0.02, 0.75, (0, 0.73, 0)))
    m.add("rattan", box(0.78, 0.04, 0.78, (0, 0.7, 0)))
    return m


def cafe_chair() -> Model:
    """Photos 13, 14: black woven-plastic armchair."""
    m = Model()
    m.add("rattan", box(0.5, 0.05, 0.48, (0, 0.45, 0)), box(0.5, 0.42, 0.04, (0, 0.68, 0.23)))
    for sx in (-1, 1):
        m.add("rattan", box(0.04, 0.45, 0.04, (sx * 0.22, 0.225, -0.2)), box(0.04, 0.45, 0.04, (sx * 0.22, 0.225, 0.2)),
              box(0.04, 0.22, 0.46, (sx * 0.24, 0.58, 0)))
    return m


def monument_carlo_emanuele() -> Model:
    """Photos 4078-4079 (close-ups) and 7, 15, 16: monument to Carlo Emanuele III.
    Low round stone basin; lower pedestal in cream plaster with chamfered corners, corner pilasters,
    a marble inscription plaque on each face and a projecting moulded cornice; upper block in ochre
    sandstone, tapering, with a seated white marble figure on each front corner of the cornice;
    standing statue group on top. Figures are simplified: a faithful version needs photogrammetry."""
    m = Model()
    # basin: low curb ring (about 0.45 m) on a stone step, measured diameter about 6.6 m
    m.add("granite", lathe([(3.3, 0), (3.32, 0.05), (3.32, 0.42), (3.26, 0.47), (3.02, 0.47), (2.98, 0.42), (2.98, 0.1)], seg=96,
                           cap_bottom=False, cap_top=False))
    m.add("granite", disc(3.0, 0.1, (0, 0.05, 0), seg=96))
    plaster = "marble"  # cream plaster: light, matte (reuses the marble colour, slightly rough)
    m.add(plaster, box(2.7, 0.55, 2.7, (0, 0.38, 0)), box(2.5, 0.12, 2.5, (0, 0.71, 0)))
    # die: square with chamfered corners and pilasters, 2.3 m wide, 2.6 m tall
    W, H0, H1 = 2.3, 0.77, 3.37
    # octagonal die: square faces with chamfered corners (8-sided prism, flats facing the axes)
    r_oct = (W / 2) / math.cos(math.pi / 8)
    core = lathe([(r_oct, H0), (r_oct, H1)], seg=8)
    core.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 8, [0, 1, 0]))
    for sx in (-1, 1):
        for sz in (-1, 1):
            a = math.atan2(sz, sx)
            for k in (-1, 1):  # pilasters either side of each chamfer
                ang = a + k * 0.32
                m.add(plaster, box(0.2, H1 - H0, 0.2, (math.cos(ang) * W * 0.62, (H0 + H1) / 2, math.sin(ang) * W * 0.62), rot_y=-ang))
    m.add(plaster, core)
    for s in (-1, 1):
        m.add("marble", box(1.05, 1.55, 0.04, (0, 2.05, s * (W / 2 + 0.03))), box(0.04, 1.55, 1.05, (s * (W / 2 + 0.03), 2.05, 0)))
    # projecting cornice
    m.add(plaster, box(2.6, 0.12, 2.6, (0, 3.43, 0)), box(2.8, 0.16, 2.8, (0, 3.57, 0)), box(2.65, 0.08, 2.65, (0, 3.69, 0)))
    # upper block: ochre sandstone, tapering, with a moulded top
    st = "sandstone"
    m.add(st, lathe([(1.25, 3.73), (1.25, 3.85), (1.1, 3.95), (1.02, 4.85), (1.12, 4.98), (1.2, 5.1), (1.08, 5.2)], seg=4,
                    mod=None).apply_transform(trimesh.transformations.rotation_matrix(math.pi / 4, [0, 1, 0])))
    # seated figures on the front corners of the cornice (photo 4078: one each side of the ochre block)
    for sx in (-1, 1):
        seat = Model()
        seat.add("marble", lathe([(0.34, 0), (0.32, 0.35), (0.25, 0.5), (0.22, 0.85), (0.15, 0.97), (0.0, 0.99)], seg=18,
                                 mod=lambda t, y: 1 + 0.12 * math.cos(2 * t)))
        h = trimesh.creation.icosphere(2, 0.12); h.apply_translation((0, 1.1, 0)); seat.add("marble", h)
        seat.add("marble", tube(spline([(0.0, 0.35, -0.12), (0.0, 0.33, -0.42), (0.0, 0.05, -0.5)], 8), 0.085, 7))
        S2 = trimesh.transformations.scale_matrix(1.3)
        for k, v in seat.parts.items():
            m.add(k, *[x.copy().apply_transform(S2).apply_translation((sx * 1.12, 3.77, -1.0)) for x in v])
    # standing statue group on top (about 2.6 m): figure in a long cloak, a lower figure / trophy at its feet
    fig = Model()
    fig.add("marble", box(0.9, 0.12, 0.9, (0, 0.06, 0)))
    fig.add("marble", lathe([(0.45, 0.12), (0.42, 0.3), (0.34, 0.85), (0.28, 1.25), (0.27, 1.45), (0.33, 1.7), (0.31, 1.95),
                             (0.19, 2.05), (0.09, 2.12), (0.0, 2.14)], seg=26, mod=lambda t, y: 1 + 0.12 * math.cos(2 * t) + 0.05 * math.cos(5 * t)))
    head = trimesh.creation.icosphere(2, 0.14); head.apply_translation((0, 2.27, 0)); fig.add("marble", head)
    fig.add("marble", tube(spline([(0.3, 1.9, 0), (0.42, 1.62, -0.1), (0.46, 1.4, -0.3), (0.5, 1.44, -0.5)], 12), 0.075, 8, 0.055))
    fig.add("marble", tube(spline([(-0.3, 1.9, 0), (-0.36, 1.6, 0.05), (-0.33, 1.3, 0.12)], 10), 0.075, 8, 0.06))
    low = trimesh.creation.icosphere(2, 0.32); low.apply_scale((1.3, 0.8, 0.9)); low.apply_translation((0.25, 0.42, -0.3))
    fig.add("marble", low)
    for k, v in fig.parts.items():
        m.add(k, *[x.copy().apply_translation((0, 5.2, 0)) for x in v])
    return m


def lamp_wall_bracket() -> Model:
    """Photos 4080, 4083-4085: wall lantern on a scrolled cast-iron bracket with a bell lamp.
    Origin on the wall at the bracket plate, bracket along -Z (out of the wall)."""
    m = Model()
    m.add("cast_iron", box(0.12, 0.42, 0.03, (0, -0.05, -0.015)))
    m.add("cast_iron", tube([(0, 0.12, -0.02), (0, 0.12, -0.78)], 0.022, 8))
    m.add("cast_iron", tube(spline([(0, -0.24, -0.02), (0, -0.12, -0.25), (0, 0.04, -0.5), (0, 0.11, -0.66)], 20), 0.016, 6))
    for cz, r in ((-0.22, 0.09), (-0.46, 0.07)):
        v = [(0, y, x) for x, y, _ in volute(cz, 0.0, r, 1.3, math.pi / 2, 1)]
        m.add("cast_iron", tube(v, 0.01, 5))
    m.add("cast_iron", lathe([(0.0, -0.06), (0.03, -0.04), (0.035, 0.0), (0.0, 0.03)], seg=10).apply_translation((0, 0.12, -0.8)))
    m.add("cast_iron", tube([(0, 0.1, -0.8), (0, -0.05, -0.8)], 0.012, 5))
    bell_lamp(m, 0, -0.45, -0.8, r=0.27, h=0.36)
    return m


def lamp_wall_lantern() -> Model:
    """Photo own:own-ce23d3e1f5f6 (the contributor): the old town's wall lantern. A square lantern, wider at the top,
    with a pyramid roof, a cap and a finial; the glass on four curled supports over a pendant knob at the end of a
    straight bar; under the bar a cast-iron scroll with a rosette, on a long plate on the wall. Proportions from
    the photo (lantern 0.85 m high, bar 0.70 m). Origin on the wall at the bar, bracket along -Z; the generic
    street lamps of the old town (build_lamps.py) hang it with the bar 3.7 m above the street."""
    m = Model()
    k = 0.0013                                    # m per pixel of the photo, the bar at y 0, the wall at x 1120

    def px(u, v):                                 # photo pixel -> model (0, y, z)
        return (0.0, (1080 - v) * k, -(1120 - u) * k)

    m.add("cast_iron", box(0.05, 0.73, 0.02, (0, -0.21, -0.01)))                   # plate
    m.add("cast_iron", tube([(0, 0, -0.02), (0, 0, -0.70)], 0.013, 8))             # bar
    for u in (810, 1015):                                                          # the bar's hangers
        m.add("cast_iron", tube([px(u, 1078), px(u, 1112)], 0.008, 5))
    scroll = [(1115, 1385), (1010, 1388), (905, 1330), (868, 1245), (900, 1160), (975, 1118), (1050, 1140),
              (1085, 1215), (1060, 1290), (1000, 1305), (955, 1270), (965, 1225)]
    m.add("cast_iron", tube(spline([px(u, v) for u, v in scroll], 40), 0.012, 6))
    tail = [(905, 1165), (850, 1150), (790, 1130), (735, 1128), (708, 1150), (722, 1170), (745, 1160)]
    m.add("cast_iron", tube(spline([px(u, v) for u, v in tail], 24), 0.01, 6))
    leaf = [(880, 1290), (860, 1220), (870, 1150), (885, 1110)]                     # the acanthus leaf
    m.add("cast_iron", tube(spline([px(u, v) for u, v in leaf], 12), 0.014, 6, radius_end=0.004))
    m.add("cast_iron", disc(0.05, 0.03, px(985, 1250), axis="x", seg=16))          # rosette
    m.add("cast_iron", disc(0.03, 0.045, px(985, 1250), axis="x", seg=10))
    z = -0.70                                                                       # the lantern's axis
    m.add("cast_iron", lathe([(0.0, -0.085), (0.012, -0.075), (0.03, -0.04), (0.034, -0.01), (0.022, 0.02),
                              (0.03, 0.06), (0.0, 0.07)], seg=12).apply_translation((0, 0, z)))   # knob and cup

    def square(h0, a0, h1, a1):                   # a frustum of square section, half-sides a0 at h0, a1 at h1
        pts = [(sx * a, h, z + sz * a) for h, a in ((h0, a0), (h1, a1)) for sx in (-1, 1) for sz in (-1, 1)]
        return trimesh.convex.convex_hull(np.array(pts))

    g0, g1, b0, b1 = 0.15, 0.45, 0.135, 0.185     # the glass: bottom, top, half-sides
    m.add("lamp_light", square(g0, b0 - 0.008, g1, b1 - 0.008))
    m.add("cast_iron", square(g0 - 0.02, b0 + 0.005, g0, b0 + 0.005))               # bottom frame
    for sx in (-1, 1):
        for sz in (-1, 1):
            m.add("cast_iron", tube([(sx * b0, g0, z + sz * b0), (sx * b1, g1, z + sz * b1)], 0.008, 4))
            m.add("cast_iron", tube(spline([(sx * 0.02, 0.06, z + sz * 0.02), (sx * 0.06, 0.07, z + sz * 0.06),
                                            (sx * 0.08, 0.1, z + sz * 0.08), (sx * b0 * 0.95, g0, z + sz * b0 * 0.95)], 10),
                                    0.006, 4))
    m.add("cast_iron", square(g1, b1 + 0.01, g1 + 0.03, b1 + 0.01))                 # top frame
    m.add("cast_iron", square(g1 + 0.03, 0.245, g1 + 0.05, 0.235))                  # the eave
    m.add("cast_iron", square(g1 + 0.05, 0.205, g1 + 0.1, 0.2))                     # its band
    m.add("cast_iron", square(g1 + 0.1, 0.2, 0.62, 0.11))                           # the roof
    m.add("cast_iron", square(0.62, 0.1, 0.645, 0.095))
    m.add("cast_iron", lathe([(0.07, 0.0), (0.075, 0.015), (0.04, 0.035), (0.055, 0.06), (0.03, 0.085), (0.04, 0.1),
                              (0.02, 0.12), (0.0, 0.15)], seg=12).apply_translation((0, 0.645, z)))   # cap and finial
    return m


def lamp_hanging() -> Model:
    """Photos 4089, 4093, 4095, 4099: bell lamp hung from the cables over the street and the square.
    Origin at the cable (top); the lamp hangs about 0.9 m below it."""
    m = Model()
    m.add("cast_iron", tube([(0, 0, 0), (0, -0.45, 0)], 0.008, 5))
    m.add("cast_iron", lathe([(0.0, -0.5), (0.05, -0.48), (0.05, -0.44), (0.0, -0.42)], seg=10))
    bell_lamp(m, 0, -0.98, 0, r=0.28, h=0.4)
    return m


def cafe_umbrella() -> Model:
    """Photos 4097-4101: square market umbrella of the bars in Piazza della Repubblica, light grey canvas,
    about 3 m, dark pole on a cross base. Origin at the foot of the pole."""
    m = Model()
    S, H = 3.0, 2.45
    m.add("black_steel", tube([(0, 0, 0), (0, H + 0.55, 0)], 0.025, 8))
    m.add("black_steel", box(0.9, 0.05, 0.08, (0, 0.03, 0)), box(0.08, 0.05, 0.9, (0, 0.03, 0)))
    top = (0.0, H + 0.5, 0.0)
    corners = [(-S / 2, H, -S / 2), (S / 2, H, -S / 2), (S / 2, H, S / 2), (-S / 2, H, S / 2)]
    v = [top] + corners
    f = [[0, 2, 1], [0, 3, 2], [0, 4, 3], [0, 1, 4]]
    m.add("umbrella", trimesh.Trimesh(vertices=v, faces=f, process=False))
    for a, b in zip(corners, corners[1:] + corners[:1]):   # valance
        mid = ((a[0] + b[0]) / 2, H - 0.1, (a[2] + b[2]) / 2)
        sx, sz = abs(a[0] - b[0]) or 0.01, abs(a[2] - b[2]) or 0.01
        m.add("umbrella", box(sx, 0.2, sz, mid))
    for c in corners:
        m.add("black_steel", tube([(0, H - 0.6, 0), (c[0] * 0.97, H - 0.02, c[2] * 0.97)], 0.012, 5))
    return m


def cafe_chair_rattan() -> Model:
    """Photos 4098, 4100: light woven armchair of bar Tabarka, round back."""
    m = Model()
    m.add("rattan_light", lathe([(0.25, 0.42), (0.26, 0.47), (0.0, 0.47)], seg=16, cap_bottom=False))
    back = lathe([(0.27, 0.47), (0.29, 0.85), (0.27, 0.88)], seg=24, cap_top=False, cap_bottom=False)
    keep = [i for i, c in enumerate(back.triangles_center) if c[2] > -0.02]   # half ring behind the seat (+z)
    back.update_faces(keep); back.remove_unreferenced_vertices()
    m.add("rattan_light", back)
    for sx in (-1, 1):
        for sz in (-1, 1):
            m.add("black_steel", tube([(sx * 0.18, 0.0, sz * 0.18), (sx * 0.17, 0.43, sz * 0.17)], 0.012, 5))
    return m


def cafe_table_round() -> Model:
    """Photos 4098, 4100: round bistro table, dark top on a cast-iron foot."""
    m = Model()
    m.add("black_steel", lathe([(0.24, 0.0), (0.22, 0.03), (0.04, 0.06), (0.03, 0.7), (0.0, 0.7)], seg=16))
    m.add("wood_dark", lathe([(0.35, 0.7), (0.35, 0.74), (0.0, 0.74)], seg=28))
    return m


def lattice_screen() -> Model:
    """Photo 4100: wooden trellis screen of bar Tabarka's dehors, 1.8 m wide, 1.1 m high, planter at the foot.
    Origin at the foot, centred, panel in the XY plane."""
    m = Model()
    W, Hs = 1.8, 1.1
    m.add("wood_dark", box(W, 0.3, 0.32, (0, 0.15, 0)))
    for x in (-W / 2 + 0.03, W / 2 - 0.03):
        m.add("wood_dark", box(0.06, Hs, 0.06, (x, 0.3 + Hs / 2, 0)))
    m.add("wood_dark", box(W, 0.05, 0.06, (0, 0.3 + Hs, 0)))
    from shapely.geometry import LineString, box as sbox
    frame = sbox(-W / 2 + 0.03, 0.3, W / 2 - 0.03, 0.3 + Hs)
    for i in range(-14, 15):
        x0 = i * 0.2
        for sgn in (-1, 1):
            seg = LineString([(x0 - sgn * 2, 0.3 - 2), (x0 + sgn * 2, 0.3 + 2)]).intersection(frame)
            if seg.is_empty or seg.length < 0.05:
                continue
            (ax, ay), (bx, by) = list(seg.coords)[0], list(seg.coords)[-1]
            m.add("wood_dark", tube([(ax, ay, 0.0), (bx, by, 0.0)], 0.012, 4))
    return m


def _shrub(m: Model, cx, cy, cz, rx, ry, rz, seed, mat="foliage", n=14):
    """Bushy foliage: a cluster of low-poly blobs."""
    rng = np.random.default_rng(seed)
    for _ in range(n):
        r = 0.35 + 0.3 * rng.random()
        b = trimesh.creation.icosphere(subdivisions=1, radius=1.0)
        b.apply_scale((rx * r, ry * r, rz * r))
        b.apply_translation((cx + rx * (rng.random() - 0.5) * 1.2, cy + ry * (rng.random() - 0.3), cz + rz * (rng.random() - 0.5) * 1.2))
        m.add(mat if rng.random() > 0.3 else "foliage_light", b)


def planter_terracotta() -> Model:
    """Photos 4110, 4117: long terracotta trough with a shrub, in front of houses and bars."""
    m = Model()
    m.add("terracotta", lathe([(0.0, 0.0), (0.3, 0.0), (0.36, 0.32), (0.0, 0.32)], seg=4).apply_scale((1.6, 1, 0.75)))
    _shrub(m, 0, 0.75, 0, 0.45, 0.45, 0.3, 11)
    return m


def planter_barrel_cactus() -> Model:
    """Photos 4108, 4109: half barrel on short legs with prickly pears, in front of AMARSI."""
    m = Model()
    for a in range(3):
        t = a * 2 * math.pi / 3
        m.add("wood_light", box(0.06, 0.2, 0.06, (0.22 * math.cos(t), 0.1, 0.22 * math.sin(t))))
    m.add("wood_light", lathe([(0.0, 0.2), (0.27, 0.2), (0.31, 0.38), (0.3, 0.58), (0.0, 0.58)], seg=14))
    for y in (0.27, 0.52):
        m.add("cast_iron", lathe([(0.3, y - 0.02), (0.315, y), (0.3, y + 0.02)], seg=14, cap_top=False, cap_bottom=False))
    rng = np.random.default_rng(5)
    for k in range(6):   # cactus pads
        pad = trimesh.creation.icosphere(subdivisions=1, radius=1.0)
        pad.apply_scale((0.13, 0.18, 0.04))
        pad.apply_transform(trimesh.transformations.rotation_matrix(rng.random() * math.pi, [0, 1, 0]))
        pad.apply_translation(((rng.random() - 0.5) * 0.3, 0.72 + 0.25 * rng.random(), (rng.random() - 0.5) * 0.3))
        m.add("foliage_light", pad)
    return m


def planter_square_white() -> Model:
    """Photo 4107: tall square white planter with a small plant (optician, n. 18)."""
    m = Model()
    m.add("white_plastic", lathe([(0.0, 0.0), (0.16, 0.0), (0.22, 0.7), (0.0, 0.7)], seg=4).apply_transform(
        trimesh.transformations.rotation_matrix(math.pi / 4, [0, 1, 0])))
    _shrub(m, 0, 0.85, 0, 0.2, 0.18, 0.2, 3, n=8)
    return m


def cafe_chair_wood() -> Model:
    """Photos 4108, 4113: light wooden chair of bar Indere, curved back rail."""
    m = Model()
    m.add("wood_light", box(0.44, 0.04, 0.42, (0, 0.45, 0)))
    back = lathe([(0.24, 0.66), (0.24, 0.76), (0.2, 0.76), (0.2, 0.66)], seg=20, cap_top=False, cap_bottom=False)
    keep = [i for i, c in enumerate(back.triangles_center) if c[2] > 0.08]
    back.update_faces(keep); back.remove_unreferenced_vertices()
    m.add("wood_light", back)
    for sx in (-1, 1):
        for sz in (-1, 1):
            m.add("wood_light", tube([(sx * 0.19, 0.0, sz * 0.18), (sx * 0.18, 0.45, sz * 0.17)], 0.018, 5))
        m.add("wood_light", tube([(sx * 0.18, 0.45, 0.17), (sx * 0.2, 0.74, 0.19)], 0.016, 5))
    return m


def pergola_bunker() -> Model:
    """Photos 4105, 4106: dehors of the Bunker bar: black steel pergola about 5 x 3.2 m, dark canvas roof
    sloping to the front, slatted wooden screens on the sides, black planters with weeping figs in front.
    Origin at the middle of the back (against the wall), front towards -z."""
    m = Model()
    W, D, H0, H1 = 5.0, 3.2, 2.75, 2.5
    for x in (-W / 2, W / 2):
        m.add("black_steel", box(0.1, H1, 0.1, (x, H1 / 2, -D)), box(0.1, H0, 0.1, (x, H0 / 2, -0.1)))
        m.add("black_steel", box(0.1, 0.18, D, (x, (H0 + H1) / 2, -D / 2)))
    m.add("black_steel", box(W + 0.1, 0.22, 0.1, (0, H1 - 0.1, -D)))
    roof = box(W + 0.2, 0.03, D + 0.25)
    roof.apply_transform(trimesh.transformations.rotation_matrix(-math.atan2(H0 - H1, D), [1, 0, 0]))
    roof.apply_translation((0, (H0 + H1) / 2 + 0.12, -D / 2))
    m.add("canvas_dark", roof)
    m.add("canvas_dark", box(W + 0.2, 0.3, 0.02, (0, H1 - 0.05, -D - 0.12)))
    for x in (-W / 2 + 0.05, W / 2 - 0.05):            # slatted side screens
        for k in range(9):
            m.add("wood_light", box(0.03, 0.08, D - 0.3, (x, 0.35 + k * 0.17, -D / 2)))
    for k in range(5):                                   # planters with ficus along the front
        x = -W / 2 + 0.55 + k * (W - 1.1) / 4
        m.add("black_steel", box(0.9, 0.42, 0.42, (x, 0.21, -D - 0.35)))
        if k % 2 == 0:
            m.add("wood_light", tube([(x, 0.42, -D - 0.35), (x + 0.1, 2.0, -D - 0.3)], 0.025, 5))
            _shrub(m, x + 0.1, 2.1, -D - 0.3, 0.45, 0.6, 0.45, 20 + k, "foliage_light", n=10)
    return m


def planter_pot_round() -> Model:
    """Photos 4118, 4119, 4121: large round terracotta pot with a jade plant or a yucca (Piazza San Carlo)."""
    m = Model()
    m.add("terracotta", lathe([(0.0, 0.0), (0.2, 0.0), (0.22, 0.04), (0.3, 0.45), (0.33, 0.47), (0.33, 0.52), (0.0, 0.52)], seg=20))
    _shrub(m, 0, 1.0, 0, 0.42, 0.45, 0.42, 17, n=12)
    m.add("wood_light", tube([(0.0, 0.5, 0.0), (0.05, 0.9, 0.02)], 0.03, 5))
    return m


def bollard_ornate() -> Model:
    """Photo 4122: cast-iron bollard at the entrance of Via Goito, fluted shaft, leafy foot, knob top."""
    m = Model()
    prof = [(0.0, 0.0), (0.12, 0.0), (0.12, 0.05), (0.09, 0.1), (0.1, 0.18), (0.065, 0.3), (0.055, 0.32), (0.05, 0.82),
            (0.07, 0.85), (0.07, 0.9), (0.05, 0.92), (0.075, 0.98), (0.07, 1.03), (0.03, 1.08), (0.0, 1.09)]
    m.add("cast_iron", lathe(prof, seg=12))
    return m


def planter_palm() -> Model:
    """Lungomare (owner's photos IMG_4154-4155): raised square planter of a palm, 3.2 m, 0.5 m high, sides in
    porphyry slabs laid in courses, light granite cap, grass inside. Origin at the centre on the ground."""
    m = Model()
    S, H = 3.2, 0.5
    for k in range(3):                               # three courses of porphyry slabs, slightly set back joints
        y = 0.02 + k * 0.15
        m.add("porphyry_brick", box(S - 0.06, 0.14, S - 0.06, (0, y + 0.07, 0)))
    for s_ in (-1, 1):                               # granite cap, 0.3 wide, 0.08 thick
        m.add("granite", box(S + 0.04, 0.08, 0.3, (0, H + 0.0, s_ * (S / 2 - 0.13))), box(0.3, 0.08, S + 0.04, (s_ * (S / 2 - 0.13), H, 0)))
    m.add("grass", box(S - 0.56, 0.02, S - 0.56, (0, H - 0.04, 0)))
    return m


def bench_lungomare() -> Model:
    """Lungomare (IMG_4159, 4155): bench with cast-aluminium legs (seat bracket curving down into a looped foot,
    backrest post leaning back) and brown wooden boards: two on the back, two on the seat. 1.9 m long.
    Origin at the centre on the ground, the sitter faces -z."""
    m = Model()
    L = 1.9
    for sx in (-0.72, 0.72):
        foot = spline([(sx, 0.02, -0.32), (sx, 0.02, -0.05), (sx, 0.16, 0.08), (sx, 0.04, 0.24), (sx, 0.02, 0.33)], 16)
        m.add("alu_grey", tube(foot, 0.028, 6))
        m.add("alu_grey", tube(spline([(sx, 0.02, -0.28), (sx, 0.22, -0.24), (sx, 0.42, -0.22)], 10), 0.026, 6))
        m.add("alu_grey", tube([(sx, 0.42, -0.26), (sx, 0.44, 0.2)], 0.024, 6))
        m.add("alu_grey", tube(spline([(sx, 0.04, 0.22), (sx, 0.4, 0.2), (sx, 0.62, 0.26), (sx, 0.92, 0.33)], 12), 0.024, 6))
    for z, y in ((-0.12, 0.45), (0.08, 0.46)):       # seat boards
        m.add("bench_wood", box(L, 0.04, 0.14, (0, y, z)))
    for y, z in ((0.62, 0.27), (0.82, 0.31)):        # back boards, leaning back
        b = box(L, 0.14, 0.035)
        b.apply_transform(trimesh.transformations.rotation_matrix(-0.22, [1, 0, 0]))
        b.apply_translation((0, y, z))
        m.add("bench_wood", b)
    return m


def railing_segment() -> Model:
    """Lungomare (IMG_4157-4159): cast-iron railing along the road: post with octagonal foot, fluted shaft,
    collars where the two pipes cross and a round finial; one segment = post + 2.4 m of pipes along +x."""
    m = Model()
    post = [(0.0, 0.0), (0.075, 0.0), (0.075, 0.16), (0.055, 0.2), (0.042, 0.26), (0.036, 0.4), (0.05, 0.43), (0.05, 0.5),
            (0.034, 0.53), (0.032, 0.88), (0.05, 0.91), (0.05, 0.99), (0.03, 1.02), (0.042, 1.06), (0.045, 1.1), (0.03, 1.14), (0.0, 1.15)]
    m.add("cast_iron", lathe(post, seg=8))
    for y in (0.46, 0.95):
        m.add("cast_iron", tube([(0.0, y, 0.0), (2.4, y, 0.0)], 0.024, 8))
    return m


def madonna_stella_maris() -> Model:
    """Monument 'Stella Maris' on the waterfront (IMG_4195): three octagonal travertine steps, base with a black
    anchor and flowers, tall square shaft with a ship's wheel and an inscription, fluted capitals, white statue of
    the Madonna with the Child on top (simplified). About 8.5 m. Origin at the centre on the ground."""
    m = Model()
    for k, (r, h) in enumerate(((1.55, 0.2), (1.25, 0.2), (0.95, 0.2))):
        st = lathe([(r, 0), (r, h), (0, h)], seg=8)
        st.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 8, [0, 1, 0]))
        st.apply_translation((0, k * h, 0))
        m.add("travertine", st)
    m.add("travertine", box(0.95, 1.2, 0.95, (0, 0.6 + 0.6, 0)), box(1.05, 0.12, 1.05, (0, 1.86, 0)))
    m.add("travertine", box(0.8, 0.55, 0.8, (0, 2.2, 0)))
    for k in range(5):                                # flutes of the lower capital
        m.add("travertine", box(0.06, 0.5, 0.84, (-0.32 + k * 0.16, 2.2, 0)))
    m.add("travertine", box(0.62, 4.0, 0.62, (0, 2.47 + 2.0, 0)))
    m.add("travertine", box(0.8, 0.55, 0.8, (0, 6.7, 0)), box(0.9, 0.1, 0.9, (0, 7.02, 0)))
    for k in range(5):
        m.add("travertine", box(0.06, 0.5, 0.84, (-0.32 + k * 0.16, 6.7, 0)))
    # anchor on the base (front, -z) and ship's wheel on the shaft
    m.add("dark_iron", box(0.06, 0.9, 0.04, (0, 1.25, -0.5)), tube(spline([(-0.32, 0.95, -0.5), (0, 0.78, -0.5), (0.32, 0.95, -0.5)], 10), 0.035, 6))
    m.add("dark_iron", box(0.34, 0.05, 0.04, (0, 1.62, -0.5)))
    wheel = trimesh.creation.annulus(r_min=0.42, r_max=0.5, height=0.06, sections=24)
    wheel.apply_translation((0, 3.9, -0.34)); m.add("rust_wood", wheel)
    for k in range(8):
        a = k * math.pi / 4
        m.add("rust_wood", tube([(0.08 * math.cos(a), 3.9 + 0.08 * math.sin(a), -0.34), (0.68 * math.cos(a), 3.9 + 0.68 * math.sin(a), -0.34)], 0.025, 5))
    m.add("dark_iron", box(0.4, 0.5, 0.02, (0, 5.6, -0.32)))          # inscription plate
    # statue: robe, head, child on the left arm
    m.add("marble", lathe([(0.0, 7.07), (0.26, 7.07), (0.24, 7.6), (0.2, 8.1), (0.15, 8.35), (0.0, 8.4)], seg=16))
    m.add("marble", trimesh.creation.icosphere(subdivisions=2, radius=0.12).apply_translation((0, 8.5, 0)))
    m.add("marble", trimesh.creation.icosphere(subdivisions=1, radius=0.14).apply_translation((-0.17, 8.2, -0.08)))
    m.add("marble", trimesh.creation.icosphere(subdivisions=1, radius=0.07).apply_translation((-0.2, 8.4, -0.1)))
    m.add("marble", tube([(-0.2, 8.42, -0.1), (-0.26, 8.62, -0.1)], 0.025, 5))
    return m



def _fan_palm(m: Model, y0: float, seed: int, h=0.3, n=11):
    """a dwarf fan palm (Chamaerops humilis): short fibrous stems, stiff petioles, pleated fan leaves"""
    rng = np.random.default_rng(seed)
    m.add("trunk", lathe([(0.0, y0), (0.09, y0), (0.08, y0 + h * 0.5), (0.05, y0 + h), (0.0, y0 + h)], seg=8))
    for k in range(n):
        az = 2 * math.pi * k / n + rng.random() * 0.4
        el = 0.35 + 0.7 * rng.random()                 # elevation of the petiole
        L = 0.35 + 0.2 * rng.random()
        ox, oz = math.cos(az), math.sin(az)
        base = np.array((0.0, y0 + h * 0.9, 0.0))
        tip = base + L * np.array((ox * math.cos(el), math.sin(el), oz * math.cos(el)))
        m.add("trunk", tube([tuple(base), tuple(tip)], 0.008, 4))
        R = 0.24 + 0.06 * rng.random()                 # the fan: a half disc of pleats around the tip, facing out
        side = np.array((-oz, 0.0, ox)); up = np.array((-ox * math.sin(el), math.cos(el), -oz * math.sin(el)))
        out = np.array((ox * math.cos(el), math.sin(el), oz * math.cos(el)))
        verts, faces = [tuple(tip)], []
        for j in range(9):
            a = math.pi * (j / 8.0)
            d = math.cos(a) * side + math.sin(a) * (0.55 * up + 0.85 * out)
            verts.append(tuple(tip + R * d + (0.03 if j % 2 else -0.03) * up))
            if j:
                faces.append((0, j, j + 1))
        m.add("palm_leaf", trimesh.Trimesh(vertices=np.array(verts), faces=np.array(faces), process=False))


def planter_round_palm() -> Model:
    """IMG_4345, IMG_4349 (spartitraffico by Bar Napoleone): round planter of speckled concrete, a drum 0.86 m across
    with a dark band half way up and a wider bowl with a rounded rim on top, 0.62 m high; a dwarf fan palm in it.
    Origin at the centre on the ground."""
    m = Model()
    m.add("granite_speckle", lathe([(0.0, 0.0), (0.41, 0.0), (0.43, 0.02), (0.43, 0.3), (0.0, 0.3)], seg=28))
    m.add("dark_iron", lathe([(0.0, 0.3), (0.435, 0.3), (0.435, 0.36), (0.0, 0.36)], seg=28))
    m.add("granite_speckle", lathe([(0.0, 0.36), (0.44, 0.36), (0.47, 0.42), (0.49, 0.5), (0.49, 0.56), (0.47, 0.605),
                                    (0.43, 0.62), (0.39, 0.6), (0.38, 0.56), (0.0, 0.56)], seg=28))
    m.add("grass", disc(0.38, 0.02, (0, 0.56, 0), seg=20))
    _fan_palm(m, 0.57, seed=43)
    return m


def bench_stone_block() -> Model:
    """IMG_4345, IMG_4349: bench of the spartitraffico by Bar Napoleone. A low wall of speckled grey granite at each end
    (0.55 x 0.45 x 0.45 m, a dark bolt hole on the long faces) and between them a seat of seven weathered wooden boards
    side by side over its whole depth; on each long side a dark steel tube rail along the seat that bends up and over
    one block, a second rail lower down. No backrest; 2.0 m. Origin at the centre on the ground, long side along x."""
    m = Model()
    L, D, H, B = 2.0, 0.45, 0.45, 0.55
    xi = L / 2 - B                                           # inner faces of the blocks at x = +/- xi

    def tiled(mesh, tile):
        mesh.metadata["tile"] = tile
        return mesh
    for sx in (-1, 1):
        cx = sx * (L / 2 - B / 2)
        m.add("granite_speckle", tiled(box(B, H - 0.015, D, (cx, (H - 0.015) / 2, 0)), 0.6))
        m.add("granite_speckle", tiled(box(B - 0.015, 0.015, D - 0.015, (cx, H - 0.0075, 0)), 0.6))   # eased top edge
        for sz in (-1, 1):                                   # bolt holes on the long faces
            m.add("black_steel", disc(0.03, 0.006, (cx - sx * 0.12, H * 0.62, sz * (D / 2 + 0.002)), axis="z", seg=10))
    w, gap = 0.058, 0.007                                    # seven boards over the whole depth
    for k in range(7):
        z = -D / 2 + w / 2 + k * (w + gap)
        m.add("wood_weathered", tiled(box(2 * xi + 0.1, 0.035, w, (0, 0.4225, z)), 0.9))
    for sz, end in ((-1, -1), (1, 1)):                       # the steel frame on both long sides (mirrored)
        z = sz * (D / 2 + 0.012)
        x0, x1 = -end * xi, end * xi                         # from the plain end to the bent one
        m.add("dark_iron", tube([(x0, 0.40, z), (x1 - end * 0.06, 0.40, z), (x1 - end * 0.01, 0.435, z),
                                 (x1 + end * 0.02, 0.47, z), (x1 + end * 0.22, 0.47, z)], 0.016, 8))
        m.add("dark_iron", tube([(x0, 0.31, z), (x1, 0.31, z)], 0.014, 8))
    return m


def sign_keep_right() -> Model:
    """IMG_4345: 'passaggio obbligatorio a destra' at the nose of the spartitraffico: grey pole, 60 cm blue disc at
    2.2 m, a yellow reflective panel lower down. Origin at the foot of the pole, the sign faces -z."""
    m = Model()
    m.add("pole_grey", tube([(0, 0, 0), (0, 2.55, 0)], 0.03, 10))
    m.add("sign_keep_right", uv_quad((-0.3, 1.9, -0.045), (0.3, 1.9, -0.045), (0.3, 2.5, -0.045), (-0.3, 2.5, -0.045),
                                     uv=((1, 0), (0, 0), (0, 1), (1, 1))))
    m.add("pole_grey", disc(0.3, 0.012, (0, 2.2, -0.035), axis="z", seg=24))
    m.add("yellow_paint", box(0.22, 0.55, 0.06, (0, 0.9, -0.05)))
    m.add("pole_grey", box(0.06, 0.08, 0.04, (0, 2.0, -0.02)), box(0.06, 0.08, 0.04, (0, 2.4, -0.02)))
    return m

def kerb_nose_striped() -> Model:
    """IMG_4345: the painted nose of the spartitraffico, a half ring of kerb 0.15 m high, 0.2 m wide, yellow and
    black. For a median 3.4 m wide; origin at the centre of the half circle, the nose towards -z."""
    m = Model()
    r0, r1, h, n = 1.69, 1.725, 0.185, 24     # a painted skin over the granite kerb of the nose
    verts, faces = [], []
    for k in range(n + 1):
        a = math.pi * k / n
        c, s_ = math.cos(a), -math.sin(a)
        for r in (r0, r1):
            verts += [(r * c, 0.0, r * s_), (r * c, h, r * s_)]
    for k in range(n):
        i = 4 * k
        q = [(i + 1, i + 3, i + 7), (i + 1, i + 7, i + 5),        # top
             (i + 2, i + 6, i + 7), (i + 2, i + 7, i + 3),        # outer face
             (i, i + 1, i + 5), (i, i + 5, i + 4)]                # inner face
        faces += q
    mesh = trimesh.Trimesh(vertices=np.array(verts), faces=np.array(faces), process=False)
    uv = np.array([((k // 4) / 3.0, (k % 2) * 0.3 + ((k // 2) % 2) * 0.1) for k in range(len(verts))])
    mesh.metadata["uv"] = uv
    m.add("stripes_yb", mesh)
    return m



def parasol_square_dark() -> Model:
    """Bar Napoleone (owner's video, December 2026): large square café umbrella, dark brown canvas 3.5 m across on a
    grey centre pole, eight ribs, a short valance, two round lamps hanging under it. Origin at the foot of the pole."""
    m = Model()
    S, top, eave = 1.75, 2.95, 2.45
    m.add("alu_light", tube([(0, 0, 0), (0, top + 0.12, 0)], 0.035, 10), box(0.5, 0.06, 0.5, (0, 0.03, 0)))
    c = (0, top, 0)
    corners = [(S, eave, S), (-S, eave, S), (-S, eave, -S), (S, eave, -S)]
    mids = [(S, eave + 0.02, 0), (0, eave + 0.02, S), (-S, eave + 0.02, 0), (0, eave + 0.02, -S)]
    for i in range(4):                                       # four canvas panels from the crown to the edges
        p0, p1 = corners[i], corners[(i + 1) % 4]
        mid = mids[(i + 1) % 4] if False else ((p0[0] + p1[0]) / 2, eave + 0.02, (p0[2] + p1[2]) / 2)
        for a_, b_ in ((p0, mid), (mid, p1)):
            m.add("canvas_brown", trimesh.Trimesh(vertices=np.array([c, a_, b_]), faces=np.array([[0, 1, 2], [0, 2, 1]]), process=False))
        m.add("canvas_brown", trimesh.Trimesh(vertices=np.array([p0, p1, (p1[0], eave - 0.22, p1[2]), (p0[0], eave - 0.22, p0[2])]),
                                            faces=np.array([[0, 1, 2], [0, 2, 3], [0, 2, 1], [0, 3, 2]]), process=False))
    for k in range(8):                                       # ribs under the canvas
        a_ = math.pi * k / 4
        r = S / max(abs(math.cos(a_)), abs(math.sin(a_)))
        m.add("alu_light", tube([(0, top - 0.05, 0), (r * 0.98 * math.cos(a_), eave - 0.03, r * 0.98 * math.sin(a_))], 0.012, 5))
    for sx in (-1, 1):                                       # two hanging lamps
        m.add("black_steel", tube([(sx * 0.7, top - 0.2, 0), (sx * 0.7, 2.15, 0)], 0.006, 4))
        lamp = trimesh.creation.icosphere(subdivisions=2, radius=0.13)
        lamp.apply_translation((sx * 0.7, 2.02, 0))
        m.add("lamp_light", lamp)
    return m


def chair_textilene_grey() -> Model:
    """Bar Napoleone: stacking café chair, light aluminium frame, dark grey textilene seat and back. Faces -z."""
    m = Model()
    for sx in (-0.22, 0.22):
        m.add("alu_light", tube([(sx, 0, -0.22), (sx, 0.44, -0.2)], 0.014, 6), tube([(sx, 0, 0.22), (sx, 0.44, 0.2)], 0.014, 6),
              tube([(sx, 0.44, -0.22), (sx, 0.44, 0.22), (sx, 0.88, 0.3)], 0.013, 6),
              tube([(sx, 0.62, -0.2), (sx, 0.64, 0.08)], 0.012, 6))                      # arm rest
    m.add("alu_light", tube([(-0.22, 0.44, -0.22), (0.22, 0.44, -0.22)], 0.012, 6), tube([(-0.22, 0.86, 0.29), (0.22, 0.86, 0.29)], 0.012, 6))
    m.add("textilene_grey", box(0.42, 0.015, 0.42, (0, 0.445, 0)))
    back = box(0.42, 0.4, 0.012)
    back.apply_transform(trimesh.transformations.rotation_matrix(-0.2, [1, 0, 0]))
    back.apply_translation((0, 0.66, 0.255))
    m.add("textilene_grey", back)
    return m


def table_round_beige() -> Model:
    """Bar Napoleone: round café table, light beige top 0.7 m across on a dark cast pedestal."""
    m = Model()
    m.add("table_beige", disc(0.35, 0.03, (0, 0.735, 0), seg=28))
    m.add("black_steel", tube([(0, 0.02, 0), (0, 0.72, 0)], 0.035, 10), disc(0.24, 0.03, (0, 0.015, 0), seg=20))
    return m


def planter_box_hedge() -> Model:
    """Bar Napoleone: black rectangular planter 1.0 x 0.4 m, 0.45 m high, a clipped hedge 0.65 m above it, the
    dehors' fence. Long side along x."""
    m = Model()
    m.add("planter_black", box(1.0, 0.45, 0.4, (0, 0.225, 0)))
    for k in range(4):
        b_ = trimesh.creation.icosphere(subdivisions=1, radius=1.0)
        b_.apply_scale((0.17, 0.3, 0.2))
        b_.apply_translation((-0.33 + k * 0.22, 0.85, 0.0))
        m.add("foliage" if k % 2 else "foliage_light", b_)
    m.add("foliage", box(0.94, 0.5, 0.36, (0, 0.7, 0)))
    return m


def menu_board_black() -> Model:
    """Bar Napoleone: black menu board on two feet, chalk lines on its face (-z). 0.6 x 1.1 m."""
    m = Model()
    m.add("black_steel", box(0.62, 0.9, 0.04, (0, 0.75, 0)), box(0.04, 0.3, 0.36, (-0.28, 0.15, 0)), box(0.04, 0.3, 0.36, (0.28, 0.15, 0)))
    m.add("chalkboard", box(0.54, 0.8, 0.01, (0, 0.76, -0.022)))
    for k in range(7):
        m.add("chalk", box(0.22 + 0.18 * ((k * 7) % 3) / 2, 0.018, 0.004, (-0.08, 1.04 - k * 0.09, -0.028)))
    return m



def lamp_double_bell_grey() -> Model:
    """Bar Napoleone (owner's video, December 2026): the street lamp of the ficus row there, light grey cast iron: ornate
    base, fluted shaft, two scroll arms with bell lamps, a finial. ~6.4 m."""
    m = Model()
    top = ornate_base(m)
    fluted_shaft(m, top, 5.2, 0.085, 0.065, rings=(2.9, 5.2))
    m.add("cast_iron", lathe([(0.06, 5.25), (0.05, 6.0)], seg=16, cap_top=False, cap_bottom=False))
    finial(m, 6.0, 0.4)
    for ang in (0.0, math.pi):
        scroll_arm(m, ang, 5.85, 0.75, lamp_drop=0.1, radius=0.026, root_drop=0.6)
    m.parts["silver_iron"] = m.parts.pop("cast_iron")
    return m


def bollard_chain_grey() -> Model:
    """Bar Napoleone: grey cast bollard 0.8 m along the parking by the ficus row, a ring near the top for the chain."""
    m = Model()
    m.add("silver_iron", lathe([(0.0, 0.0), (0.11, 0.0), (0.11, 0.05), (0.08, 0.09), (0.075, 0.68), (0.085, 0.71), (0.085, 0.74),
                                (0.06, 0.78), (0.0, 0.8)], seg=16))
    ring = trimesh.creation.torus(0.085, 0.01, major_sections=16, minor_sections=5)
    ring.apply_translation((0, 0.7, 0))
    m.add("silver_iron", ring)
    return m


def banner_screen_napoleone() -> Model:
    """Bar Napoleone: the dehors' screen, a grey fabric banner 1.6 x 0.8 m with the bar's name in white, stretched
    between two satin steel posts on round feet. Long side along x, the name on both faces."""
    m = Model()
    for sx in (-0.82, 0.82):
        m.add("steel_satin", tube([(sx, 0.0, 0), (sx, 1.15, 0)], 0.025, 10), disc(0.16, 0.025, (sx, 0.012, 0), seg=18))
    # each face in front of the other's back (the quad's front is the side its corners turn anticlockwise on)
    # (v from 0 at the bottom, as the Cipollina sign)
    m.add("banner_napoleone", uv_quad((-0.8, 0.3, 0.004), (0.8, 0.3, 0.004), (0.8, 1.1, 0.004), (-0.8, 1.1, 0.004),
                                      uv=((0, 0), (1, 0), (1, 1), (0, 1))))
    m.add("banner_napoleone", uv_quad((0.8, 0.3, -0.004), (-0.8, 0.3, -0.004), (-0.8, 1.1, -0.004), (0.8, 1.1, -0.004),
                                      uv=((0, 0), (1, 0), (1, 1), (0, 1))))
    return m



def _gear(m: Model, mat, c, r, w, n_teeth, spokes, axis="x"):
    """a spur gear on an axle along x: rim, teeth, spokes, hub; c its centre"""
    cx, cy, cz = c
    rim = trimesh.creation.annulus(r_min=r * 0.86, r_max=r, height=w, sections=max(24, n_teeth))
    rim.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [0, 1, 0])).apply_translation(c)
    m.add(mat, rim)
    for k in range(n_teeth):
        a = 2 * math.pi * k / n_teeth
        t = box(w, r * 0.09, r * 0.07)
        t.apply_translation((0, r + r * 0.035, 0))
        t.apply_transform(trimesh.transformations.rotation_matrix(a, [1, 0, 0]))
        m.add(mat, t.apply_translation(c))
    for k in range(spokes):
        a = 2 * math.pi * k / spokes
        sp = box(w * 0.5, r * 0.86, r * 0.09)
        sp.apply_translation((0, r * 0.43, 0))
        sp.apply_transform(trimesh.transformations.rotation_matrix(a, [1, 0, 0]))
        m.add(mat, sp.apply_translation(c))
    m.add(mat, disc(r * 0.16, w * 1.6, c, axis="x", seg=16))


def crane_molo() -> Model:
    """Molo Tagliafico (owner's video IMG_4361, December 2026): the old hand crane at the end of the pier. A round
    pedestal of pinkish trachyte blocks (2.7 m across, 1.0 m, a rounded moulding on top), a toothed slewing ring, two
    shaped cast-iron cheeks with bolts and an oval hole, the big winding gear (six spokes) and a smaller one, pinion and
    crank, the riveted black box boom (8.5 m, 50 degrees) with two tie rods from the cheeks to its head, and the
    chains over the head pulley with a hook block. Origin at the pedestal's centre on the ground; the boom leans
    towards -z."""
    m = Model()
    R, H = 1.35, 1.0
    ped = lathe([(0.0, 0.0), (R, 0.0), (R, H)], seg=40)
    ped.metadata["tile"] = 1.0
    m.add("trachyte_blocks", ped)
    cap = lathe([(0.0, H), (R + 0.05, H), (R + 0.14, H + 0.06), (R + 0.15, H + 0.16), (R + 0.1, H + 0.24), (R - 0.05, H + 0.28),
                 (0.0, H + 0.28)], seg=40)
    cap.metadata["tile"] = 1.0
    m.add("trachyte_blocks", cap)
    top = H + 0.28
    ring = trimesh.creation.annulus(r_min=0.82, r_max=0.98, height=0.1, sections=48).apply_translation((0, top + 0.05, 0))
    m.add("iron_grey", ring)
    for k in range(64):                                      # the slewing ring's teeth
        a = 2 * math.pi * k / 64
        t = box(0.05, 0.1, 0.04); t.apply_translation((1.0, top + 0.05, 0))
        m.add("iron_grey", t.apply_transform(trimesh.transformations.rotation_matrix(a, [0, 1, 0])))
    base = top + 0.1
    for sx in (-0.3, 0.3):                                   # the two cheeks: a shaped plate, thicker rim, bolts
        prof = Polygon([(-0.75, 0), (0.85, 0), (0.85, 0.35), (0.55, 0.55), (0.35, 1.1), (0.05, 1.35), (-0.35, 1.3), (-0.6, 0.9),
                        (-0.75, 0.45)])
        hole = Polygon([(0.08, 0.3), (0.22, 0.3), (0.22, 0.58), (0.15, 0.66), (0.08, 0.58)])
        plate = trimesh.creation.extrude_polygon(prof.difference(hole), 0.06)
        plate.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [0, 1, 0]))
        plate.apply_transform(trimesh.transformations.rotation_matrix(-math.pi / 2, [1, 0, 0]))
        m.add("iron_grey", plate.apply_translation((sx - 0.03, base, 0)))
        for (bz, by) in ((-0.5, 0.3), (-0.3, 0.75), (0.3, 0.12), (0.6, 0.15), (-0.1, 1.05), (0.4, 0.4)):
            m.add("iron_grey", disc(0.035, 0.03, (sx + (0.04 if sx > 0 else -0.04), base + by, -bz), axis="x", seg=8))
    m.add("iron_grey", box(0.66, 0.08, 1.5, (0, base + 0.04, -0.05)))                 # bed plate
    m.add("iron_grey", disc(0.06, 0.9, (0, base + 1.12, 0.15), axis="x", seg=12))     # main axle
    _gear(m, "iron_grey", (-0.42, base + 1.12, 0.15), 0.7, 0.07, 72, 6)              # the big winding gear
    _gear(m, "iron_grey", (0.42, base + 0.7, -0.35), 0.46, 0.06, 48, 5)               # the second gear
    _gear(m, "iron_grey", (-0.42, base + 0.55, -0.45), 0.16, 0.06, 14, 0)             # pinion
    m.add("iron_grey", disc(0.22, 0.5, (0, base + 0.7, -0.35), axis="x", seg=18))     # winding drum
    m.add("iron_grey", tube([(-0.55, base + 0.55, -0.45), (-0.75, base + 0.55, -0.45), (-0.75, base + 0.82, -0.6),
                              (-0.9, base + 0.82, -0.6)], 0.022, 6))                   # crank
    # the boom: a riveted box girder from the pivot at the cheeks' front foot, 8.5 m at 50 degrees towards -z
    piv = np.array((0.0, base + 0.35, -0.75))
    el = math.radians(50)
    d = np.array((0.0, math.sin(el), -math.cos(el)))
    L = 8.5
    head = piv + d * L
    up = np.array((0.0, math.cos(el), math.sin(el)))
    for k in range(10):                                      # tapering box, in ten pieces
        t0, t1 = k / 10, (k + 1) / 10
        w = 0.34 - 0.14 * (t0 + t1) / 2
        seg = box(w, w * 1.1, L / 10 + 0.01)
        Rm = trimesh.transformations.rotation_matrix(el, [1, 0, 0])     # its length (z) along the boom
        seg.apply_transform(Rm)
        c = piv + d * L * (t0 + t1) / 2
        m.add("iron_black", seg.apply_translation(c))
        for side in (-1, 1):                                 # rivet strips along the flanges
            m.add("iron_black", tube([tuple(piv + d * L * t0 + up * side * w * 0.55), tuple(piv + d * L * t1 + up * side * w * 0.55)], 0.012, 4))
    m.add("iron_black", disc(0.09, 0.42, tuple(piv), axis="x", seg=12))                # pivot pin
    m.add("iron_black", disc(0.14, 0.12, tuple(head + up * 0.05), axis="x", seg=14))   # head pulley
    for sx in (-0.18, 0.18):                                 # two tie rods from the cheeks' top to the head
        m.add("iron_black", tube([(sx, base + 1.28, 0.05), tuple(head + np.array((sx * 0.4, 0.1, 0.0)))], 0.02, 6))
        mid = (np.array((sx, base + 1.28, 0.05)) + head) / 2
        m.add("iron_black", trimesh.creation.torus(0.06, 0.015, major_sections=10, minor_sections=4)
              .apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [0, 1, 0])).apply_translation(tuple(mid)))
    # the chains: from the drum up along the boom to the head, and hanging from the head with a block and hook
    def chain(p0, p1, sag=0.0, links=40):
        pts = []
        for k in range(links + 1):
            t = k / links
            q = np.array(p0) * (1 - t) + np.array(p1) * t
            q[1] -= sag * 4 * t * (1 - t)
            pts.append(tuple(q))
        m.add("iron_black", tube(pts, 0.012, 4))
    chain((0.05, base + 0.9, -0.35), tuple(head + up * 0.12), sag=0.15)
    hang = head + np.array((0.0, -3.0, 0.4))
    chain(tuple(head + up * 0.02), tuple(hang), sag=-0.3)
    chain(tuple(head - d * 0.4), tuple(hang + np.array((0.0, 0.0, 0.3))), sag=-0.4)
    m.add("iron_black", disc(0.1, 0.06, tuple(hang), axis="x", seg=12))
    m.add("iron_black", tube([tuple(hang), tuple(hang + np.array((0.0, -0.35, 0.0))), tuple(hang + np.array((0.0, -0.45, 0.1)))], 0.018, 6))
    return m


def kerb_block_yellow() -> Model:
    """Molo Tagliafico (IMG_4361): the low rounded concrete kerb painted yellow between the lanes and the edge walk,
    1.0 m long, 0.3 m wide, 0.22 m high. Long side along x."""
    m = Model()
    prof = [(-0.15, 0.0), (0.15, 0.0), (0.15, 0.1), (0.1, 0.19), (0.0, 0.22), (-0.1, 0.19), (-0.15, 0.1)]
    seg = trimesh.creation.extrude_polygon(Polygon(prof), 0.98)
    seg.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [0, 1, 0]))   # length along x
    lo, hi = seg.bounds
    seg.apply_translation((-(lo[0] + hi[0]) / 2, -lo[1], -(lo[2] + hi[2]) / 2))
    m.add("kerb_yellow", seg)
    return m



def _lantern(m: Model, x, y0, z=0.0, r=0.16, h=0.38):
    """an upright glass lantern on a cast-iron cup, six ribs and a pointed roof (bottom at y0)"""
    m.add("cast_iron", lathe([(0.05, y0 - 0.06), (0.09, y0 - 0.02), (0.09, y0)], seg=6).apply_translation((x, 0, z)))
    glass = lathe([(r * 0.6, y0), (r * 0.9, y0 + h * 0.2), (r, y0 + h * 0.85), (r * 0.72, y0 + h)], seg=6, cap_bottom=False, cap_top=False)
    m.add("lamp_light", glass.apply_translation((x, 0, z)))
    for k in range(6):
        a = k * math.pi / 3
        m.add("cast_iron", tube([(x + r * 0.9 * math.cos(a), y0 + h * 0.2, z + r * 0.9 * math.sin(a)),
                                 (x + r * math.cos(a), y0 + h * 0.85, z + r * math.sin(a))], 0.008, 4))
    roof = lathe([(r * 1.2, y0 + h), (r, y0 + h + 0.06), (r * 0.4, y0 + h + 0.16), (0.02, y0 + h + 0.24), (0, y0 + h + 0.26)], seg=6)
    m.add("cast_iron", roof.apply_translation((x, 0, z)))


def lamp_three_lanterns() -> Model:
    """Molo Tagliafico (IMG_4361): cast-iron lamp of the moorers' island, ornate base, fluted shaft, two lanterns on
    scrolled arms and a third one on top. ~4.6 m."""
    m = Model()
    top = ornate_base(m)
    fluted_shaft(m, top, 3.5, 0.075, 0.06, rings=(2.2, 3.5))
    for sx in (-1, 1):
        arm = spline([(0, 3.35, 0), (sx * 0.22, 3.55, 0), (sx * 0.42, 3.62, 0), (sx * 0.5, 3.6, 0)], 20)
        m.add("cast_iron", tube(arm, 0.02, 6))
        m.add("cast_iron", tube(volute(sx * 0.2, 3.4, 0.08, 1.2, math.pi, -sx), 0.012, 5))
        _lantern(m, sx * 0.5, 3.66)
    m.add("cast_iron", lathe([(0.05, 3.5), (0.04, 3.9)], seg=12, cap_top=False, cap_bottom=False))
    _lantern(m, 0.0, 3.96, r=0.18, h=0.42)
    return m


def cabin_ormeggiatori() -> Model:
    """Molo Tagliafico (IMG_4361): the moorers' prefab cabin, white planks, 6.4 x 2.7 m, 2.7 m high on a low plinth,
    a glazed door with a small canopy and the ORMEGGIATORI sign above it, windows with brown louvered shutters, a life
    ring, two antennas and a floodlight on the roof, the flag pole at its corner. Origin at the centre on the ground,
    the door side towards -z."""
    m = Model()
    W, D, H = 6.4, 2.7, 2.7
    body = box(W, H - 0.15, D, (0, 0.15 + (H - 0.15) / 2, 0)); body.metadata["tile"] = 1.0
    m.add("plank_white", body)
    m.add("bin_grey", box(W + 0.04, 0.15, D + 0.04, (0, 0.075, 0)))
    m.add("stucco_white", box(W + 0.1, 0.1, D + 0.1, (0, H + 0.05, 0)))
    z0 = -D / 2 - 0.01
    m.add("wood_dark", box(0.95, 2.1, 0.05, (-0.4, 0.15 + 1.05, z0)))                    # door frame
    m.add("glass_clear", box(0.7, 1.6, 0.02, (-0.4, 0.15 + 1.25, z0 - 0.02)))
    m.add("canvas_brown", box(1.3, 0.05, 0.6, (-0.4, 2.45, z0 - 0.3)))                   # canopy
    m.add("sign_ormeggiatori", uv_quad((0.1, 2.7, z0 - 0.02), (2.3, 2.7, z0 - 0.02), (2.3, 3.05, z0 - 0.02), (0.1, 3.05, z0 - 0.02),
                                       uv=((1, 1), (0, 1), (0, 0), (1, 0))))
    for wx in (-2.1, 1.3):                                                                  # windows with shutters
        m.add("glass_clear", box(0.6, 0.8, 0.02, (wx, 1.65, z0 - 0.01)))
        for sx in (-0.5, 0.5):
            sh = box(0.4, 0.9, 0.03, (wx + sx, 1.65, z0 - 0.03)); sh.metadata["tile"] = 1.0
            m.add("shutter_brown", sh)
    sh = box(0.03, 0.9, 0.6, (W / 2 + 0.02, 1.65, 0.3)); sh.metadata["tile"] = 1.0
    m.add("shutter_brown", sh)
    buoy = trimesh.creation.torus(0.26, 0.06, major_sections=16, minor_sections=6)
    buoy.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [0, 1, 0])).apply_translation((W / 2 + 0.07, 1.4, -0.6))
    m.add("lifebuoy", buoy)
    for ax, az, h in ((-1.6, 0.6, 2.2), (0.8, 0.4, 1.8)):                                    # antennas
        m.add("silver_iron", tube([(ax, H, az), (ax, H + h, az)], 0.02, 6))
        for k in range(5):
            m.add("silver_iron", tube([(ax - 0.4, H + h - 0.1 - k * 0.12, az), (ax + 0.4, H + h - 0.1 - k * 0.12, az)], 0.006, 4))
    m.add("silver_iron", tube([(-2.9, H, -0.9), (-2.9, H + 2.8, -0.9)], 0.03, 6), box(0.3, 0.22, 0.12, (-2.9, H + 2.9, -0.95)))
    fx, fz = -W / 2 - 0.25, -D / 2 - 0.25                                                    # the flag pole
    m.add("silver_iron", tube([(fx, 0, fz), (fx, 7.5, fz)], 0.04, 8))
    m.add("flag_it", uv_quad((fx, 6.6, fz), (fx + 1.2, 6.6, fz), (fx + 1.2, 7.4, fz), (fx, 7.4, fz), uv=((0, 1), (1, 1), (1, 0), (0, 0))))
    return m


def bins_recycling() -> Model:
    """Molo Tagliafico (IMG_4361): four wheelie bins in a row, green, blue, beige and dark grey; 0.6 x 0.75 m, 1.05 m.
    Long row along x, the lids' hinges at +z."""
    m = Model()
    for k, mat in enumerate(("bin_green", "bin_blue", "bin_beige", "bin_grey")):
        x = -0.99 + k * 0.66
        m.add(mat, box(0.58, 0.95, 0.7, (x, 0.5, 0)), box(0.62, 0.06, 0.76, (x, 1.0, 0.01)))
        for sx in (-0.22, 0.22):
            m.add("black_steel", disc(0.1, 0.05, (x + sx, 0.1, 0.32), axis="x", seg=10))
    return m


# ----------------------------------------------------------------------------- trees for the object editor
# Common in Carloforte's streets, squares and gardens: generic shapes and sizes of the species, no particular tree.

def _frond_texture(w=96, h=512):
    """a pinnate palm leaf on transparent (tip at the top): midrib and stiff leaflets angled towards the tip"""
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    rnd = np.random.default_rng(4)
    c = w / 2
    for y in range(h - 8, 6, -5):
        t = y / h                                        # 0 at the tip, 1 at the base
        span = c * 0.98 * math.sin(math.pi * min(1.0, (1 - t) * 1.1 + 0.05)) ** 0.7 * (0.35 if t > 0.92 else 1)
        g = rnd.uniform(0.85, 1.1)
        col = (int(92 * g), int(130 * g), int(58 * g), 255)
        for sgn in (-1, 1):
            d.line([(c, y), (c + sgn * span, y - span * 0.55)], fill=col, width=3)
    d.line([(c, 0), (c, h)], fill=(150, 140, 86, 255), width=4)
    return im


MATERIALS.update({
    "frond": PBRMaterial(name="frond", baseColorTexture=_frond_texture(), alphaMode="MASK", alphaCutoff=0.5,
                         metallicFactor=0.0, roughnessFactor=0.75, doubleSided=True),
    "needles": PBRMaterial(name="needles", baseColorTexture=_leaves((0.55, 0.72, 0.6)), alphaMode="MASK", alphaCutoff=0.5,
                           metallicFactor=0.0, roughnessFactor=0.85, doubleSided=True),
    "leaves_olive": PBRMaterial(name="leaves_olive", baseColorTexture=_leaves((1.05, 1.02, 0.85)), alphaMode="MASK",
                                alphaCutoff=0.5, metallicFactor=0.0, roughnessFactor=0.85, doubleSided=True),
    "leaves_dark": PBRMaterial(name="leaves_dark", baseColorTexture=_leaves((0.8, 0.88, 0.8)), alphaMode="MASK",
                               alphaCutoff=0.5, metallicFactor=0.0, roughnessFactor=0.85, doubleSided=True),
    "flowers_pink": PBRMaterial(name="flowers_pink", baseColorFactor=[226, 112, 150, 255], metallicFactor=0.0,
                                roughnessFactor=0.7, doubleSided=True),
    "bark_palm": PBRMaterial(name="bark_palm", baseColorFactor=[122, 102, 78, 255], metallicFactor=0.0, roughnessFactor=0.95),
    "bark_pine": PBRMaterial(name="bark_pine", baseColorFactor=[98, 74, 58, 255], metallicFactor=0.0, roughnessFactor=0.95),
    "bark_olive": PBRMaterial(name="bark_olive", baseColorFactor=[112, 104, 92, 255], metallicFactor=0.0, roughnessFactor=0.95),
})


def _ribbon(path, width, normal_hint=(0, 1, 0)) -> trimesh.Trimesh:
    """a strip of `width` along a 3D polyline, flat across (as a palm frond), UV u across and v from base to tip"""
    path = np.asarray(path, float)
    n = len(path)
    verts, uv = [], []
    for i, p in enumerate(path):
        t = path[min(i + 1, n - 1)] - path[max(i - 1, 0)]
        t /= np.linalg.norm(t)
        side = np.cross(t, normal_hint)
        if np.linalg.norm(side) < 1e-6:
            side = np.array([1.0, 0, 0])
        side /= np.linalg.norm(side)
        w = width / 2
        verts += [p - side * w, p + side * w]
        v = i / (n - 1)
        uv += [(0, v), (1, v)]
    faces = []
    for i in range(n - 1):
        a, b = 2 * i, 2 * i + 2
        faces += [[a, a + 1, b + 1], [a, b + 1, b]]
    m = trimesh.Trimesh(np.array(verts), np.array(faces), process=False)
    m.metadata["uv"] = np.array(uv)
    return m


def albero_palma() -> Model:
    """Canary Island date palm (Phoenix canariensis), as along the lungomare and in the squares: a thick trunk
    5 m high covered with the scars of old leaf bases, a dense crown of long arching fronds, 11 m across."""
    m = Model()
    H = 5.0
    prof = [(0.48, 0.0), (0.42, 0.3)] + [(0.4 - 0.04 * t, 0.3 + t * (H - 0.6)) for t in np.linspace(0.05, 1, 10)] + [(0.5, H), (0.3, H + 0.45), (0.0, H + 0.55)]
    m.add("bark_palm", lathe(prof, seg=_n(20, 8), mod=lambda t, y: 1 + 0.06 * math.cos(9 * t + y * 7) * math.cos(y * 18)))
    rnd = np.random.default_rng(11)
    count = _n(64, 20)
    for k in range(count):
        az = k * 2.39996 + rnd.uniform(-0.1, 0.1)                 # golden angle: no gaps
        el = rnd.uniform(-0.35, 0.65) if k > 6 else rnd.uniform(0.7, 1.05)
        L = rnd.uniform(4.2, 5.2)
        base = np.array([0.0, H + 0.3, 0.0])
        d = np.array([math.cos(az) * math.cos(el), math.sin(el), math.sin(az) * math.cos(el)])
        pts = []
        for t in np.linspace(0, 1, _n(7, 3)):
            q = base + d * L * t
            q[1] -= 1.6 * (L / 4.6) * t * t * (1.2 - max(0.0, d[1]))     # the frond arches over
            pts.append(q)
        m.add("frond", _ribbon(pts, 1.2))
    m.add("bark_palm", *[tube([(0, H + 0.2, 0), (math.cos(a) * 0.55, H - 0.2, math.sin(a) * 0.55)], 0.06, 5)
                         for a in np.linspace(0, 2 * math.pi, _n(10, 4), endpoint=False)])
    return m


def albero_pino() -> Model:
    """Stone pine (Pinus pinea): a tall leaning trunk branching under a flat umbrella crown, 12 m high, 10 m across."""
    m = Model()
    trunk = spline([(0, 0, 0), (0.3, 3.0, 0.1), (0.7, 6.5, 0.0), (0.8, 8.8, -0.1)], _n(14, 6))
    m.add("bark_pine", tube(trunk, 0.32, _n(10, 6), radius_end=0.18))
    rnd = np.random.default_rng(7)
    top = np.array([0.8, 8.8, -0.1])
    heads = []
    for k in range(6):
        a = k * math.pi / 3 + rnd.uniform(-0.3, 0.3)
        r = rnd.uniform(2.2, 3.6)
        end = top + np.array([math.cos(a) * r, rnd.uniform(1.2, 2.4), math.sin(a) * r])
        m.add("bark_pine", tube(spline([top, top + (end - top) * 0.5 + (0, 0.4, 0), end], 6), 0.13, 6, radius_end=0.05))
        heads.append(end)
    heads.append(top + (0, 2.6, 0))
    for i, (x, y, z) in enumerate(heads):
        m.add("needles", *_leaf_ball("needles", x, y + 0.3, z, 2.0, 0.75, 2.0, _n(95, 24), 0.9, 20 + i))
    return m


def albero_ficus() -> Model:
    """Street ficus (Ficus microcarpa) clipped round, as along the lungomare and Via Roma: a smooth grey trunk of
    2.3 m under a dense dome 5 m across, 6 m high."""
    m = Model()
    m.add("trunk", tube(spline([(0, 0, 0), (0.05, 1.2, 0.02), (0, 2.4, 0)], 6), 0.2, _n(10, 6), radius_end=0.15))
    for k in range(4):
        a = k * math.pi / 2 + 0.4
        m.add("trunk", tube([(0, 2.2, 0), (math.cos(a) * 1.0, 3.4, math.sin(a) * 1.0)], 0.1, 6, radius_end=0.05))
    m.add("leaves_dark", *_leaf_ball("leaves_dark", 0, 4.1, 0, 2.4, 1.7, 2.4, _n(420, 80), 0.55, 31))
    m.add("leaves", *_leaf_ball("leaves", 0, 4.3, 0, 2.2, 1.6, 2.2, _n(160, 30), 0.5, 32))
    return m


def albero_olivo() -> Model:
    """Olive tree (Olea europaea): a short gnarled trunk opening into three limbs, a loose silvery crown, 5 m."""
    m = Model()
    m.add("bark_olive", tube(spline([(0, 0, 0), (0.15, 0.6, 0.05), (-0.05, 1.3, 0.0)], 8), 0.3, _n(10, 6), radius_end=0.2))
    rnd = np.random.default_rng(5)
    for k in range(3):
        a = k * 2.1 + 0.3
        end = (math.cos(a) * 1.3, rnd.uniform(2.8, 3.4), math.sin(a) * 1.3)
        m.add("bark_olive", tube(spline([(-0.05, 1.2, 0), (math.cos(a) * 0.6, 2.0, math.sin(a) * 0.6), end], 8), 0.15, 6, radius_end=0.05))
        m.add("leaves_olive", *_leaf_ball("leaves_olive", end[0], end[1] + 0.6, end[2], 1.3, 0.9, 1.3, _n(130, 30), 0.42, 40 + k))
    m.add("leaves_olive", *_leaf_ball("leaves_olive", 0, 4.0, 0, 1.4, 0.8, 1.4, _n(110, 24), 0.42, 44))
    return m


def albero_oleandro() -> Model:
    """Oleander shrub (Nerium oleander) in flower, pink, as in many gardens and along the roads: 2.6 m."""
    m = Model()
    rnd = np.random.default_rng(9)
    for k in range(7):
        a = k * 0.9
        m.add("trunk", tube([(math.cos(a) * 0.08, 0, math.sin(a) * 0.08), (math.cos(a) * 0.6, 1.6, math.sin(a) * 0.6)], 0.03, 5))
    m.add("leaves_dark", *_leaf_ball("leaves_dark", 0, 1.75, 0, 1.15, 0.85, 1.15, _n(230, 50), 0.4, 51))
    m.add("flowers_pink", *_leaf_ball("flowers_pink", 0, 1.85, 0, 1.2, 0.88, 1.2, _n(360, 60), 0.14, 52))
    return m


def cespuglio_pittosporo() -> Model:
    """Pittosporum bush (Pittosporum tobira) clipped round on the ground, as in the flower beds: 1.3 m."""
    m = Model()
    m.add("leaves_dark", *_leaf_ball("leaves_dark", 0, 0.65, 0, 0.75, 0.6, 0.75, _n(170, 40), 0.36, 61))
    m.add("leaves", *_leaf_ball("leaves", 0, 0.7, 0, 0.7, 0.55, 0.7, _n(60, 14), 0.34, 62))
    return m


ASSETS = {
    "lamp_three_lanterns": lamp_three_lanterns,
    "cabin_ormeggiatori": cabin_ormeggiatori,
    "bins_recycling": bins_recycling,
    "crane_molo": crane_molo,
    "kerb_block_yellow": kerb_block_yellow,
    "lamp_double_bell_grey": lamp_double_bell_grey,
    "bollard_chain_grey": bollard_chain_grey,
    "banner_screen_napoleone": banner_screen_napoleone,
    "parasol_square_dark": parasol_square_dark,
    "chair_textilene_grey": chair_textilene_grey,
    "table_round_beige": table_round_beige,
    "planter_box_hedge": planter_box_hedge,
    "menu_board_black": menu_board_black,
    "planter_round_palm": planter_round_palm,
    "bench_stone_block": bench_stone_block,
    "sign_keep_right": sign_keep_right,
    "kerb_nose_striped": kerb_nose_striped,
    "lamp_lungomare_double": lamp_lungomare_double,
    "lamp_lungomare_swan": lamp_lungomare_swan,
    "lamp_piazza_four": lamp_piazza_four,
    "lamp_quay_lantern": lamp_quay_lantern,
    "bin_cast_iron": bin_cast_iron,
    "granite_cube": granite_cube,
    "bollard_quay": bollard_quay,
    "bitta": bitta,
    "barrier_yellow": barrier_yellow,
    "barrier_arm": barrier_arm,
    "chair_resin_black": chair_resin_black,
    "chair_resin_beige": chair_resin_beige,
    "table_mosaic": table_mosaic,
    "table_black": table_black,
    "parasol_large": parasol_large,
    "bench_black_metal": bench_black_metal,
    "pot_topiary": pot_topiary,
    "pot_ficus_variegated": pot_ficus_variegated,
    "planter_rect_ficus": planter_rect_ficus,
    "sign_cipollina": sign_cipollina,
    "canopy_cipollina": canopy_cipollina,
    "gazebo": gazebo,
    "cafe_table": cafe_table,
    "cafe_chair": cafe_chair,
    "monument_carlo_emanuele": monument_carlo_emanuele,
    "lamp_wall_bracket": lamp_wall_bracket,
    "lamp_wall_lantern": lamp_wall_lantern,
    "lamp_hanging": lamp_hanging,
    "cafe_umbrella": cafe_umbrella,
    "cafe_chair_rattan": cafe_chair_rattan,
    "cafe_table_round": cafe_table_round,
    "lattice_screen": lattice_screen,
    "planter_terracotta": planter_terracotta,
    "planter_barrel_cactus": planter_barrel_cactus,
    "planter_square_white": planter_square_white,
    "cafe_chair_wood": cafe_chair_wood,
    "pergola_bunker": pergola_bunker,
    "planter_pot_round": planter_pot_round,
    "bollard_ornate": bollard_ornate,
    "planter_palm": planter_palm,
    "bench_lungomare": bench_lungomare,
    "railing_segment": railing_segment,
    "madonna_stella_maris": madonna_stella_maris,
    "albero_palma": albero_palma,
    "albero_pino": albero_pino,
    "albero_ficus": albero_ficus,
    "albero_olivo": albero_olivo,
    "albero_oleandro": albero_oleandro,
    "cespuglio_pittosporo": cespuglio_pittosporo,
}


# ----------------------------------------------------------------------------- the editor's catalogue
# Each asset's name in Italian and its category in the object editor (index.json: "label", "category"; the road
# signs also a "group"). The categories show in this order.
CATEGORIES = ["Cartelli stradali", "Alberi e piante", "Sedie", "Tavolini", "Panchine", "Illuminazione",
              "Ombrelloni e coperture", "Barriere e dissuasori", "Arredo urbano", "Porto", "Monumenti"]
CATALOG = {
    "albero_palma": ("Palma delle Canarie", "Alberi e piante"),
    "albero_pino": ("Pino domestico", "Alberi e piante"),
    "albero_ficus": ("Ficus da viale", "Alberi e piante"),
    "albero_olivo": ("Olivo", "Alberi e piante"),
    "albero_oleandro": ("Oleandro in fiore", "Alberi e piante"),
    "cespuglio_pittosporo": ("Cespuglio di pittosporo", "Alberi e piante"),
    "pot_topiary": ("Ficus a palla in vaso", "Alberi e piante"),
    "pot_ficus_variegated": ("Ficus variegato in vaso", "Alberi e piante"),
    "planter_rect_ficus": ("Fioriera con ficus", "Alberi e piante"),
    "planter_terracotta": ("Vaso in terracotta", "Alberi e piante"),
    "planter_barrel_cactus": ("Vaso con cactus", "Alberi e piante"),
    "planter_square_white": ("Fioriera quadrata bianca", "Alberi e piante"),
    "planter_pot_round": ("Vaso tondo", "Alberi e piante"),
    "planter_palm": ("Aiuola della palma", "Alberi e piante"),
    "planter_box_hedge": ("Fioriera con siepe", "Alberi e piante"),
    "planter_round_palm": ("Vaso tondo con palma", "Alberi e piante"),
    "chair_resin_black": ("Sedia in resina nera", "Sedie"),
    "chair_resin_beige": ("Sedia in resina beige", "Sedie"),
    "cafe_chair": ("Sedia da bar", "Sedie"),
    "cafe_chair_rattan": ("Sedia in rattan", "Sedie"),
    "cafe_chair_wood": ("Sedia in legno", "Sedie"),
    "chair_textilene_grey": ("Sedia in textilene grigia", "Sedie"),
    "table_mosaic": ("Tavolino a mosaico", "Tavolini"),
    "table_black": ("Tavolino nero", "Tavolini"),
    "cafe_table": ("Tavolino da bar", "Tavolini"),
    "cafe_table_round": ("Tavolino tondo", "Tavolini"),
    "table_round_beige": ("Tavolino tondo beige", "Tavolini"),
    "bench_black_metal": ("Panchina in metallo nero", "Panchine"),
    "bench_lungomare": ("Panchina del lungomare", "Panchine"),
    "bench_stone_block": ("Panchina in granito e legno", "Panchine"),
    "lamp_lungomare_double": ("Lampione doppio del lungomare", "Illuminazione"),
    "lamp_lungomare_swan": ("Lampione a collo di cigno", "Illuminazione"),
    "lamp_piazza_four": ("Lampione a quattro luci", "Illuminazione"),
    "lamp_quay_lantern": ("Lanterna della banchina", "Illuminazione"),
    "lamp_wall_bracket": ("Lanterna a muro", "Illuminazione"),
    "lamp_wall_lantern": ("Lanterna a muro classica", "Illuminazione"),
    "lamp_hanging": ("Lanterna sospesa", "Illuminazione"),
    "lamp_double_bell_grey": ("Lampione doppio grigio", "Illuminazione"),
    "parasol_large": ("Ombrellone grande", "Ombrelloni e coperture"),
    "parasol_square_dark": ("Ombrellone quadrato scuro", "Ombrelloni e coperture"),
    "cafe_umbrella": ("Ombrellone da bar", "Ombrelloni e coperture"),
    "canopy_cipollina": ("Tenda del Bar Cipollina", "Ombrelloni e coperture"),
    "gazebo": ("Gazebo", "Ombrelloni e coperture"),
    "pergola_bunker": ("Pergola", "Ombrelloni e coperture"),
    "barrier_yellow": ("Transenna gialla", "Barriere e dissuasori"),
    "barrier_arm": ("Sbarra", "Barriere e dissuasori"),
    "bollard_ornate": ("Dissuasore in ghisa", "Barriere e dissuasori"),
    "bollard_chain_grey": ("Paletto con catena", "Barriere e dissuasori"),
    "granite_cube": ("Cubo di granito", "Barriere e dissuasori"),
    "railing_segment": ("Ringhiera del lungomare", "Barriere e dissuasori"),
    "lattice_screen": ("Grigliato", "Barriere e dissuasori"),
    "kerb_nose_striped": ("Testata dello spartitraffico", "Barriere e dissuasori"),
    "bin_cast_iron": ("Cestino in ghisa", "Arredo urbano"),
    "menu_board_black": ("Lavagna del menu", "Arredo urbano"),
    "banner_screen_napoleone": ("Paravento del Bar Napoleone", "Arredo urbano"),
    "sign_cipollina": ("Insegna del Bar Cipollina", "Arredo urbano"),
    "bitta": ("Bitta", "Porto"),
    "crane_molo": ("Gru storica del molo", "Porto"),
    "cabin_ormeggiatori": ("Cabina degli ormeggiatori", "Porto"),
    "lamp_three_lanterns": ("Lampione a tre lanterne", "Illuminazione"),
    "bins_recycling": ("Cassonetti della differenziata", "Arredo urbano"),
    "kerb_block_yellow": ("Cordolo giallo", "Barriere e dissuasori"),
    "bollard_quay": ("Colonnina della banchina", "Porto"),
    "monument_carlo_emanuele": ("Monumento a Carlo Emanuele III", "Monumenti"),
    "madonna_stella_maris": ("Madonna Stella Maris", "Monumenti"),
    "sign_keep_right": ("Passaggio obbligatorio a destra (spartitraffico)", "Cartelli stradali"),
}

# The 21 signs of an earlier change were listed without their files: these names, if anyone placed one, now load
# the matching sign of road_signs.py. Not shown in the catalogue.
SIGN_ALIASES = {
    "sign_stop": "cartello_stop", "sign_give_way": "cartello_dare_precedenza", "sign_no_entry": "cartello_senso_vietato",
    "sign_no_transit": "cartello_divieto_transito", "sign_no_parking": "cartello_divieto_sosta",
    "sign_no_stopping": "cartello_divieto_fermata", "sign_speed_30": "cartello_limite_30", "sign_speed_50": "cartello_limite_50",
    "sign_keep_left": "cartello_passaggio_sinistra", "sign_ahead_only": "cartello_obbligo_diritto",
    "sign_turn_left": "cartello_obbligo_sinistra", "sign_turn_right": "cartello_obbligo_destra",
    "sign_no_left_turn": "cartello_no_svolta_sinistra", "sign_no_right_turn": "cartello_no_svolta_destra",
    "sign_danger_bend": "cartello_curva_destra", "sign_parking": "cartello_parcheggio",
    "sign_pedestrian_crossing": "cartello_attraversamento", "sign_one_way": "cartello_senso_unico",
    "sign_dead_end": "cartello_senza_uscita", "sign_ztl": "cartello_ztl", "sign_bus_stop": "cartello_fermata_bus",
}


def catalogue(entries: list[dict]) -> list[dict]:
    """label and category on every entry (missing ones: "Altro"), sorted by category"""
    for e in entries:
        if "category" not in e:
            label, cat = CATALOG.get(e["name"], (e["name"].replace("_", " "), "Altro"))
            e["label"], e["category"] = label, cat
    order = {c: i for i, c in enumerate(CATEGORIES)}
    return sorted(entries, key=lambda e: order.get(e["category"], len(order)))


if __name__ == "__main__":
    import json
    import road_signs
    index = [fn().save(name) for name, fn in ASSETS.items()]
    LOD = 0.3                                   # light copies for distance
    for name, fn in ASSETS.items():
        fn().save(name + "_lo")
    LOD = 1.0
    signs = road_signs.build_all()
    by_name = {e["name"]: e for e in signs}
    # The street signs of pipeline/heroes/src/segni_stradali.py use these names with the face along local -z,
    # while the faces of road_signs.py look along +z: the aliases are the same signs turned half round.
    half_turn = trimesh.transformations.rotation_matrix(math.pi, (0, 1, 0))
    for old, new in SIGN_ALIASES.items():
        for suffix in ("", "_lo"):
            scene = trimesh.load(OUT / f"{new}{suffix}.glb", force="scene")
            scene.apply_transform(half_turn)
            (OUT / f"{old}{suffix}.glb").write_bytes(scene.export(file_type="glb"))
        signs.append({**by_name[new], "name": old, "hidden": True})
    index = catalogue(index + signs)
    (OUT / "index.json").write_text(json.dumps(index, indent=1, ensure_ascii=False) + "\n")
    for a in index:
        print(f"{a['name']:32s} {a['triangles']:7d} tris  {a['size_m']}  {a['category']}: {a['label']}")
