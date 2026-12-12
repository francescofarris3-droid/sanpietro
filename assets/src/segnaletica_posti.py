"""Where the posts of assets/src/segnaletica.py stand: run it again to recompute its POSTS table.

Needs the regional DBGT layers (data/raw/dbgt, downloaded by the pipeline) and a built world in
client/public/world (ground masks, terrain tiles, collision outlines). Prints the table to paste into
segnaletica.py. Along each provincial road the DBGT centreline gives the place and the direction; the red channel
of the ground masks (the asphalt the game draws) gives the edge; the DBGT walls and the game's buildings say where
the post cannot go (see post()).
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from shapely import affinity
from shapely.geometry import LineString, Point, shape
from shapely.ops import linemerge, unary_union

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "pipeline"))
from build_lamps import buildings as game_buildings  # noqa: E402
from build_models import ground_from_tiles  # noqa: E402

W = REPO / "client" / "public" / "world"
DBGT = REPO / "data" / "raw" / "dbgt"
O = (436750.0, 4332500.0); T = 250.0
roads = json.load(open(DBGT / "dbgt_10k_22_v05_01_elemento_stradale.json"))["features"]
G = [(f["properties"]["nome"], f["properties"]["classifica"],
      affinity.affine_transform(shape(f["geometry"]), [1, 0, 0, -1, -O[0], O[1]])) for f in roads]
_m = {}
def asphalt(x, z):
    ix, iy = math.floor(x / T), math.floor(-z / T)
    k = (ix, iy)
    if k not in _m:
        p = W / "masks" / f"{ix}_{iy}.png"
        _m[k] = np.asarray(Image.open(p).convert("RGB"))[:, :, 0] if p.exists() else None
    a = _m[k]
    if a is None: return 0
    n = a.shape[0]
    c = int((x - ix * T) / T * n); r = int(((iy + 1) * T + z) / T * n)
    return a[min(max(r, 0), n - 1), min(max(c, 0), n - 1)] / 255

def line_from(name, cls, start, toward):
    """the merged DBGT line of road `name`/`cls` through `start`, oriented from start toward point `toward`"""
    parts = [g for n, c, g in G if name in n and c == cls and g.distance(Point(start)) < 400]
    m = linemerge(unary_union(parts))
    lines = list(getattr(m, "geoms", [m]))
    l = min(lines, key=lambda g: g.distance(Point(start)) + g.distance(Point(toward)))
    s0 = l.project(Point(start)); s1 = l.project(Point(toward))
    coords = list(l.coords)
    if s1 < s0:
        coords = coords[::-1]
    l = LineString(coords)
    return l, l.project(Point(start))

def at(l, s0, d):
    p = l.interpolate(s0 + d); q = l.interpolate(s0 + d + 1.0)
    h = np.array([q.x - p.x, q.y - p.y]); h /= np.linalg.norm(h)
    return np.array([p.x, p.y]), h

def _layer(name):
    return [affinity.affine_transform(shape(f["geometry"]), [1, 0, 0, -1, -O[0], O[1]])
            for f in json.load(open(DBGT / f"dbgt_10k_22_v05_{name}.json"))["features"]]
WALLS = unary_union([g for n in ("02_muro_divisione_arc", "02_muro_sostegno_arc", "02_elemento_divisorio") for g in _layer(n)])

BLDG = unary_union(game_buildings(W))

def post(l, s0, d, inbound, signs, note, extra=0.8):
    """a post about d metres along l from its start, for traffic going along l (inbound False) or against it, on that
    traffic's right, `extra` metres past the asphalt edge, but in front of the first wall met going out from the
    centreline (0.35 m from it, the masks run a little wider than the road between walls); face toward the oncoming
    traffic. Where a building leaves no room, the post moves along the road (up to 12 m either way)."""
    for dd in (0, 2, -2, 4, -4, 6, -6, 8, -8, 10, -10, 12, -12):
        c, h = at(l, s0, d + dd)
        if inbound: h = -h
        r = np.array([-h[1], h[0]])
        k = 0.0
        while k < 15 and asphalt(*(c + k * r)) > 0.4: k += 0.2
        er = k
        off = er + extra
        ray = LineString([tuple(c), tuple(c + (off + 0.4) * r)])
        hit = ray.intersection(WALLS)
        if not hit.is_empty:
            w = min(Point(tuple(c)).distance(g) for g in getattr(hit, "geoms", [hit]))
            off = min(off, w - 0.35)
        if off < 2.0:
            continue
        p = c + off * r
        plate = LineString([tuple(p - 0.7 * r), tuple(p + 0.7 * r)])
        if plate.distance(BLDG) < 0.3:
            continue
        face = -h
        yaw = math.atan2(face[0], face[1])
        gs = [ground_from_tiles(p[0] + dx, p[1] + dz) for dx, dz in ((0, 0), (0.25, 0), (-0.25, 0), (0, 0.25), (0, -0.25))]
        return {"signs": signs, "x": round(float(p[0]), 2), "z": round(float(p[1]), 2), "y": round(min(gs), 2),
                "yaw": round(yaw, 3), "note": note, "_edge": round(er, 1), "_off": round(float(off), 1), "_moved": dd}
    raise SystemExit(f"no room for {signs} near d={d}")

def fixed(x, z, yaw, signs, note):
    """a post at a chosen point (an island), with its clearance from the asphalt"""
    clear = min(k for k in np.arange(0, 10, 0.1) if max(asphalt(x + k * math.cos(a), z + k * math.sin(a))
                                                         for a in np.linspace(0, 2 * math.pi, 16)) > 0.4)
    gs = [ground_from_tiles(x + dx, z + dz) for dx, dz in ((0, 0), (0.25, 0), (-0.25, 0), (0, 0.25), (0, -0.25))]
    return {"signs": signs, "x": x, "z": z, "y": round(min(gs), 2), "yaw": yaw, "note": note, "_clear": round(float(clear), 1),
            "_bldg": round(BLDG.distance(Point(x, z)), 1), "_wall": round(WALLS.distance(Point(x, z)), 1)}

out = {}
# north: SP 101 leaves the town westward at the fork (3161.8, -2471.9)
TN = (3161.8, -2471.9)
lo, s = line_from("101", "strada extraurbana secondaria", TN, (2900, -2600))
lt, st = line_from("101", "strada urbana di scorrimento", TN, (3150, -2300))
out["segnaletica_ingresso_nord"] = [
    post(lo, s, 18, False, ["cartello_fine_carloforte"], "SP 101 outward, past the fork"),
    post(lo, s, 18, True, ["cartello_inizio_carloforte"], "SP 101 inward"),
    post(lo, s, 40, True, ["cartello_dir_centro_dx", "cartello_dir_traghetti_dx"], "SP 101 inward, before the fork: town to the right"),
    post(lt, st, 30, True, ["cartello_dir_la_punta_sx"], "coming up from the town, before the fork: SP 101 to the left"),
]
# south: SP 103 leaves the coast road southward at (3660.9, 18.0)
TS = (3660.9, 18.0)
lo, s = line_from("103", "strada extraurbana secondaria", TS, (3650, 300))
lt, st = line_from("103", "strada urbana di scorrimento", TS, (3500, -150))
out["segnaletica_ingresso_sud"] = [
    post(lo, s, 34, False, ["cartello_fine_carloforte"], "SP 103 outward"),
    post(lo, s, 34, True, ["cartello_inizio_carloforte"], "SP 103 inward"),
    post(lo, s, 52, True, ["cartello_dir_centro_sx", "cartello_dir_traghetti_sx"], "SP 103 inward, before the coast road: town to the left", extra=0.5),
    post(lt, st, 35, True, ["cartello_dir_le_colonne_dx"], "coast road from the town, before the fork: SP 103 to the right"),
]
# south-west: SP 102 forks at about (2683, 1118) into SP 104 (west) and SP 102 (south); the town limits are
# just past the slip-road triangle, at (2697.7, 1215.5) on SP 102 and (2592.7, 1199.7) on SP 104
T1, T2 = (2697.7, 1215.5), (2592.7, 1199.7)
l1, s1 = line_from("102", "strada extraurbana secondaria", T1, (2700, 1500))
l2, s2 = line_from("104", "strada extraurbana secondaria", T2, (2300, 1250))
lt, st = line_from("102", "strada urbana di scorrimento", (2683, 1118), (2720, 900))
out["segnaletica_ingresso_sud_ovest"] = [
    post(l1, s1, 15, False, ["cartello_fine_carloforte"], "SP 102 outward (La Caletta)"),
    post(l1, s1, 15, True, ["cartello_inizio_carloforte"], "SP 102 inward"),
    post(l2, s2, 24, False, ["cartello_fine_carloforte"], "SP 104 outward (Capo Sandalo)"),
    post(l2, s2, 24, True, ["cartello_inizio_carloforte"], "SP 104 inward"),
    fixed(2671.8, 1135.0, 2.85, ["cartello_dir_capo_sandalo_dx", "cartello_dir_cala_fico_dx", "cartello_dir_la_caletta_sx"],
          "on the island between the two branches, facing who comes from the town: SP 104 to the right, SP 102 to the left"),
]
for slug, posts in out.items():
    print(f'    "{slug}": [')
    for p in posts:
        print(f'        ({p["x"]}, {p["z"]}, {p["y"]}, {p["yaw"]}, {p["signs"]!r},')
        print(f'         {p["note"]!r}),')
    print("    ],")
