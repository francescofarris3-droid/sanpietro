"""Community corrections and models: file formats, validation and licence rules.

Shared by the pipeline and the MCP server.

- pipeline/overrides/buildings/<building id>.json   corrections to one generated building
- assets/models/<slug>/model.json + model.glb      hand-made models placed in the world
- reference/photos/<id>.jpg + .json                 contributors' own photos (CC BY-SA 4.0)
- pipeline/overrides/roads.json                     road surfaces: asphalt carriageways, zebra crossings

Every correction or model must cite its sources. Allowed sources are open-licence photos
(Wikimedia Commons, Mapillary, Panoramax), contributors' own photos, an on-site survey, and
the open datasets already in the pipeline. Google Maps / Street View / Earth and other
proprietary imagery are refused: their terms forbid deriving models from them.
"""
from __future__ import annotations

import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILDING_OVERRIDES = ROOT / "pipeline" / "overrides" / "buildings"
MODELS = ROOT / "assets" / "models"
OWN_PHOTOS = ROOT / "reference" / "photos"
HEROES = ROOT / "pipeline" / "heroes"
ROADS = ROOT / "pipeline" / "overrides" / "roads.json"
PARKING = ROOT / "pipeline" / "overrides" / "parking.json"
CAR_CLASSES = ("tonda", "squadrata", "utilitaria", "tre_porte", "micro", "crossover")

SOURCE_PREFIXES = ("commons:", "mapillary:", "panoramax:", "own:", "survey:", "osm:", "lidar:", "ortho:", "dbgt:", "ppr:")
FORBIDDEN = re.compile(r"google|goo\.gl|gstatic|streetview|street view|apple\.com/maps|bing\.com/maps|yandex", re.I)
HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
OK_LICENCES = {"CC0", "CC0 1.0", "PUBLIC DOMAIN", "CC BY 2.0", "CC BY 3.0", "CC BY 4.0", "CC BY-SA 2.0", "CC BY-SA 2.5",
               "CC BY-SA 3.0", "CC BY-SA 4.0", "CC-BY-SA-4.0", "CC-BY-4.0", "ODBL"}

