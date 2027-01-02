"""Decode every exported track, including held poses. Check geometry, contact and motion."""

import struct
import json
import zipfile

import numpy as np
from scipy.spatial.transform import Rotation
from pack import OUT, roles, clips


def check_guard(source, points, ids, matrices):
    """Measure the actual rear wooden plate and handle after decoding IQM."""
    names = source["joints"].tolist()
    index = names.index("hand.L")
    palette = list(json.loads(str(source["palette"])))

    def vertices(label):
        return points[(ids == index) & (source["material"] == palette.index(label))]

    plate = vertices("Oak")
    leather = vertices("Hide")
    # The long bar protrudes at both ends of the closed hand.
    ends = np.stack(
        [leather[np.isclose(leather[:, 0], x)].mean(0) for x in (leather[:, 0].min(), leather[:, 0].max())]
    )
    axis = ends[1] - ends[0]
    axis /= np.linalg.norm(axis)
    normal = np.linalg.eigh(np.cov(plate.T))[1][:, 0]
    center = plate.mean(0)
    if normal @ (center - ends.mean(0)) < 0:
        normal *= -1
    q = 0
    count = 0
    worst = 0
    for name, clip in clips.items():
        end = q + len(clip["frames"])
        if name.startswith("Guard"):
            sample = matrices[q:end, index]
            outward = sample[:, :, :3] @ normal
            upright = sample[:, :, :3] @ axis
            plate_position = sample @ np.append(center, 1)
            # The plate covers the chest, not the outside of the upper arm.
            assert np.all(plate_position[:, 0] > 0) and np.all(
                abs(plate_position[:, 1]) < np.ptp(plate[:, 1]) / 2
            )
            deviation = np.linalg.norm(outward[:, 1:], axis=1)
            assert np.allclose(outward, [1, 0, 0], atol=0.0002) and np.allclose(
                upright, [0, 0, 1], atol=0.0002
            )
            worst = max(worst, np.degrees(np.arcsin(deviation.max())))
            count += end - q
        q = end
    assert count > 0, "Missing guard clips"
    print(f"{count} defensive samples, maximum plate angle {worst:.5f} degrees")


def decoded_tracks(buf, source):
    header = struct.unpack_from("<16s27I", buf)
    assert header[0] == b"INTERQUAKEMODEL\0" and header[1:3] == (2, len(buf))
    count, joint_count, n, channels = header[9], header[14], header[20], header[21]
    assert joint_count == header[16] and channels == joint_count * 7
    assert n == len(source["matrices"])
    elem = {}
    for k in range(header[8]):
        key, _, kind, size, pos = struct.unpack_from("<5I", buf, header[10] + 20 * k)
        elem[key] = np.frombuffer(buf, "<f4" if kind == 7 else "u1", count * size, pos).reshape(count, size)
    points = elem[0]
    ids = elem[4][:, 0]
    assert np.array_equal(points, source["position"])
    assert np.array_equal(ids, source["bone"]) and np.all(elem[5][:, 0] == 255)
    offsets = []
    scales = []
    for i in range(joint_count):
        parent, mask, *data = struct.unpack_from("<iI20f", buf, header[17] + 88 * i)
        assert parent == -1 and mask == 127
        offsets.append(data[:7])
        scales.append(data[10:17])
    keys = np.frombuffer(buf, "<u2", n * channels, header[22]).reshape(n, joint_count, 7)
    decoded = keys * np.array(scales) + np.array(offsets)
    rot = Rotation.from_quat(decoded[:, :, 3:].reshape(-1, 4)).as_matrix().reshape(n, joint_count, 3, 3)
    matrices = np.concatenate((rot, decoded[:, :, :3, None]), 3)
    return points, ids, matrices


def decode(buf, source, role):
    points, ids, matrices = decoded_tracks(buf, source)
    n, joint_count = matrices.shape[:2]
    assert n == sum(len(clip["frames"]) for clip in clips.values())
    if role == "Domingo":
        check_guard(source, points, ids, matrices)
    reference = source["matrices"][:, :, :3]
    error = abs(matrices - reference)
    assert error[:, :, :, :3].max() < 0.0002 and error[:, :, :, 3].max() < 0.02
    q = 0
    held = []
    for name, clip in clips.items():
        end = q + len(clip["frames"])
        if np.ptp(matrices[q:end], axis=0).max() < 0.0001:
            held.append(name)
        q = end
    assert held == [k for k, v in clips.items() if len(v["frames"]) == 1]
    low = np.full(n, np.inf)
    for j in range(joint_count):
        vertices = points[ids == j]
        for q in range(0, n, 48):
            batch = matrices[q : q + 48, j, 2]
            z = batch[:, :3] @ vertices.T + batch[:, 3:]
            low[q : q + 48] = np.minimum(low[q : q + 48], z.min(1))
    return float(low.min()), float(error[:, :, :, 3].max()), len(clips) - len(held), len(held)


if __name__ == "__main__":
    with zipfile.ZipFile(OUT / "rehearsal.pk3") as pk:
        for role in roles:
            with np.load(OUT / role / "motion.npz") as f:
                low, err, moving, held = decode(pk.read("models/review/" + role.lower() + ".iqm"), f, role)
            assert low >= -0.01, f"{role} penetrates the floor by {-low} cm"
            print(
                f"{role}: {moving} motions, {held} held, min Z {low:.4f} cm, max translation error {err:.4f} cm"
            )
