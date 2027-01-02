"""Verify actual exported geometry and every sampled track in the complete rehearsal."""

import os

os.environ["OPENBLAS_NUM_THREADS"] = "1"
import struct, sys
import json, zipfile, hashlib
import numpy as np
from scipy.spatial import ConvexHull
from sculpt import HERE, OUT
from assets.validation_1182.verify import decoded_tracks, check_guard


def check_guardian(source, points, ids, matrices):
    """Measure the shield back and hand bar in every decoded guard sample."""
    from sculpt import pack

    wrist = source["joints"].tolist().index("hand.L")
    wood = list(json.loads(str(source["palette"]))).index("wood")
    vertices = points[(ids == wrist) & (source["material"] == wood)]
    # The plate extends beyond the hand bar. The largest gap along depth
    # separates them independently of the scale of the exported figure.
    depths = np.unique(vertices[:, 0])
    split = depths[np.argmax(np.diff(depths))]
    bar = vertices[vertices[:, 0] <= split]
    back = vertices[vertices[:, 0] > split]
    plate = back[np.isclose(back[:, 0], back[:, 0].min())]
    normal = np.linalg.eigh(np.cov(plate.T))[1][:, 0]
    if (plate.mean(0)-bar.mean(0)) @ normal < 0:
        normal = -normal
    # The cap rings include their centre and rim vertices at equal heights.
    axis = np.diff([bar[np.isclose(bar[:, 2], h)].mean(0)
                    for h in (bar[:, 2].min(),bar[:, 2].max())], axis=0)[0]
    axis /= np.linalg.norm(axis)
    offset = count = 0
    worst = 0
    for name, clip in pack.clips.items():
        end = offset+len(clip["frames"])
        if name.startswith("Guard"):
            samples = matrices[offset:end, wrist]
            facing = samples[:, :, :3] @ normal
            upright = samples[:, :, :3] @ axis
            center = samples @ np.append(plate.mean(0), 1)
            assert np.all(center[:, 0] > 0) and np.all(abs(center[:, 1]) < np.ptp(plate[:, 1])/2)
            assert np.allclose(facing, [1,0,0], atol=.0002) and np.allclose(upright, [0,0,1], atol=.0002)
            worst = max(worst, np.degrees(np.arcsin(np.linalg.norm(facing[:, 1:], axis=1).max())))
            count += end-offset
        offset = end
    assert count > 0 and offset == len(matrices)
    print(f"Automaton: {count} defensive samples, maximum plate angle {worst:.5f} degrees")


def check(row, buf):
    with np.load(OUT / "actors" / f"{row['base']}.npz") as a:
        p, ids, m = decoded_tracks(buf, a)
        if row["id"] == 91:
            check_guardian(a, p, ids, m)
        if row["id"] == 106:
            check_guard(a, p, ids, m)
        h = struct.unpack_from("<16s27I", buf)
        triangles = np.frombuffer(buf, "<u4", 3 * h[11], h[12]).reshape(-1, 3)
        assert np.array_equal(a["faces"], triangles)
        delta = np.abs(a["matrices"][:, :, :3] - m)
        assert delta[:, :, :, :3].max() < 0.0002 and delta[:, :, :, 3].max() < 0.02
        assert np.isfinite(m).all()
        z = np.full(len(m), np.inf)
        for j in range(m.shape[1]):
            pts = p[ids == j]
            if len(pts) > 256:
                pts = pts[ConvexHull(pts).vertices]
            z = np.minimum(z, (m[:, j, 2, :3] @ pts.T + m[:, j, 2, 3:4]).min(1))
        assert z.min() > -0.01, (row["id"], z.min())
        offset = 0
        held = []
        for name, count in zip(row["clips"], row["length"], strict=True):
            clip = m[offset : offset + count]
            changing = np.max(np.ptp(clip, axis=0)) > 0.0001
            assert changing == (count > 1), (row["id"], name)
            if not changing:
                held.append(name)
            offset += count
        assert offset == len(m)
        return (
            len(triangles),
            m.shape[1],
            len(m),
            len(row["clips"]) - len(held),
            len(held),
            round(float(z.min()), 5),
            round(float(delta[:, :, :, 3].max()), 5),
            hashlib.sha256(p.tobytes() + triangles.tobytes()).hexdigest(),
            hashlib.sha256(buf).hexdigest(),
        )


def main():
    rows = json.loads((OUT / "cast.json").read_bytes())
    report = {}
    lines = [
        "station\tname\tbody\ttriangles\tjoints\tsamples\tmoving\theld\tmin_z_cm\ttranslation_error_cm\tgeometry_sha256\tiqm_sha256"
    ]
    with zipfile.ZipFile(OUT / "elenco.pk3") as pk:
        for r in rows:
            i = r["base"]
            if i not in report:
                report[i] = check(r, pk.read(f"models/cast/c{i}.iqm"))
            lines.append("\t".join(map(str, [r["id"], r["name"], i, *report[i]])))
    assert len({v[-2] for v in report.values()}) == len(report), "Unexpected shared body"
    data = ("\n".join(lines) + "\n").encode("utf8")
    target = HERE / "evidence.tsv"
    if "--check" in sys.argv:
        assert target.read_bytes() == data
    else:
        target.write_bytes(data)
    print(
        len(rows), "stations", len(report), "bodies", len({r[-1] for r in report.values()}), "different IQMs"
    )
    print(
        "samples",
        sum(r[2] for r in report.values()),
        "min z",
        min(r[5] for r in report.values()),
        "translation error",
        max(r[6] for r in report.values()),
    )


if __name__ == "__main__":
    main()