BUILDING_FIELDS = {
    "wall_color": "facade colour, #rrggbb",
    "roof_color": "roof colour, #rrggbb",
    "eave": "eave (or flat roof) height above ground, metres",
    "ridge": "ridge height above ground for a pitched roof, metres",
    "roof": "flat | pitched | none",
    "windows": "true to draw windows and shutters, false for blank walls",
    "remove": "true to hide the generated building (e.g. replaced by a model)",
    "wall_finish": "plaster | ashlar (exposed squared stone)",
    "ground_color": "colour of a different ground floor band, #rrggbb (detailed areas)",
    "ground_height": "height of that ground floor band, metres (default 3.6)",
    "rustication": "true for horizontal rustication grooves on the ground floor band",
    "trim_color": "colour of cornice, string courses and window frames, #rrggbb (detailed areas)",
    "balcony": "iron | balustrade | none (detailed areas)",
    "railing_color": "colour of the balcony railings, #rrggbb (detailed areas; default dark iron)",
    "shutter_color": "colour of the louvered shutters, #rrggbb; draws real 3D windows (detailed areas)",
    "shutters": "open | closed | mixed (detailed areas, default mixed)",
    "ground_finish": "stone: the ground floor band in squared stone blocks (detailed areas)",
    "openings": "detailed areas: the openings of the street front from photos, a list of {x: local x of the centre, f: floor "
                "(0 ground), kind: door | shop | roller | gate | window | balcony, w, h, color, frame, shutters: open | "
                "closed | half | roller | none, balcony: iron | ornate | balustrade, bal_w, railing; balcony: x0, x1}",
    "front": "detailed areas: which side the openings are on, N | S | E | W (default N; on E and W fronts the x of the "
             "openings is the local z)",
    "split_x": "local x positions where to cut the footprint into separate houses (row houses mapped as one block)",
    "footprint": "new buildings missing from OSM and DBGT only (file and id 'add_<name>'): local [x, z] corners",
    "parts": "list of style dicts, one per part after split_x, west to east (any field above except sources)",
    "sources": "list of {photo: '<source>:<id>', note}",
    "note": "free text: what was checked",
    "author": "who made the change",
}
MODEL_FIELDS = {
    "name": "what it is", "x": "local x (east) of the model origin, metres", "z": "local z (south), metres",
    "y": "optional height of the origin; default the ground", "yaw": "rotation around up, radians (0 = model -z faces north)",
    "scale": "uniform scale, default 1", "replaces": "building ids hidden by this model",
    "hide": "optional list of boxes [x0, z0, x1, z1] in the model's frame: generated building geometry and "
            "collision outlines inside them are hidden by the client, for a replaced building that is still "
            "in the published world until the next world release",
    "ground_cut": "optional list of outlines [[x, z], ...] in the model's frame where the hero ground paving "
                  "is not drawn: the model has laid its own paving there, and the old surface, which follows "
                  "the DTM, would poke through the model's flat slab",
    "clear_trees": "optional radius (m) around the origin: trees found in the LiDAR there are not drawn (a monument "
                   "or a kiosk that the canopy model took for a tree)",
    "collide": "optional walker collision in the model's frame (metres): obstacles {box: [x0, z0, x1, z1], top} or "
               "{poly: [[x, z], ...], top}, top above the origin, with an optional bottom (a gallery's parapet: one "
               "walks under it); walkable platforms {floor: [x0, z0, x1, z1], h} (steps: one floor per step); floors "
               "above each other {deck: [x0, z0, x1, z1], y} (a gallery, a landing; walkers below pass under it) or a "
               "stair flight {deck: [...], y: [y0, y1], along: 'x' or 'z'} rising from the x0 (z0) side to x1 (z1)",
    "lights": "optional lamps of the model: [[x, y, z], ...] in the model's frame (metres, y above the origin), "
              "where a warm light is placed at night; the lamp glass is the material named lamp_light, which glows",
    "clear_lamps": "optional radius (m) around the origin: the generic street lamps (a pole every ~28 m) are not "
                   "drawn there, because the model has the real ones",
    "carve": "optional true: the generated buildings are cut along the model's collide boxes and polygons (a house "
             "modelled inside a block mapped as one building: the rest of the block stays); or a list of extra "
             "polygons [[x, z], ...] in the model's frame cut as well, e.g. a strip in front of a house whose "
             "photographed front stands behind the block's outline",
    "license": "licence of the model: CC BY-SA 4.0 or CC BY 4.0 or CC0", "author": "who made it",
    "sources": "list of {photo, note} used as reference",
    "interior": "optional true: a room interior at ground level inside its building, drawn only while the player is "
                "inside it (entered through the building's door, client/src/interior.ts)",
}
MAX_MODEL_BYTES = 6_000_000
MAX_MODEL_TRIANGLES = 150_000


class Invalid(ValueError):
    pass


def check_sources(sources) -> list[str]:
    errors = []
    if not isinstance(sources, list) or not sources:
        return ["sources: at least one source is required (a photo id like commons:File:..., own:..., or survey:...)"]
    for s in sources:
        ref = s.get("photo") if isinstance(s, dict) else s
        text = json.dumps(s)
        if not isinstance(ref, str) or not ref.startswith(SOURCE_PREFIXES):
            errors.append(f"source {ref!r}: must start with one of {', '.join(SOURCE_PREFIXES)}")
        if FORBIDDEN.search(text):
            errors.append(f"source {ref!r}: proprietary imagery (Google, Apple, Bing, Yandex) cannot be used")
    return errors


