"""The main road signs at the three ways into Carloforte, built from code at publish time.

Three placed models, one for each place where a provincial road leaves the town:
- segnaletica_ingresso_nord: SP 101 towards La Punta, at the fork north of the town;
- segnaletica_ingresso_sud: SP 103 towards Le Colonne, where it leaves the coast road south of the marina;
- segnaletica_ingresso_sud_ovest: SP 102 (La Caletta) and SP 104 (Capo Sandalo), past the fork by the salt pans;
  the direction signs there stand on the island between the two branches.

Where. The town limit is where the regional DBGT road network (dbgt_10k_22 elemento_stradale) changes a provincial
road from "strada urbana di scorrimento" to "strada extraurbana secondaria": the Codice della Strada classes, which
change at the limit of the centro abitato. There each road gets the "inizio centro abitato" sign for the traffic
coming in and the "fine centro abitato" sign for the traffic going out, each on its own right-hand side; before the
forks, white direction signs (Centro, Imbarco traghetti) for who comes in and brown tourist ones (Tonnara La Punta,
Le Colonne, Faro di Capo Sandalo, Cala Fico, La Caletta) for who goes out. These are the signs the Codice della
Strada asks for there, not a survey of the signs that stand there today: the exact spots are to be checked on site.

How the posts were placed (assets/src/segnaletica_posti.py, numbers below): along the DBGT centreline, a set distance
from the class change; across, 0.8 m past the edge of the asphalt drawn by the game (the red channel of the
published ground masks, which follow the 2022 orthophoto) but in front of the first DBGT wall met going out from the
centreline, and clear of the buildings the game draws, on the right of the traffic the sign speaks to, face towards
that traffic. Ground: the lowest of five samples of the published terrain tiles around the post.

The signs are the ones of the editor's library (assets/src/road_signs.py): same faces, posts and sizes.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import trimesh

sys.path.insert(0, str(Path(__file__).resolve().parent))
import road_signs  # noqa: E402

MODELS = Path(__file__).resolve().parents[1] / "models"

# slug: [(x, z, ground y, yaw, signs on the post from the top, what it is for)]; yaw as in the game: the face
# looks along (sin yaw, cos yaw), towards the traffic it speaks to
POSTS = {
    "segnaletica_ingresso_nord": [
        (3142.56, -2477.85, 30.43, 1.943, ['cartello_fine_carloforte'],
         'SP 101 outward, past the fork'),
        (3145.84, -2469.46, 29.42, -1.199, ['cartello_inizio_carloforte'],
         'SP 101 inward'),
        (3129.54, -2457.18, 30.28, -0.843, ['cartello_dir_centro_dx', 'cartello_dir_traghetti_dx'],
         'SP 101 inward, before the fork: town to the right'),
        (3159.13, -2445.39, 26.32, -0.573, ['cartello_dir_la_punta_sx'],
         'coming up from the town, before the fork: SP 101 to the left'),
    ],
    "segnaletica_ingresso_sud": [
        (3669.46, 50.62, 1.12, -2.851, ['cartello_fine_carloforte'],
         'SP 103 outward'),
        (3677.24, 48.29, 1.14, 0.291, ['cartello_inizio_carloforte'],
         'SP 103 inward'),
        (3682.55, 65.49, 1.15, 0.291, ['cartello_dir_centro_sx', 'cartello_dir_traghetti_sx'],
         'SP 103 inward, before the coast road: town to the left'),
        (3635.0, -5.99, 0.8, -2.443, ['cartello_dir_le_colonne_dx'],
         'coast road from the town, before the fork: SP 103 to the right'),
    ],
    "segnaletica_ingresso_sud_ovest": [
        (2696.46, 1230.24, 3.08, -3.142, ['cartello_fine_carloforte'],
         'SP 102 outward (La Caletta)'),
        (2705.06, 1230.24, 3.44, 0.0, ['cartello_inizio_carloforte'],
         'SP 102 inward'),
        (2569.61, 1207.15, 2.84, 2.016, ['cartello_fine_carloforte'],
         'SP 104 outward (Capo Sandalo)'),
        (2575.65, 1215.16, 2.77, -1.125, ['cartello_inizio_carloforte'],
         'SP 104 inward'),
        (2671.8, 1135.0, 2.57, 2.85, ['cartello_dir_capo_sandalo_dx', 'cartello_dir_cala_fico_dx', 'cartello_dir_la_caletta_sx'],
         'on the island between the two branches, facing who comes from the town: SP 104 to the right, SP 102 to the left'),
    ],
}

NAMES = {
    "segnaletica_ingresso_nord": "Road signs at the north way into Carloforte (SP 101 to La Punta): town limit, directions",
    "segnaletica_ingresso_sud": "Road signs at the south way into Carloforte (SP 103 to Le Colonne): town limit, directions",
    "segnaletica_ingresso_sud_ovest": "Road signs at the south-west ways into Carloforte (SP 102 to La Caletta, SP 104 to "
                                      "Capo Sandalo): town limits, directions",
}

SINK = 0.1          # the post goes this far into the ground, for the slope under it

SOURCES = [
    {"photo": "dbgt:dbgt_10k_22_v05_01_elemento_stradale",
     "note": "Regione Sardegna DBGT 10k 2022, road elements: the provincial roads 101-104 and the points where their "
             "class changes from strada urbana di scorrimento to strada extraurbana secondaria (the town limit)"},
    {"photo": "ortho:Regione Sardegna 2022",
     "note": "road edges, verges and forks at the three places (through the published ground masks)"},
]


def origin(posts) -> tuple[float, float, float]:
    xs, zs, ys = [p[0] for p in posts], [p[1] for p in posts], [p[2] for p in posts]
    return round((min(xs) + max(xs)) / 2, 1), round((min(zs) + max(zs)) / 2, 1), round(min(ys), 2)


def build(slug: str) -> dict:
    """the model's GLB and model.json; returns the model.json dict"""
    posts = POSTS[slug]
    ox, oz, oy = origin(posts)
    parts: dict[str, tuple] = {}
    collide = []
    for k, (x, z, y, yaw, signs, _) in enumerate(posts):
        plates = [pl for s in signs for pl in road_signs.SIGNS[s][2]]
        faces = road_signs.faces_of(plates)
        top = road_signs.BOTTOM + sum(pl[2] for pl in plates) + road_signs.GAP * (len(plates) - 1) + 0.07
        dy = y - oy - SINK
        # the sign's face looks along +z; the game turns a model by yaw so that +z looks along (sin yaw, cos yaw)
        m = trimesh.transformations.translation_matrix((x - ox, dy, z - oz)) @ \
            trimesh.transformations.rotation_matrix(yaw, (0, 1, 0))
        for mat, meshes in road_signs.sign_parts(f"{slug}_{k}", plates, faces):
            moved = []
            for mesh in meshes:
                mesh = mesh.copy()
                uv = mesh.metadata.get("uv")
                mesh.apply_transform(m)
                if uv is not None:
                    mesh.metadata["uv"] = uv
                moved.append(mesh)
            parts.setdefault(mat.name, (mat, []))[1].extend(moved)
        r = 0.06
        collide.append({"box": [round(x - ox - r, 2), round(z - oz - r, 2), round(x - ox + r, 2), round(z - oz + r, 2)],
                        "top": round(dy + top, 2)})
    out = MODELS / slug
    info = road_signs.save(slug, list(parts.values()), out / "model.glb")
    spec = {"name": NAMES[slug], "x": ox, "z": oz, "y": oy, "yaw": 0.0, "collide": collide,
            "sources": SOURCES, "license": "CC BY-SA 4.0", "author": "Francesco"}
    (out / "model.json").write_text(json.dumps(spec, indent=1, ensure_ascii=False) + "\n")
    print(f"{slug}: {len(posts)} posts, {info['triangles']} triangles, {len(parts)} materials")
    return spec


def build_glbs() -> list[str]:
    for slug in POSTS:
        build(slug)
    return list(POSTS)


if __name__ == "__main__":
    build_glbs()
