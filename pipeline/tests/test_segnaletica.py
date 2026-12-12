import importlib.util
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline"))
sys.path.insert(0, str(ROOT / "assets" / "src"))

from overrides import validate_model  # noqa: E402


def _module():
    spec = importlib.util.spec_from_file_location("segnaletica", ROOT / "assets" / "src" / "segnaletica.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_entry_signs_build_valid_models(tmp_path):
    seg = _module()
    seg.MODELS = tmp_path                       # build into a temporary folder, not over the published models
    import road_signs
    for slug, posts in seg.POSTS.items():
        for x, z, y, yaw, signs, _ in posts:
            assert all(s in road_signs.SIGNS for s in signs), signs
            assert -math.pi - 1e-3 <= yaw <= math.pi + 1e-3
        spec = seg.build(slug)
        assert validate_model(spec, tmp_path / slug / "model.glb") == []
        # the client loads a model within 450 m of its origin: every post must be well inside that
        assert all(math.hypot(x - spec["x"], z - spec["z"]) < 150 for x, z, *_ in posts)
        assert len(spec["collide"]) == len(posts)


def test_every_town_limit_has_both_signs():
    seg = _module()
    for slug, posts in seg.POSTS.items():
        names = [s for p in posts for s in p[4]]
        assert names.count("cartello_inizio_carloforte") == names.count("cartello_fine_carloforte") >= 1, slug