def validate_building(o: dict) -> list[str]:
    errors = [f"unknown field {k!r}" for k in o if k not in BUILDING_FIELDS and k != "id"]
    if "shutters" in o and o["shutters"] not in ("open", "closed", "mixed"):
        errors.append("shutters: open | closed | mixed")
    for k in ("wall_color", "roof_color", "ground_color", "trim_color", "shutter_color", "railing_color"):
        if k in o and not (isinstance(o[k], str) and HEX.match(o[k])):
            errors.append(f"{k}: expected #rrggbb")
    for k, lo, hi in (("eave", 1.0, 80.0), ("ridge", 1.5, 90.0)):
        if k in o and o[k] is not None and not (isinstance(o[k], (int, float)) and lo <= o[k] <= hi):
            errors.append(f"{k}: expected metres between {lo} and {hi}")
    if "roof" in o and o["roof"] not in ("flat", "pitched", "none"):
        errors.append("roof: flat | pitched | none")
    if o.get("roof") == "pitched" and "ridge" in o and "eave" in o and o["ridge"] <= o["eave"]:
        errors.append("ridge must be above eave")
    if "wall_finish" in o and o["wall_finish"] not in ("plaster", "ashlar"):
        errors.append("wall_finish: plaster | ashlar")
    if "balcony" in o and o["balcony"] not in ("iron", "balustrade", "none"):
        errors.append("balcony: iron | balustrade | none")
    if "ground_height" in o and not (isinstance(o["ground_height"], (int, float)) and 2.5 <= o["ground_height"] <= 6):
        errors.append("ground_height: metres between 2.5 and 6")
    for k in ("windows", "remove", "rustication"):
        if k in o and not isinstance(o[k], bool):
            errors.append(f"{k}: true or false")
    if "split_x" in o and not (isinstance(o["split_x"], list) and all(isinstance(v, (int, float)) for v in o["split_x"])):
        errors.append("split_x: list of local x positions")
    for i, part in enumerate(o.get("parts") or []):
        sub = {k: v for k, v in part.items()}
        sub["sources"] = o.get("sources")
        errors += [f"parts[{i}]: {e}" for e in validate_building(sub) if "unknown field" not in e or "'parts'" in e or "'split_x'" in e]
        errors += [f"parts[{i}]: unknown field {k!r}" for k in part if k not in BUILDING_FIELDS or k in ("parts", "split_x", "sources")]
    oid = str(o.get("id", ""))
    if "footprint" in o:
        fp = o["footprint"]
        if not oid.startswith("add_"):
            errors.append("footprint: only for new buildings, with an id starting with 'add_'")
        if not (isinstance(fp, list) and len(fp) >= 3 and all(isinstance(p, list) and len(p) == 2
                                                               and all(isinstance(v, (int, float)) for v in p) for p in fp)):
            errors.append("footprint: list of at least 3 [x, z] local corners")
        else:
            from shapely.geometry import Polygon
            poly = Polygon(fp)
            if not poly.is_valid or not 4 <= poly.area <= 5000:
                errors.append("footprint: must be a simple polygon between 4 and 5000 m2")
    elif oid.startswith("add_"):
        errors.append("footprint: required for a new building ('add_...')")
    errors += check_sources(o.get("sources"))
    return errors


def override_for(oid: str, overrides: dict) -> dict | None:
    """Override of a building or of one part of a split building ('<id>#<k>', k from 1, west to east).
    A piece left over by a carve ('<id>#<k>~<n>') keeps its part's override."""
    if "#" not in oid:
        return overrides.get(oid)
    base, k = oid.split("#")
    o = dict(overrides.get(base) or {})
    parts = o.pop("parts", []) or []
    o.pop("split_x", None)
    k = int(k.split("~")[0]) - 1
    if k < len(parts):
        o.update(parts[k])
    return o


def load_building_overrides() -> dict[str, dict]:
    out = {}
    for p in sorted(BUILDING_OVERRIDES.glob("*.json")):
        o = json.loads(p.read_text())
        out[o.get("id", p.stem)] = o
    return out


def load_models() -> list[dict]:
    out = []
    for p in sorted(MODELS.glob("*/model.json")):
        m = json.loads(p.read_text())
        m["slug"] = p.parent.name
        out.append(m)
    return out


def replaced_buildings() -> set[str]:
    ids = {k for k, o in load_building_overrides().items() if o.get("remove")}
    for m in load_models():
        ids.update(m.get("replaces") or [])
    return ids


