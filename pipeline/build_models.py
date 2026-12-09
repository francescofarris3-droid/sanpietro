"""Step 9: publish community models (assets/models/<slug>/) to the client.

Copies every valid model.glb to client/public/world/models/<slug>.glb and writes
models.json with its placement. Invalid models are skipped with the reason. The generated buildings a
model replaces are then cut out of the published chunks (build_replaced.py), so a new model does not stand inside
its old block until the next world build.

The ground height under a model comes from the 1 m DTM when the full data is here (data/work/dtm.tif),
otherwise from the published terrain tiles (client/public/world/terrain): so this step also runs over a
downloaded world release, as the Pages workflow does on every merge.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import numpy as np

from common import ORIGIN, OUT, TILE, WORK, tile_bounds, tile_key, write_json
from overrides import MODELS, build_generated_models, load_models, validate_model

N = 129     # heights per tile side (build_terrain.py)


def ground_from_tiles(x: float, z: float, root: Path = OUT) -> float | None:
    """Ground height at local (x, z) from the terrain tiles (129 x 129 int16 cm, row 0 = north), bilinear.
    None when the tile is not there."""
    e, n = ORIGIN[0] + x, ORIGIN[1] - z
    ix, iy = int(np.floor(x / TILE)), int(np.floor(-z / TILE))
    path = root / "terrain" / f"{tile_key(ix, iy)}.bin"
    if not path.exists():
        return None
    h = np.frombuffer(path.read_bytes(), dtype="<i2").reshape(N, N).astype(float) / 100.0
    x0, _, _, y1 = tile_bounds(ix, iy)
    step = TILE / (N - 1)
    c, r = (e - x0) / step, (y1 - n) / step
    c0, r0 = min(int(c), N - 2), min(int(r), N - 2)
    fc, fr = c - c0, r - r0
    top = h[r0, c0] * (1 - fc) + h[r0, c0 + 1] * fc
    bot = h[r0 + 1, c0] * (1 - fc) + h[r0 + 1, c0 + 1] * fc
    return float(top * (1 - fr) + bot * fr)


def ground_fn():
    """ground height at local (x, z): the 1 m DTM if the full data is here, else the published tiles"""
    if (WORK / "dtm.tif").exists():
        from build_buildings import Rasters
        R = Rasters()
        return lambda x, z: float(R.ground_at([ORIGIN[0] + x], [ORIGIN[1] - z])[0])
    return ground_from_tiles


def publish_library():
    """Copy the reusable asset library (assets/library/*.glb, built by assets/src/library.py)."""
    src = MODELS.parent / "library"
    dst = OUT / "library"
    dst.mkdir(parents=True, exist_ok=True)
    n = 0
    for f in src.glob("*.glb"):
        shutil.copy(f, dst / f.name)
        n += 1
    if (src / "index.json").exists():
        shutil.copy(src / "index.json", dst / "index.json")
    print(f"{n} library assets")


def main():
    build_generated_models()
    publish_library()
    out = OUT / "models"
    out.mkdir(parents=True, exist_ok=True)
    for f in out.glob("*.glb"):
        f.unlink()
    ground = None
    placed = []
    for m in load_models():
        glb = MODELS / m["slug"] / "model.glb"
        errors = validate_model({k: v for k, v in m.items() if k != "slug"}, glb)
        if errors:
            print(f"skip {m['slug']}: {'; '.join(errors)}")
            continue
        y = m.get("y")
        if y is None:
            ground = ground or ground_fn()
            y = ground(m["x"], m["z"])
            if y is None:
                print(f"skip {m['slug']}: no terrain under it (x {m['x']}, z {m['z']})")
                continue
        shutil.copy(glb, out / f"{m['slug']}.glb")
        placed.append({"slug": m["slug"], "name": m["name"], "x": m["x"], "z": m["z"], "y": round(y, 3),
                       "yaw": m.get("yaw", 0.0), "scale": m.get("scale", 1.0), "author": m["author"], "license": m["license"]})
        if m.get("clear_trees"):
            placed[-1]["clear_trees"] = m["clear_trees"]
        if m.get("collide"):
            placed[-1]["collide"] = m["collide"]
        for k in ("lights", "clear_lamps"):
            if m.get(k):
                placed[-1][k] = m[k]
    write_json(OUT / "models.json", placed)
    print(f"{len(placed)} models")
    import build_replaced   # the generated buildings the placed models replace, until the next world build
    print(build_replaced.main([m for m in load_models() if m["slug"] in {p["slug"] for p in placed}]))
    import build_roads   # road surfaces and crossings: published with the models, no world rebuild needed
    build_roads.main()
    import build_cars    # the cars to steal and drive, and where they are parked
    print(f"{build_cars.publish(ground)} parked cars")
    import build_lamps   # the street lamps off the carriageway, by the road (after the cars, which they avoid)
    build_lamps.main(ground=ground or ground_fn())


if __name__ == "__main__":
    main()
