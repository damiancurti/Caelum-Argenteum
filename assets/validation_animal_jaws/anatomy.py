"""Check both ear tips against the nape and count the digits on the four exported caiman feet."""

import argparse
import json
from pathlib import Path
from zipfile import ZipFile
import numpy as np
from scipy.sparse import coo_array
from scipy.sparse.csgraph import connected_components
from geometry import read_model


def parts(game, kind):
    mesh = read_model(game.read(f"models/caelum/fauna/{kind}.md3"))[0]
    p, remap = np.unique(mesh.positions[0], axis=0, return_inverse=True)
    f = remap[mesh.faces]
    a, b, c = f.T
    graph = coo_array(
        (np.ones(len(a) * 3), (np.r_[a, b, c], np.r_[b, c, a])), shape=(len(p), len(p))
    )
    count, labels = connected_components(graph, directed=False)
    return [(p[labels == i], p[f[labels[f[:, 0]] == i]]) for i in range(count)]


def outer_y(tri, x, z):
    v = tri[:, :, ::2].astype(float)
    u = v[:, 0] - v[:, 2]
    w = v[:, 1] - v[:, 2]
    off = [x, z] - v[:, 2]
    det = u[:, 0] * w[:, 1] - u[:, 1] * w[:, 0]
    nz = abs(det) > 1.0e-6
    a = np.divide(
        off[:, 0] * w[:, 1] - off[:, 1] * w[:, 0], det, where=nz, out=np.zeros(len(tri))
    )
    b = np.divide(
        u[:, 0] * off[:, 1] - u[:, 1] * off[:, 0], det, where=nz, out=np.zeros(len(tri))
    )
    ok = nz & (a >= -0.0001) & (b >= -0.0001) & (a + b <= 1.0001)
    yy = (
        tri[:, 2, 1]
        + a * (tri[:, 0, 1] - tri[:, 2, 1])
        + b * (tri[:, 1, 1] - tri[:, 2, 1])
    )
    return np.abs(yy[ok]).max() if ok.any() else np.nan


def ears(game):
    comps = parts(game, "manedwolf")
    # The trunk, neck and skull are connected shells that span both sides of the animal.
    solid = np.vstack(
        [
            tri
            for p, tri in comps
            if p[:, 1].min() < -3
            and p[:, 1].max() > 3
            and p[:, 2].max() > 37
            and p[:, 0].max() > 12
            and p[:, 0].min() < 15
        ]
    )
    skull_top = float(solid[:, :, 2].max())
    results = []
    for side in (-1, 1):
        candidates = [
            p
            for p, _ in comps
            if np.min(side * p[:, 1]) > 2
            and p[:, 2].min() > 34
            and p[:, 2].max() > 41
            and p[:, 0].min() < 17
            and p[:, 0].max() > 21
        ]
        assert len(candidates) == 1
        lobe = candidates[0]
        root = lobe[lobe[:, 0] > lobe[:, 0].max() - 0.03].mean(axis=0)
        tips = lobe[lobe[:, 0] < lobe[:, 0].min() + 0.2]
        setback = root[0] - tips[:, 0].mean()
        descent = root[2] - tips[:, 2].mean()
        offsets = [side * y - outer_y(solid, x, z) for x, y, z in tips]
        assert (
            setback > 5
            and descent > 2
            and skull_top > lobe[:, 2].max()
            and max(offsets) < 1.25
        ), (setback, descent, offsets)
        results.append(
            dict(
                side=side,
                tip_setback=float(setback),
                tip_descent=float(descent),
                highest_point_below_crown=float(skull_top - lobe[:, 2].max()),
                max_tip_skin_clearance=float(max(offsets)),
            )
        )
    return results


def feet(game):
    comps = parts(game, "caiman")
    result = {}
    for side in (-1, 1):
        for fore in (True, False):
            which = "front" if fore else "hind"
            arrays = [
                p
                for p, _ in comps
                if min(side * p[:, 1]) > 2
                and (min(p[:, 0]) > 0 if fore else max(p[:, 0]) < 0)
            ]
            # Distal rods diverge below the heel; exclude short terminal claws and the near-flat basal web.
            toes = [
                p
                for p in arrays
                if (
                    p[:, 2].max() < 1.45
                    and np.ptp(p[:, 2]) > 0.7
                    and np.ptp(p[:, 0]) > 2
                    and min(side * p[:, 1]) > 8
                )
            ]
            webs = [
                p
                for p in arrays
                if p[:, 2].max() < 1
                and np.ptp(p[:, 2]) < 0.4
                and np.ptp(p[:, 0]) > 2
                and np.ptp(side * p[:, 1]) > 3.5
            ]
            knee = [
                p
                for p in arrays
                if p[:, 2].min() > 2.9
                and 5 < p[:, 2].max() < 7
                and np.ptp(p[:, 0]) > 2.5
                and (side * p[:, 1]).min() > 8
            ]
            chain = [
                p
                for p in arrays
                if p[:, 2].min() < 1
                and p[:, 2].max() > 6
                and (side * p[:, 1]).max() > 13
            ]
            assert (
                len(knee) == 1
                and len(chain) == 1
                and len(toes) == (5 if fore else 4)
                and bool(webs) == (not fore)
            )
            pivot = (knee[0].min(axis=0) + knee[0].max(axis=0)) / 2
            limb = chain[0]
            root = limb[(side * limb[:, 1] < 6.7) & (limb[:, 2] > 5)].mean(axis=0)
            ends = np.vstack(toes)
            # The fore elbow points rearward and the hind knee forward. All feet spread beyond both joints.
            assert (root[0] - pivot[0] > 2 if fore else pivot[0] - root[0] > 2) and (
                side * ends[:, 1]
            ).max() > side * pivot[1] + 3
            result[f"{which}_{side}"] = dict(
                digits=len(toes),
                web=bool(webs),
                joint_x_relative_to_root=float(pivot[0] - root[0]),
                outermost_digit_y=float(max(side * ends[:, 1])),
                highest_digit_z=float(ends[:, 2].max()),
            )
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("game", type=Path)
    p.add_argument("dest", type=Path)
    a = p.parse_args()
    with ZipFile(a.game) as game:
        record = dict(maned_wolf_ears=ears(game), caiman_feet=feet(game))
    a.dest.write_text(json.dumps(record, indent=2) + "\n", encoding="utf8")
    print(a.dest)
