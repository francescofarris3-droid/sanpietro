import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import build_replaced  # noqa: E402
from glb import read_glb, write_glb  # noqa: E402


def block(x0, z0, x1, z1, top):
    """a box building as build_buildings.py writes it: four walls with outward normals and a flat roof"""
    pos, nrm, tri = [], [], []

    def quad(a, b, c, d, n):
        i = len(pos)
        pos.extend([a, b, c, d])
        nrm.extend([n] * 4)
        tri.extend([i, i + 1, i + 2, i, i + 2, i + 3])

    quad((x0, 0, z1), (x1, 0, z1), (x1, top, z1), (x0, top, z1), (0, 0, 1))      # south
    quad((x1, 0, z0), (x0, 0, z0), (x0, top, z0), (x1, top, z0), (0, 0, -1))     # north
    quad((x1, 0, z1), (x1, 0, z0), (x1, top, z0), (x1, top, z1), (1, 0, 0))      # east
    quad((x0, 0, z0), (x0, 0, z1), (x0, top, z1), (x0, top, z0), (-1, 0, 0))     # west
    quad((x0, top, z0), (x0, top, z1), (x1, top, z1), (x1, top, z0), (0, 1, 0))  # roof
    return pos, nrm, tri


def world(root, blocks):
    """a published world with one chunk (0_0) holding the given box buildings, and their outlines"""
    pos, nrm, tri, items = [], [], [], []
    for x0, z0, x1, z1, top in blocks:
        p, n, t = block(x0, z0, x1, z1, top)
        tri.extend(i + len(pos) for i in t)
        pos.extend(p)
        nrm.extend(n)
        ring = [(x0, z0), (x1, z0), (x1, z1), (x0, z1), (x0, z0)]
        items.append({"p": [round(v * 10) for xz in ring for v in xz], "t": top})
    k = len(pos)
    (root / "buildings").mkdir(parents=True)
    (root / "collide").mkdir()
    write_glb(root / "buildings" / "0_0.glb",
              {"POSITION": np.array(pos, np.float32), "NORMAL": np.array(nrm, np.float32),
               "COLOR_0": np.full((k, 4), 200, np.uint8), "TEXCOORD_0": np.zeros((k, 2), np.float32),
               "TEXCOORD_1": np.zeros((k, 2), np.float32)},
              np.array(tri, np.uint32), normalized=("COLOR_0",))
    (root / "collide" / "0_0.json").write_text(json.dumps(items))
    (root / "buildings.json").write_text(json.dumps({"chunk": 1000.0, "chunks": [{"x": 0, "y": 0, "tris": len(tri) // 3}]}))


# a model 20 x 10 m centred on (110, -205), walls as collide boxes, standing where a generated block 20 x 10 m is
MODEL = {"slug": "teatro", "x": 110.0, "z": -205.0, "yaw": 0.0, "replaces": ["EDIFC_1"],
         "collide": [{"box": [-10, -5, -9.6, 5], "top": 12}, {"box": [9.6, -5, 10, 5], "top": 12},
                     {"box": [-10, -5, 10, -4.6], "top": 12}, {"box": [-10, 4.6, 10, 5], "top": 12},
                     {"floor": [-9.6, -4.6, 9.6, 4.6], "h": 0.2},
                     {"deck": [-9.6, -4.6, 9.6, 4.6], "y": 4}]}
OLD = (100, -210, 120, -200, 11)       # the generated block of the model
NEIGHBOUR = (120, -210, 130, -200, 9)  # shares the model's east side
AWAY = (300, -500, 310, -490, 6)


def test_cuts_the_replaced_block_and_keeps_the_neighbour(tmp_path):
    world(tmp_path, [OLD, NEIGHBOUR, AWAY])
    assert build_replaced.main([MODEL], tmp_path) == {"blocks": 1, "triangles": 10}
    items = json.loads((tmp_path / "collide" / "0_0.json").read_text())
    assert [b["t"] for b in items] == [9, 6]
    attrs, idx, normalized, _ = read_glb(tmp_path / "buildings" / "0_0.glb")
    assert normalized == ("COLOR_0",) and attrs["COLOR_0"].dtype == np.uint8
    pos = attrs["POSITION"]
    assert len(idx) // 3 == 20 and len(pos) == 40                      # two blocks left, unused corners dropped
    assert pos[:, 1].max() == 9 and pos[:, 0].min() == 120             # the neighbour, whole: its west wall too
    assert json.loads((tmp_path / "buildings.json").read_text())["chunks"][0]["tris"] == 20


def test_second_run_finds_nothing(tmp_path):
    world(tmp_path, [OLD, NEIGHBOUR])
    build_replaced.main([MODEL], tmp_path)
    before = (tmp_path / "buildings" / "0_0.glb").read_bytes()
    assert build_replaced.main([MODEL], tmp_path) == {"blocks": 0, "triangles": 0}
    assert (tmp_path / "buildings" / "0_0.glb").read_bytes() == before


def test_leaves_what_is_not_its_block(tmp_path):
    # the block is already gone and a smaller house stands in a corner of the model: not taken for it
    world(tmp_path, [(100, -210, 106, -205, 7), NEIGHBOUR])
    assert build_replaced.main([MODEL], tmp_path)["blocks"] == 0
    # a model without collide shapes, or that replaces nothing, is left to the world build
    no_collide = {k: v for k, v in MODEL.items() if k != "collide"}
    no_replaces = {k: v for k, v in MODEL.items() if k != "replaces"}
    world(tmp_path / "b", [OLD])
    assert build_replaced.main([no_collide, no_replaces], tmp_path / "b")["blocks"] == 0


def test_model_outline_follows_yaw():
    m = {"x": 0.0, "z": 0.0, "yaw": np.pi / 2, "collide": [{"box": [0, -1, 10, 1], "top": 3}]}
    x0, z0, x1, z1 = build_replaced.model_outline(m).bounds
    # three.js rotation.y = +90 degrees turns local +x to world -z
    assert np.allclose([x0, z0, x1, z1], [-1.05, -10.05, 1.05, 0.05])