def model_outlines(m: dict) -> list[list[tuple[float, float]]]:
    """The model's collide boxes and polygons as rings in local world metres (x east, z south): rotated by yaw
    (as three.js rotation.y), scaled, moved to the model's x, z; the same transform as client/src/models.ts."""
    import math
    c, s, k = math.cos(m.get("yaw", 0.0)), math.sin(m.get("yaw", 0.0)), m.get("scale", 1.0)
    rings = []
    for sh in m.get("collide") or []:
        if "box" in sh:
            x0, z0, x1, z1 = sh["box"]
            ring = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
        elif "poly" in sh:
            ring = [tuple(p) for p in sh["poly"]]
        else:
            continue
        rings.append([(m["x"] + k * (x * c + z * s), m["z"] + k * (-x * s + z * c)) for x, z in ring])
    return rings


def carve_rings(m: dict) -> list[list[tuple[float, float]]]:
    """What a model with carve cuts out of the generated buildings: its collide outlines, plus the extra polygons
    when carve is a list (same transform)."""
    import math
    if not m.get("carve"):
        return []
    extra = m["carve"] if isinstance(m["carve"], list) else []
    c, s, k = math.cos(m.get("yaw", 0.0)), math.sin(m.get("yaw", 0.0)), m.get("scale", 1.0)
    return model_outlines(m) + [[(m["x"] + k * (x * c + z * s), m["z"] + k * (-x * s + z * c)) for x, z in ring]
                                for ring in extra]


def carved_area(models: list[dict] | None = None):
    """Union (shapely, local x/z) of what the models with carve cut (carve_rings), or None."""
    from shapely.geometry import Polygon
    from shapely.ops import unary_union
    rings = [r for m in (load_models() if models is None else models) for r in carve_rings(m)]
    return unary_union([Polygon(r).buffer(0) for r in rings]) if rings else None


def glb_triangles(path: Path) -> int:
    """Triangle count of a GLB (indexed or not), reading only its JSON chunk."""
    import struct
    data = path.read_bytes()
    if data[:4] != b"glTF":
        raise Invalid("not a binary glTF (.glb) file")
    jlen = struct.unpack("<I", data[12:16])[0]
    gltf = json.loads(data[20:20 + jlen])
    tris = 0
    for mesh in gltf.get("meshes", []):
        for prim in mesh.get("primitives", []):
            if prim.get("mode", 4) != 4:
                continue
            acc = prim.get("indices", prim["attributes"]["POSITION"])
            tris += gltf["accessors"][acc]["count"] // 3
    return tris


def check_collide(c) -> list[str]:
    if c is None:
        return []
    if not isinstance(c, list):
        return ["collide: a list of shapes"]
    num = lambda v, lo, hi: isinstance(v, (int, float)) and not isinstance(v, bool) and lo <= v <= hi  # noqa: E731
    errors = []
    for i, s in enumerate(c):
        kinds = [k for k in ("box", "poly", "floor", "deck") if isinstance(s, dict) and k in s]
        if len(kinds) != 1:
            errors.append(f"collide[{i}]: one of box, poly, floor, deck"); continue
        k = kinds[0]
        if k in ("box", "floor", "deck"):
            r = s[k]
            if not (isinstance(r, list) and len(r) == 4 and all(num(v, -500, 500) for v in r) and r[0] < r[2] and r[1] < r[3]):
                errors.append(f"collide[{i}].{k}: [x0, z0, x1, z1] with x0 < x1, z0 < z1")
        else:
            r = s["poly"]
            if not (isinstance(r, list) and len(r) >= 3 and all(isinstance(p, list) and len(p) == 2 and all(num(v, -500, 500) for v in p) for p in r)):
                errors.append(f"collide[{i}].poly: at least 3 [x, z] points")
        # h is the platform top above the model origin; negative is a surface below the
        # origin (a road at the neighbouring street's level, under the model's pavement)
        if k == "floor" and not num(s.get("h"), -2, 10):
            errors.append(f"collide[{i}].h: platform height in metres, -2 to 10")
        if k == "deck":
            y = s.get("y")
            flight = isinstance(y, list) and len(y) == 2 and all(num(v, -20, 200) for v in y)
            if not (num(y, -20, 200) or flight):
                errors.append(f"collide[{i}].y: floor height above the origin, or [y0, y1] for a flight (-20 to 200)")
            if flight and s.get("along", "x") not in ("x", "z"):
                errors.append(f"collide[{i}].along: 'x' or 'z', the direction the flight rises")
        if k in ("box", "poly") and not num(s.get("top"), 0.1, 200):
            errors.append(f"collide[{i}].top: height in metres above the origin, 0.1-200")
        if k in ("box", "poly") and "bottom" in s and not (num(s["bottom"], -20, 200) and s["bottom"] < s.get("top", 0)):
            errors.append(f"collide[{i}].bottom: height where the obstacle starts, below its top")
    return errors


