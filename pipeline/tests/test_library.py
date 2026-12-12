import json
import re
from pathlib import Path

LIB = Path(__file__).resolve().parents[2] / "assets" / "library"


def test_every_listed_asset_has_its_files():
    index = json.loads((LIB / "index.json").read_text())
    names = [a["name"] for a in index]
    assert len(names) == len(set(names))
    for a in index:
        assert re.fullmatch(r"[a-z0-9_]{1,40}", a["name"]), a["name"]       # as the edit server accepts them
        assert (LIB / f"{a['name']}.glb").exists() and (LIB / f"{a['name']}_lo.glb").exists(), a["name"]
        assert a.get("label") and a.get("category"), a["name"]
        if not a.get("hidden"):
            assert (LIB / "icons" / f"{a['name']}.png").exists(), a["name"]


def test_road_signs_and_trees_are_in_the_catalogue():
    index = {a["name"]: a for a in json.loads((LIB / "index.json").read_text())}
    signs = [a for a in index.values() if a["category"] == "Cartelli stradali" and not a.get("hidden")]
    assert len(signs) > 80
    assert {"Pericolo", "Precedenza", "Divieto", "Obbligo", "Indicazione", "Direzioni"} <= {a.get("group") for a in signs}
    for name in ("albero_palma", "albero_pino", "albero_ficus", "albero_olivo", "albero_oleandro"):
        assert index[name]["category"] == "Alberi e piante"
    assert index["sign_stop"]["hidden"]                     # an older name, still loadable
