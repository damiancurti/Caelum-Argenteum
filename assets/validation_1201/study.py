"""Fit the existing modular hair sculpts on both revised human heads for review."""

from pathlib import Path
import json
import sys

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "assets" / part) for part in ("validation_1186", "generators")]
from generate_player_families import hair, player_hair
from sculpt import OUT, Mesh

DEST = ROOT / "build/heads1201/study/actors"


def base(sex):
    with np.load(OUT / "actors" / f"{1+sex}.npz") as body:
        data = dict(body)
    tags = json.loads(str(data["palette"]))
    p, f = data["position"], data["faces"]
    head = data["joints"].tolist().index("head")
    material = np.array(list(tags))[data["material"]]
    locks = np.isin(material, ["Umber", "Chestnut", "Sable", "Ash", "Dark", "HairLight"])
    x, y, z = p.T
    # Both models share hair pigments with the eyebrows and facial hair.
    brow = (x > 5.5) & (abs(y) < 6.5) & (z > 154.9) & (z < 159.8)
    if not sex:
        brow &= (abs(y) < 5.08) & (z < 158.3) & (z > 155.9) & (x > 6.85)
    else:
        # The long front locks cross the brow band. Keep whole eyebrow patches.
        edges = f[locks[f[:, 0]]]
        graph = coo_matrix((np.ones(edges.size), (edges.ravel(), np.roll(edges, 1, axis=1).ravel())),
                           shape=(len(p), len(p)))
        _, component = connected_components(graph, directed=False)
        brow = ~np.isin(component, component[~brow])
    hat = np.isin(material, ["Harness", "EdgeCord", "Button", "Felt", "Revers"])
    keep = (data["bone"] != head) | (~hat & (~locks | brow))
    data["faces"] = f[keep[f].all(axis=1)]
    data["matrices"] = data["matrices"][:1]
    return data, tags, head


def fit(body, tags, head, sex, style):
    # Keep the studio skeleton and dress. Only the preview carries these locks.
    model = Mesh()
    model.set("head")
    for name, color in [("Root", "42251a"), ("Lock", "59321f"), ("Strand", "68432c")]:
        model.paint(name, color, "Umber")
    for i, part in enumerate(hair(sex, style).parts):
        label = "Root" if i == 0 else "Strand" if i % 5 == 1 else "Lock"
        p = np.array(part.vertices, dtype=float)
        x, y, z = p.T
        # Narrow the oversized modular envelope to the revised human temples.
        fall = np.clip((168 - z) / 13, 0, 1)
        x *= 1 - (0.13 if sex else 0.09) * fall
        y *= 1 - (0.12 if sex else 0.09) * fall
        model.add(label, p, np.asarray(part.triangles, np.int32))
    strands = model.arrays()
    palette = dict(tags, **json.loads(strands["palette"]))
    return dict(
        joints=body["joints"], matrices=body["matrices"], palette=json.dumps(palette),
        position=np.vstack([body["position"], strands["position"]]),
        faces=np.vstack([body["faces"], strands["faces"] + len(body["position"])]),
        bone=np.r_[body["bone"], strands["bone"] + head],
        material=np.r_[body["material"], strands["material"] + len(tags)],
    )


if __name__ == "__main__":
    DEST.mkdir(exist_ok=True, parents=True)
    for sex in range(2):
        source = base(sex)
        for style in range(len(player_hair.PROFILES)):
            index = style * 2 + sex
            model = fit(*source, sex, style)
            target = DEST / f"{index}.npz"
            if "--check" in sys.argv:
                with np.load(target) as prev:
                    assert all(np.array_equal(prev[k], v) for k, v in model.items()), index
            else:
                np.savez(target, **model)
            print(index, len(model["faces"]), flush=True)