def validate_model(m: dict, glb: Path) -> list[str]:
    errors = [f"unknown field {k!r}" for k in m if k not in MODEL_FIELDS and k != "slug"]
    for k in ("name", "x", "z", "license", "author"):
        if k not in m:
            errors.append(f"{k}: required")
    if m.get("license") not in ("CC BY-SA 4.0", "CC BY 4.0", "CC0"):
        errors.append("license: CC BY-SA 4.0, CC BY 4.0 or CC0")
    if "clear_trees" in m and not (isinstance(m["clear_trees"], (int, float)) and 0 < m["clear_trees"] <= 30):
        errors.append("clear_trees: expected metres between 0 and 30")
    if "clear_lamps" in m and not (isinstance(m["clear_lamps"], (int, float)) and 0 < m["clear_lamps"] <= 200):
        errors.append("clear_lamps: expected metres between 0 and 200")
    lights = m.get("lights")
    if lights is not None and not (isinstance(lights, list) and len(lights) <= 64 and all(
            isinstance(p, list) and len(p) == 3 and all(isinstance(v, (int, float)) for v in p) for p in lights)):
        errors.append("lights: a list (at most 64) of [x, y, z] points in metres")
    hide = m.get("hide")
    if hide is not None and not (isinstance(hide, list) and len(hide) <= 16 and all(
            isinstance(b, list) and len(b) == 4
            and all(isinstance(v, (int, float)) and not isinstance(v, bool) and -500 <= v <= 500 for v in b)
            and b[0] < b[2] and b[1] < b[3] for b in hide)):
        errors.append("hide: a list of boxes [x0, z0, x1, z1] with x0 < x1, z0 < z1")
    ground_cut = m.get("ground_cut")
    if ground_cut is not None and not (isinstance(ground_cut, list) and len(ground_cut) <= 8 and all(
            isinstance(r, list) and 3 <= len(r) <= 96 and all(
                isinstance(p, list) and len(p) == 2
                and all(isinstance(v, (int, float)) and not isinstance(v, bool) and -500 <= v <= 500 for v in p)
                for p in r) for r in ground_cut)):
        errors.append("ground_cut: a list of outlines [[x, z], ...] (at least 3 points each)")
    errors += check_collide(m.get("collide"))
    if m.get("carve") and not any("box" in sh or "poly" in sh for sh in m.get("collide") or []):
        errors.append("carve: needs collide boxes or polygons (the outline to cut)")
    if isinstance(m.get("carve"), list) and not all(
            isinstance(r, list) and len(r) >= 3 and all(isinstance(p, list) and len(p) == 2 for p in r) for r in m["carve"]):
        errors.append("carve: true, or a list of polygons [[x, z], ...] (at least 3 points each)")
    elif "carve" in m and not isinstance(m["carve"], (bool, list)):
        errors.append("carve: true, or a list of polygons")
    errors += check_sources(m.get("sources"))
    if not glb.exists():
        errors.append("model.glb missing")
    else:
        if glb.stat().st_size > MAX_MODEL_BYTES:
            errors.append(f"model.glb is {glb.stat().st_size / 1e6:.1f} MB, limit {MAX_MODEL_BYTES / 1e6:.0f} MB")
        try:
            t = glb_triangles(glb)
            if t > MAX_MODEL_TRIANGLES:
                errors.append(f"model has {t} triangles, limit {MAX_MODEL_TRIANGLES}")
        except Exception as e:  # noqa: BLE001
            errors.append(f"model.glb: {e}")
    return errors


