"""With the models (build_models.py): the generated buildings that a model replaces, taken out of the published world.

build_buildings.py leaves out the buildings in a model's `replaces`, but only when the world is built; the Pages
workflow publishes the models over the last world release, so a new model stood inside its generated block (the two
fronts showing through each other, the doors walled up by the block's outline) until the next release. This step
cuts the block out of what is published:

- which: the published chunks have no building ids, so the block is found by its outline in collide/<chunk>.json:
  an outline lying at least 80 % inside the model's own ground outline (the boxes, polygons and floors of its collide
  shapes) and filling at least 60 % of the piece of that outline it lies in; at most one per id in `replaces`.
  Models without collide shapes are left to the world build.
- what: from buildings/<chunk>.glb the triangles with their three corners within 0.6 m of the outline (a wall only
  if it faces out of it: a neighbour's wall on a shared side stays); from collide/<chunk>.json the outline itself.

A second run finds nothing to cut; at the next world build the block is not generated at all.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Polygon
from shapely.ops import unary_union

from common import OUT, write_json
from glb import read_glb, write_glb

INSIDE = 0.8      # share of the block's outline inside the model's outline
FILL = 0.6        # share of the model's outline piece the block fills
NEAR = 0.6        # m: a triangle of the block has its corners within this of its outline


def model_outline(m: dict):
    """The model's ground outline in local world x/z: the union of its collide boxes, polygons and floors (not the
    decks, nor the walls with a bottom, which are above the ground); None without collide shapes."""
    c, s, k = math.cos(m.get("yaw", 0.0)), math.sin(m.get("yaw", 0.0)), m.get("scale", 1.0) or 1.0

    def w(x, z):   # as modelShapes in client/src/models.ts (three.js rotation.y = yaw)
        return m["x"] + k * (x * c + z * s), m["z"] + k * (-x * s + z * c)

    parts = []
    for sh in m.get("collide") or []:
        if "deck" in sh or "bottom" in sh:
            continue
        if "poly" in sh:
            ring = sh["poly"]
        else:
            x0, z0, x1, z1 = sh.get("box") or sh["floor"]
            ring = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
        p = Polygon([w(x, z) for x, z in ring]).buffer(0)
        if p.area > 0:
            parts.append(p)
    return unary_union(parts).buffer(0.05) if parts else None


def find_blocks(outline, footprints: list[Polygon], n: int) -> list[int]:
    """indices of the footprints that are the model's generated block(s), best first, at most n"""
    pieces = list(getattr(outline, "geoms", [outline]))
    found = []
    for i, fp in enumerate(footprints):
        if fp.area <= 0 or not fp.intersects(outline):
            continue
        inside = fp.intersection(outline).area / fp.area
        if inside < INSIDE:
            continue
        piece = max(pieces, key=lambda g: g.intersection(fp).area)
        fill = min(1.0, fp.area / piece.area)
        if fill >= FILL:
            found.append((inside * fill, i))
    return [i for _, i in sorted(found, reverse=True)[:n]]


def cut_triangles(pos: np.ndarray, nrm: np.ndarray, tri: np.ndarray, block: Polygon) -> np.ndarray:
    """mask of the triangles (rows of tri) that belong to the block: corners within NEAR of its outline, and a wall
    only if it faces out of the outline"""
    near = block.buffer(NEAR)
    corner = shapely.contains_xy(near, pos[:, 0], pos[:, 2])
    cut = corner[tri].all(1)
    if not cut.any():
        return cut
    n = nrm[tri].mean(1)
    h = np.hypot(n[:, 0], n[:, 2])
    wall = np.abs(n[:, 1]) < 0.3 * np.maximum(h, 1e-6)
    cen = pos[tri].mean(1)
    probe_x = cen[:, 0] + n[:, 0] / np.maximum(h, 1e-6) * 0.3
    probe_z = cen[:, 2] + n[:, 2] / np.maximum(h, 1e-6) * 0.3
    faces_out = ~shapely.contains_xy(block, probe_x, probe_z)
    return cut & (~wall | faces_out)


def main(models: list[dict] | None = None, root: Path = OUT) -> dict:
    """Cut the blocks replaced by `models` (default: assets/models) out of the published world under root."""
    if models is None:
        from overrides import load_models
        models = load_models()
    index_path = root / "buildings.json"
    if not index_path.exists():
        return {"blocks": 0, "triangles": 0}
    index = json.loads(index_path.read_text())
    C = index["chunk"]
    todo: dict[str, list[Polygon]] = {}
    for m in models:
        outline = model_outline(m) if m.get("replaces") else None
        if outline is None:
            continue
        x0, z0, x1, z1 = outline.bounds
        keys = {f"{cx}_{cy}" for cx in range(math.floor(x0 / C), math.floor(x1 / C) + 1)
                for cy in range(math.floor(-z1 / C), math.floor(-z0 / C) + 1)}
        left = len(m["replaces"])
        for key in sorted(keys):
            path = root / "collide" / f"{key}.json"
            if left <= 0 or not path.exists():
                continue
            items = json.loads(path.read_text())
            fps = [Polygon(np.array(b["p"], float).reshape(-1, 2) / 10).buffer(0) for b in items]
            hit = find_blocks(outline, fps, left)
            if not hit:
                continue
            left -= len(hit)
            todo.setdefault(key, []).extend(fps[i] for i in hit)
            path.write_text(json.dumps([b for i, b in enumerate(items) if i not in hit], separators=(",", ":")))
            print(f"{m.get('slug', m.get('name'))}: generated block cut from chunk {key} "
                  f"({', '.join(f'{fps[i].area:.0f} m2' for i in hit)})")
    tris = 0
    for key, blocks in todo.items():
        path = root / "buildings" / f"{key}.glb"
        if not path.exists():
            continue
        attrs, idx, normalized, extras = read_glb(path)
        cx, cy = (int(v) for v in key.split("_"))
        pos = attrs["POSITION"].astype(float) + (cx * C, 0.0, -cy * C)     # as the client places a chunk
        tri = idx.reshape(-1, 3)
        cut = np.zeros(len(tri), bool)
        for b in blocks:
            cut |= cut_triangles(pos, attrs["NORMAL"], tri, b)
        tris += int(cut.sum())
        keep = tri[~cut]
        entry = next(c for c in index["chunks"] if f"{c['x']}_{c['y']}" == key)
        if not len(keep):
            path.unlink()
            index["chunks"].remove(entry)
            continue
        used, remap = np.unique(keep, return_inverse=True)
        write_glb(path, {k: v[used] for k, v in attrs.items()}, remap.reshape(-1).astype(np.uint32),
                  normalized=normalized, extras=extras)
        entry["tris"] = int(len(keep))
    if todo:
        write_json(index_path, index)
    return {"blocks": sum(len(v) for v in todo.values()), "triangles": tris}


if __name__ == "__main__":
    print(main())
