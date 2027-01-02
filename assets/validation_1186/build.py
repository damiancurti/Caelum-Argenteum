"""Assemble all the rehearsal actors. Keep campaign resources outside the output."""

import sys, os

os.environ["OPENBLAS_NUM_THREADS"] = "1"
import csv
from concurrent.futures import ProcessPoolExecutor
from types import SimpleNamespace
from scipy.spatial import ConvexHull
import numpy as np
from sculpt import HERE, OUT, pack, pilot
from people import biped, figures
from wardrobe import OUTFITS

sys.path.insert(0, str(HERE.parent / "validation_1180"))
import catalog

animals = {
    int(r["station"]): r
    for r in csv.DictReader((HERE / "animals.tsv").read_text("utf8").splitlines(), delimiter="\t")
}
retained = {74: "Argento", 75: "Caella", 76: "Ronnie", 77: "Rulo", 106: "Domingo", 108: "Minotauro"}
copies = {88: 87, 89: 33, 90: 33, **dict(enumerate([1, 2, 5, 6, 3, 4, 7, 8, 9, 10, 11, 12, 13, 14], 92))}
names = [t for _, t in catalog.room.roster()]
names[105] = "Domingo"
names += ["Minotauro"] + [animals[i]["name"] if i in animals else "Trabajador" for i in range(109, 140)]
names += [outfit["name"] for outfit in OUTFITS.values()]
assert set(range(1, len(names) + 1)) == set(figures) | set(animals) | set(copies) | set(retained) | set(
    OUTFITS
)


def settle(a):
    # The convex hull has the same support plane as the full surface.
    m = a["matrices"]
    low = np.full(len(m), np.inf)
    for j in range(len(a["joints"])):
        points = a["position"][a["bone"] == j]
        if len(points) > 256:
            points = points[ConvexHull(points).vertices]
        z = m[:, j, 2, :3] @ points.T + m[:, j, 2, 3:4]
        low = np.minimum(low, z.min(1))
    if len(a.get("length", [])) == 8:
        falling = int(sum(a["length"][:-2]))
        low[falling:] -= max(0.0, low[falling]) * np.linspace(1, 0, len(m) - falling)
        m[:falling, :, 2, 3] -= np.minimum(0, low[:falling, None])
        m[falling:, :, 2, 3] -= low[falling:, None]
    else:
        m[:, :, 2, 3] -= np.minimum(0, low[:, None])


def body(slot):
    if slot == 91:
        import automaton
        data = automaton.build()
        settle(data)
    elif slot in retained:
        data = dict(pilot(retained[slot]))
    elif slot in figures or slot in OUTFITS:
        data = biped(slot)
        settle(data)
    else:
        from beasts import creature

        data = creature(slot, animals[slot])
        settle(data)
    if slot not in animals:
        data["label"] = np.array(pack.labels)
        data["length"] = np.array([len(x["frames"]) for x in pack.clips.values()])
        data["tics"] = np.array([x["tics"] for x in pack.clips.values()])
    return data


def encode(data):
    p = data["position"]
    b = data["bone"]
    f = data["faces"]
    slot = data["material"].astype("i4")
    assert np.isfinite(p).all() and f.max() < len(p) and f.min() >= 0
    assert not np.any(np.ptp(slot[f], axis=1))
    x, y, z = p.T
    uv = np.stack(
        [
            (slot % 8 + np.clip(0.5 + (y + 0.41 * x) / 360, 0.02, 0.98)) / 8,
            (slot // 8 + np.clip(0.26 + (z - 0.27 * x) / 360, 0.02, 0.98)) / 8,
        ],
        1,
    )
    part = SimpleNamespace(positions=p[None], faces=f, uv=uv)
    ids = np.zeros((len(b), 4), "u1")
    ids[:, 0] = b
    weights = np.zeros_like(ids)
    weights[:, 0] = 255
    m = data["matrices"]
    assert len(m) == sum(data["length"])
    return pack.encode_iqm([part], ids, weights, list(data["joints"]), (m[:, :, :3, :3], m[:, :, :3, 3]))


def save(i):
    a = body(i)
    model = encode(a)
    stem = OUT / "actors" / str(i)
    if "--check" in sys.argv:
        assert stem.with_suffix(".iqm").read_bytes() == model, i
        with np.load(stem.with_suffix(".npz")) as src:
            for k, v in a.items():
                assert np.array_equal(src[k], v), (i, k)
    else:
        np.savez(stem.with_suffix(".npz"), **a)
        stem.with_suffix(".iqm").write_bytes(model)
    return i, len(a["faces"])


if __name__ == "__main__":
    (OUT / "actors").mkdir(parents=True, exist_ok=True)
    order = [int(x) for x in sys.argv[1:] if x.isdigit()] or sorted(
        set(figures) | set(retained) | set(OUTFITS) | (set() if "--people" in sys.argv else set(animals))
    )
    with ProcessPoolExecutor(4) as pool:
        for i, n in pool.map(save, order):
            print(i, n, names[i - 1], flush=True)