def validate_roads(o: dict) -> list[str]:
    """pipeline/overrides/roads.json: {sources, license, author, asphalt: [{street, rings}], crossings: [...]}"""
    errors = [f"unknown field {k!r}" for k in o if k not in ("about", "sources", "license", "author", "asphalt", "crossings")]
    errors += check_sources(o.get("sources"))
    if str(o.get("license", "")).upper() not in OK_LICENCES:
        errors.append("license: an open licence is required (CC BY-SA 4.0 for your own work)")
    for i, a in enumerate(o.get("asphalt", [])):
        rings = a.get("rings") if isinstance(a, dict) else None
        if not isinstance(rings, list) or not all(
                isinstance(r, list) and len(r) >= 4 and all(isinstance(p, list) and len(p) == 2 for p in r) for r in rings):
            errors.append(f"asphalt[{i}]: rings must be lists of at least 4 [x, z] points")
    for i, c in enumerate(o.get("crossings", [])):
        if not isinstance(c, dict):
            errors.append(f"crossings[{i}]: an object"); continue
        missing = [k for k in ("x", "z", "heading", "across", "depth") if not isinstance(c.get(k), (int, float))]
        if missing:
            errors.append(f"crossings[{i}]: numbers required: {', '.join(missing)}"); continue
        if not 1.0 <= c["across"] <= 30 or not 1.0 <= c["depth"] <= 8:
            errors.append(f"crossings[{i}]: across 1-30 m, depth 1-8 m")
        if abs(c.get("skew", 0)) > 45:
            errors.append(f"crossings[{i}]: skew at most 45 degrees")
    return errors


GENERATED_MODELS = {"fontana_piazza", "faro_capo_sandalo", "via_solferino_palazzo_rosa", "via_caprera_51a",
                    "via_caprera_51a_interno", "via_porcile_arredi",
                    "le_colonne", "cineteatro_cavallera", "pizzeria_partenope"}   # built from code/photos at publish time


def build_generated_models() -> None:
    """Regenerate the GLB files of the models built from code (assets/src/fontana_faro.py)."""
    import importlib.util
    import sys
    src = MODELS.parent / "src" / "fontana_faro.py"
    sys.path.insert(0, str(src.parent))
    spec = importlib.util.spec_from_file_location("fontana_faro", src)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.build_glbs()
    # houses whose clean texture is stored base64 beside the spec (binary files cannot be pushed
    # from the contributor tooling): rebuilt from their spec at publish time
    houses_src = MODELS.parent / "src" / "houses.py"
    spec = importlib.util.spec_from_file_location("houses", houses_src)
    houses = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(houses)
    for area, slug in (("solferino", "via_solferino_palazzo_rosa"), ("caprera", "via_caprera_51a")):
        area_spec = json.loads((houses.SPECS / f"{area}.json").read_text())
        for house in area_spec["houses"]:
            if house["slug"] == slug:
                houses.build_house(house, MODELS)
    # the Via Caprera 51a interior (Danilo's room from his videos), stored base64 beside the house
    # spec for the same binary-push reason; decoded here into a placed interior model
    import base64
    interior_dir = MODELS / "via_caprera_51a_interno"
    interior_dir.mkdir(parents=True, exist_ok=True)
    (interior_dir / "model.glb").write_bytes(
        base64.b64decode((houses.SPECS / "caprera_interior.glb.b64").read_text()))
    (interior_dir / "model.json").write_text((houses.SPECS / "caprera_interior.json").read_text())
    # Via Porcile/Solferino street furniture (chair and plant at no. 8), likewise rebuilt from code
    porcile_src = MODELS.parent / "src" / "porcile.py"
    spec = importlib.util.spec_from_file_location("porcile", porcile_src)
    porcile = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(porcile)
    porcile.furniture()
    # audit models (Le Colonne stacks, OSM benches on the Cavour promenade), likewise from code
    audit_src = MODELS.parent / "src" / "audit_models.py"
    spec = importlib.util.spec_from_file_location("audit_models", audit_src)
    audit = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(audit)
    audit.build_glbs()
    # the road signs at the three ways into the town (assets/src/segnaletica.py), likewise from code
    signs_src = MODELS.parent / "src" / "segnaletica.py"
    spec = importlib.util.spec_from_file_location("segnaletica", signs_src)
    segnaletica = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(segnaletica)
    segnaletica.build_glbs()
    # the Cine Teatro Cavallera, likewise from code (assets/src/cavallera.py writes model.glb and model.json)
    cavallera_src = MODELS.parent / "src" / "cavallera.py"
    spec = importlib.util.spec_from_file_location("cavallera", cavallera_src)
    cavallera = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cavallera)
    cavallera.main()
    # Pizzeria Partenope on the lungomare (owner's video), likewise from code
    partenope_src = MODELS.parent / "src" / "partenope.py"
    spec = importlib.util.spec_from_file_location("partenope", partenope_src)
    partenope = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(partenope)
    partenope.build_glbs()


