"""Correlate each sampled engine state with actual per-frame vertex positions."""

import hashlib
import json
import re
import struct
from collections import defaultdict

import numpy as np
from catalog import OUT, SRC, index, profile, read, stations


def traces(path):
    s = read(path / "motor.log")
    names = {int(k): tag for tag, k in re.findall(r"^LOOKUP (\S+) (\d+)", s, re.MULTILINE)}
    audit = {
        int(row[0]): list(map(int, row[1:]))
        for row in re.findall(r"HALL audit (\d+) (\d+) (\d+) (\d+) (\d+) (\d+)", s)
    }
    seq = defaultdict(list)
    for r in re.findall(r"^SAMPLE (\d+) (\d+) (\d+) (\d+) (\d+)", s, re.MULTILINE):
        station, step, tic, sprite, frame = map(int, r)
        seq[station, step].append((tic, names.get(sprite, "?" + str(sprite)), chr(frame + 65)))
    assert len(audit) == 107 and all(v[0] for v in audit.values())
    return seq, audit


def signatures(path, meta):
    source = (SRC / path).read_bytes()
    result = (OUT / "overlay" / path).read_bytes()
    assert hashlib.sha256(source).hexdigest() == meta["source"]
    assert hashlib.sha256(result).hexdigest() == meta["result"]
    stages, _, ns, _, _, _, s, _ = struct.unpack_from("<8i", source, 76)
    other = s
    digests = [hashlib.sha256() for _ in range(stages)]
    for _ in range(ns):
        _, n, sh, nv, nt, _ot, os, st, ov, size = struct.unpack_from("<10i", source, s + 68)
        _, m, sh2, nv2, nt2, _ot2, os2, st2, ov2, size2 = struct.unpack_from("<10i", result, other + 68)
        assert n == m == stages and sh2 == sh and nt2 == 4 * nt and nv2 > nv
        assert result[other + os2 : other + os2 + sh * 68] == source[s + os : s + os + sh * 68]
        assert result[other + st2 : other + st2 + nv * 8] == source[s + st : s + st + nv * 8]
        vertices = np.frombuffer(source, "<i2", n * nv * 4, s + ov).reshape(n, nv, 4)
        new = np.frombuffer(result, "<i2", n * nv2 * 4, other + ov2).reshape(n, nv2, 4)
        assert np.array_equal(new[:, :nv], vertices)
        for h, v in zip(digests, vertices):
            h.update(v[:, :3].tobytes())
        s += size
        other += size2
    return [h.digest() for h in digests]


def report(folder):
    seq, log = traces(folder)
    meta = json.loads((OUT / "models.json").read_bytes())
    hashes = {}
    result = []
    for i, actor, title, kind, bindings in stations(index()):
        labels = ["Attack", "Alternate", "Move", "Pain", "Fall", "Rest"]
        if i <= 14:
            labels = ["Racial", "Summon", "Discharge", "Seal", "Tarot", "Stun", "Dodge", "Swap", "Reload"]
        if i == 106:
            labels = ["Sit", "Eat", "Drink", "Stand", "Lie down", "Get up"]
        if i == 107:
            labels = [
                "Breathe",
                "Walk",
                "Run",
                "Talk",
                "Laugh",
                "Anger",
                "Joy",
                "Surprise",
                "Sadness",
                "Thought",
                "Pain",
                "Fall",
                "Seated",
                "Lying",
            ]
        found = []
        files = sorted({p for p, f in bindings.values()})
        for p in files:
            if p not in hashes:
                hashes[p] = signatures(p, meta[p])
        assert all(0 <= f < len(hashes[p]) for p, f in bindings.values())
        assert log[i][1] == (1 << len(labels)) - 1
        if i <= 14:
            racial = 2 if i < 3 else 1 if i < 5 else 3 if i < 7 else 0
            assert log[i][3:] == [31, 0xFF0 | (1 << racial)]
        for j, name in enumerate(labels):
            poses = []
            gaps = []
            samples = seq[i, j]
            assert samples and samples[0][0] == 0
            for tic, tag, frame in samples:
                record = tuple(
                    hashes[p][num]
                    for (key, ch, slot), (p, num) in sorted(bindings.items())
                    if key == tag and ch == frame
                )
                if not record:
                    gaps.append(tag + frame)
                else:
                    poses.append(record)
            found.append(
                {"label": name, "unique": len(set(poses)), "gaps": sorted(set(gaps)), "samples": len(samples)}
            )
        result.append(
            {
                "slot": i,
                "title": title,
                "source": actor,
                "model": kind,
                "material": profile(i),
                "changes": log[i][2],
                "steps": found,
                "files": files,
            }
        )
    return result


def differences(before, after):
    # Read pixels only. Hide the subject at the same pose to exclude the room.
    from PIL import Image

    def array(path):
        with Image.open(path) as image:
            a = np.asarray(image, dtype=np.int16)
            h, w = a.shape[:2]
            return a[h // 6 : h * 5 // 6, w // 4 : w * 3 // 4, :3]

    def count(slot):
        def shot(base, prefix):
            return array(base / f"{prefix}{slot:03}.png")

        old = shot(before, "pose")
        new = shot(after, "pose")
        bg = shot(after, "hidden")
        visible = np.max(np.abs(new - bg), axis=2) > 12
        change = visible & (np.max(np.abs(old - new), axis=2) > 6)
        y, x = np.where(visible)
        h, w = visible.shape
        focus = [
            0.25 + (x.min() + x.max()) / (4 * w),
            1 / 6 + (y.min() + y.max()) / (3 * h),
            (x.max() - x.min()) / (2 * w),
            2 * (y.max() - y.min()) / (3 * h),
        ]
        return slot, [int(visible.sum()), int(change.sum()), [round(float(n), 5) for n in focus]]

    from concurrent.futures import ThreadPoolExecutor

    with ThreadPoolExecutor(4) as workers:
        return dict(workers.map(count, range(1, 108)))


def compare():
    before = OUT / read(OUT / "before.txt")
    after = OUT / read(OUT / "after.txt")
    old, checks = traces(before)
    new, review = traces(after)
    assert old == new and checks == review
    data = report(after)
    dif = differences(before, after)
    for row in data:
        row["visible"], row["changed"], row["focus"] = dif[row["slot"]]
        assert not any(t["gaps"] for t in row["steps"])
    print("Identical state traces across both native runs.")
    print(
        "Minimum visible and changed pixels", min(r["visible"] for r in data), min(r["changed"] for r in data)
    )
    assert all(r["visible"] >= 64 and r["changed"] >= 64 for r in data)
    (OUT / "comparison.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), "utf8")
    return data


if __name__ == "__main__":
    compare()
