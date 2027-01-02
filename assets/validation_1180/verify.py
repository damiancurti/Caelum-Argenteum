"""Check both isolated overlays and the original IQM animation dependencies."""

import csv
import hashlib
import json
import struct

import numpy as np
from audit import signatures
from catalog import OUT, SRC, companions, index, jobs


def skeleton(b):
    h = struct.unpack_from("<27I", b, 16)
    joints = []
    for i in range(h[13]):
        name, parent = struct.unpack_from("<Ii", b, h[14] + 48 * i)
        joints.append((b[h[4] + name :].split(b"\0", 1)[0], parent))
    return joints


def verify():
    models = index()
    joint_order = None
    counts = {}
    for f, actor in [
        ("rig/motion", "CaelumPlayer"),
        ("rig/town/work", "CaelumTownFigure"),
        ("social/motion", "CaelumSocialBody"),
    ]:
        p = "models/caelum/" + f + ".iqm"
        b = (SRC / p).read_bytes()
        h = struct.unpack_from("<27I", b, 16)
        if joint_order is None:
            joint_order = skeleton(b)
        assert joint_order == skeleton(b) and h[13] == h[15]
        assert 0 < h[21] < h[21] + h[19] * h[20] * 2 <= len(b)
        assert not any((OUT / key / p).exists() for key in ("overlay", "companions"))
        prefix = "models/caelum/" + f.split("/")[0] + "/"
        referenced = {
            n for path, n in models[actor].values() if path.endswith(".iqm") and path.startswith(prefix)
        }
        if actor == "CaelumSocialBody":
            pipe = {
                n
                for path, n in models["CaelumPlayer"].values()
                if path.endswith(".iqm") and path.startswith(prefix)
            }
            assert pipe and pipe <= referenced
        assert referenced == set(range(h[19]))
        counts[f] = h[19]
    print("Animation frames", counts, flush=True)
    table = []
    for folder, file, func in [("overlay", "models", jobs), ("companions", "companions", companions)]:
        records = json.loads((OUT / (file + ".json")).read_bytes())
        assert set(records) == set(func(models))
        for path, entry in records.items():
            obj = (OUT / folder / path).read_bytes()
            src = (SRC / path).read_bytes()
            assert (
                hashlib.sha256(src).hexdigest() == entry["source"]
                and hashlib.sha256(obj).hexdigest() == entry["result"]
            ), path
            if path.endswith(".iqm"):
                assert skeleton(obj) == joint_order == skeleton(src), path
                h = struct.unpack_from("<27I", obj, 16)
                assert h[1] == len(obj) and h[8] == entry["vertices"] + entry["added"]
                for i in range(h[7]):
                    k, _, _, stride, o = struct.unpack_from("<5I", obj, h[9] + 20 * i)
                    if k == 4:
                        assert max(obj[o : o + stride * h[8]]) < h[13]
                    if k == 5:
                        assert np.all(
                            np.frombuffer(obj, np.uint8, h[8] * stride, o).reshape(-1, stride).sum(1) == 255
                        ), path
            else:
                assert struct.unpack_from("<i", obj, 76)[0] == entry["frames"]
                assert struct.unpack_from("<i", obj, 104)[0] == len(obj)
            table.append(
                [
                    path,
                    folder,
                    entry["frames"],
                    entry["changes"],
                    entry["vertices"],
                    entry["added"],
                    entry["source"],
                    entry["result"],
                ]
            )
    with (OUT / "files.csv").open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.writer(stream)
        writer.writerow(
            [
                "File",
                "Overlay",
                "MD3 frames",
                "MD3 position transitions",
                "Source vertices",
                "Added vertices",
                "Source SHA-256",
                "Review SHA-256",
            ]
        )
        writer.writerows(table)
    palomo = models["CaelumPalomo"]
    idle = [palomo["PAID", chr(67 + k), 0] for k in range(16)]
    source = idle[0][0]
    sig = signatures(source, json.loads((OUT / "models.json").read_bytes())[source])
    print(
        "Palomo runtime idle",
        len(idle),
        "keys,",
        len({sig[i] for p, i in idle if p == source}),
        "distinct shapes",
    )
    print("Checked", len(table), "files,", len(joint_order), "bones")


if __name__ == "__main__":
    verify()
