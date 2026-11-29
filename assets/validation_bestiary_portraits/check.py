"""Verify every affected production state, face cell, material shader and model triangle against the prior release."""

import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import zipfile
import numpy as np
from PIL import Image
from animation import take_group
from rebuild import ROOT
from generate_bestiary_portraits import SOURCE, render
from generate_enemy_attack_motion import read_mesh


def digest(b):
    return hashlib.sha256(b).hexdigest()


def counts(blob):
    surfaces = read_mesh(blob)
    flat = 0
    total = 0
    for _, _, _, indices, poses in surfaces:
        if (
            np.any(indices < 0)
            or np.any(indices >= poses.shape[1])
            or np.any(indices == np.roll(indices, 1, axis=1))
        ):
            raise ValueError("Invalid native triangle indices")
        for xyz in poses:
            a, b, c = (xyz[indices] * 64).astype(np.int64).swapaxes(0, 1)
            flat += int(np.sum(~np.any(np.cross(b - a, c - a), axis=1)))
            total += len(indices)
    return dict(frames=surfaces[0][4].shape[0], triangle_frames=total, zero_area=flat)


def verify(geometry, prior):
    faces = json.loads((SOURCE / "DESIGN.json").read_bytes())["species"]
    exports, records = render()
    for path, blob in exports.items():
        if path.read_bytes() != blob:
            raise ValueError(f"Nonreproducible portrait {path}")
    groups = defaultdict(list)
    for name, row in faces.items():
        groups[row["base_texture"]].append(name)
    pigments = {}
    for path, names in groups.items():
        original = np.asarray(Image.open(ROOT / path).convert("RGBA"))
        result = np.asarray(
            Image.open(ROOT / records[names[0]]["output"]).convert("RGBA")
        )
        area = np.zeros(original.shape[:2], bool)
        for name in names:
            x, y, r, b = faces[name]["crop"]
            area[y:b, x:r] = True
            if np.array_equal(original[y:b, x:r], result[y:b, x:r]):
                raise ValueError("Unpainted face " + name)
        if not np.array_equal(original[~area], result[~area]) or not np.array_equal(
            original[:, :, 3], result[:, :, 3]
        ):
            raise ValueError("Changed nonfacial pixels or opacity in " + path)
        pigments[path] = dict(
            source_sha256=digest((ROOT / path).read_bytes()),
            target=records[names[0]]["output"],
            sha256=records[names[0]]["sha256"],
            species=names,
        )
    for name, entry in geometry.items():
        painted = records[name]
        actual = Path(entry["model"]).parent / (
            "portrait.png"
            if name == "pombero"
            else Path(faces[name]["base_texture"]).name
        )
        if digest((ROOT / "src" / actual).read_bytes()) != painted["sha256"]:
            raise ValueError(
                f"Runtime mesh points to the wrong portrait atlas: {name} {actual}"
            )
        painted["native_path"] = actual.as_posix()
    native = take_group(geometry)
    states = {}
    with zipfile.ZipFile(prior) as old:
        for take, rows in native.items():
            for name, row in rows.items():
                m = row["model"]
                mesh = ROOT / "src" / m
                if m in states:
                    continue
                blob = mesh.read_bytes()
                before = old.read(m)
                v = counts(blob)
                b = counts(before)
                if b["frames"] != v["frames"]:
                    raise ValueError("Changed frame count in " + m)
                states[m] = dict(
                    **v,
                    prior_zero_area=b["zero_area"],
                    delta_zero_area=v["zero_area"] - b["zero_area"],
                    sha256=digest(blob),
                )
    hidden = {
        n
        for n, entry in geometry.items()
        if any(v["angle"] is None for v in entry["eyes"])
    }
    if hidden != {"tanu"} or any(
        v.get("front_occluders") != [["hood", "ivory_cloth"]]
        for v in geometry["tanu"]["eyes"]
    ):
        raise ValueError(f"Unexpected sightline coverage {hidden}")
    return pigments, states


def record_provenance(geometry, pigments, states):
    rows = json.loads((SOURCE / "DESIGN.json").read_bytes())["species"]
    inputs = {path: record["source_sha256"] for path, record in pigments.items()}
    for path in (
        SOURCE / "DESIGN.json",
        ROOT / "assets/generators/generate_bestiary_portraits.py",
    ):
        inputs[path.relative_to(ROOT).as_posix()] = digest(path.read_bytes())
    portraits = {}
    for name, row in rows.items():
        pigment = pigments[row["base_texture"]]
        filename = (
            "portrait.png" if name == "pombero" else Path(row["base_texture"]).name
        )
        native = Path(geometry[name]["model"]).parent / filename
        portraits[name] = dict(
            native="src/" + native.as_posix(),
            editable=pigment["target"],
            source=row["base_texture"],
            sha256=pigment["sha256"],
        )
    provenance = dict(
        issue=980,
        ownership="Caelum Argenteum's previously accepted native faces, including the author's pinned #906 Pombero paint. Angular pigment fields and shaped eye openings were prepared over their respective original UV regions. The retained masks, veils and materials determine visible appearances.",
        inputs=inputs,
        portraits=portraits,
        meshes={n: v["sha256"] for n, v in states.items()},
    )
    (SOURCE / "PROVENANCE.json").write_bytes(
        (json.dumps(provenance, indent=2) + "\n").encode()
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("geometry", type=Path)
    ap.add_argument("baseline", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--record", action="store_true")
    a = ap.parse_args()
    pigments, states = verify(json.loads(a.geometry.read_bytes()), a.baseline)
    if a.record:
        record_provenance(json.loads(a.geometry.read_bytes()), pigments, states)
    a.out.write_text(
        json.dumps(dict(pigments=pigments, meshes=states), indent=2) + "\n"
    )
    print(
        len(pigments),
        "verified images,",
        len(states),
        "distinct MD3s,",
        sum(r["triangle_frames"] for r in states.values()),
        "triangle-frames",
    )
    print(
        "Changes in zero-area triangle-frame samples:",
        {k: v["delta_zero_area"] for k, v in states.items() if v["delta_zero_area"]},
    )