def validate_parking(o: dict) -> list[str]:
    """pipeline/overrides/parking.json: {sources, license, author, cars: [{id, kind, colour, x, z, yaw, source}]}"""
    errors = [f"unknown field {k!r}" for k in o if k not in ("about", "sources", "license", "author", "cars")]
    errors += check_sources(o.get("sources"))
    if str(o.get("license", "")).upper() not in OK_LICENCES:
        errors.append("license: an open licence is required (CC BY-SA 4.0 for your own work)")
    cars = o.get("cars")
    if not isinstance(cars, list):
        return errors + ["cars: a list"]
    seen = set()
    for i, c in enumerate(cars):
        if not isinstance(c, dict):
            errors.append(f"cars[{i}]: an object"); continue
        if not re.fullmatch(r"[0-9a-z_]{1,16}", str(c.get("id", ""))) or c["id"] in seen:
            errors.append(f"cars[{i}]: id: 1-16 lowercase letters, digits or _, unique")
        seen.add(c.get("id"))
        if c.get("kind") not in CAR_CLASSES:
            errors.append(f"cars[{i}]: kind: one of {', '.join(CAR_CLASSES)}")
        if not HEX.match(str(c.get("colour", ""))):
            errors.append(f"cars[{i}]: colour: #rrggbb")
        if not all(isinstance(c.get(k), (int, float)) and math.isfinite(c[k]) and abs(c[k]) < 30000 for k in ("x", "z", "yaw")):
            errors.append(f"cars[{i}]: x, z, yaw: numbers")
        if c.get("source") not in ("photo", "dbgt", "survey", "ortho"):
            errors.append(f"cars[{i}]: source: photo, dbgt, survey or ortho")
    return errors


def validate_all() -> dict[str, list[str]]:
    build_generated_models()   # always: a generated model may have a stale committed GLB to overwrite
    report = {}
    if PARKING.exists():
        try:
            report[str(PARKING.relative_to(ROOT))] = validate_parking(json.loads(PARKING.read_text()))
        except json.JSONDecodeError as e:
            report[str(PARKING.relative_to(ROOT))] = [f"invalid JSON: {e}"]
    if ROADS.exists():
        try:
            report[str(ROADS.relative_to(ROOT))] = validate_roads(json.loads(ROADS.read_text()))
        except json.JSONDecodeError as e:
            report[str(ROADS.relative_to(ROOT))] = [f"invalid JSON: {e}"]
    for p in sorted(BUILDING_OVERRIDES.glob("*.json")):
        try:
            report[str(p.relative_to(ROOT))] = validate_building(json.loads(p.read_text()))
        except json.JSONDecodeError as e:
            report[str(p.relative_to(ROOT))] = [f"invalid JSON: {e}"]
    for p in sorted(MODELS.glob("*/model.json")):
        try:
            report[str(p.relative_to(ROOT))] = validate_model(json.loads(p.read_text()), p.parent / "model.glb")
        except json.JSONDecodeError as e:
            report[str(p.relative_to(ROOT))] = [f"invalid JSON: {e}"]
    for p in sorted(OWN_PHOTOS.glob("*.json")):
        meta = json.loads(p.read_text())
        errs = []
        if meta.get("license") != "CC BY-SA 4.0":
            errs.append("own photos are shared as CC BY-SA 4.0")
        if not (OWN_PHOTOS / f"{p.stem}.jpg").exists():
            errs.append("image missing")
        report[str(p.relative_to(ROOT))] = errs
    return report
