"""Resolve both jaw poses to the production and exhibit frame tables, then measure the exported triangles."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [
    str(ROOT / "assets/generators"),
    str(ROOT / "assets/validation_v5_18_27"),
]
from character_mesh_frames import read_model
import exhibit

SHOTS = exhibit.FRAMING


def block_frames(text, cls):
    table = {}
    for m in re.finditer(r"(?im)^model\s+" + re.escape(cls) + r"\s*\{([^}]+)\}", text):
        body = m[1]
        path = re.search(r'(?im)^\s*Path\s+"([^"]+)"', body)[1]
        model = {
            int(i): n
            for i, n in re.findall(r'(?im)^\s*Model\s+(\d+)\s+"([^"]+)"', body)
        }
        skins = {
            int(i): n for i, n in re.findall(r'(?im)^\s*Skin\s+(\d+)\s+"([^"]+)"', body)
        }
        scale = re.search(r"(?im)^\s*Scale\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)", body)
        scale = tuple(map(float, scale.groups())) if scale else (1.0, 1.0, 1.0)
        for sprite, letter, slot, frame in re.findall(
            r"(?im)\bFrameIndex\s+(\w+)\s+([A-Z])\s+(\d+)\s+(-?\d+)", body
        ):
            slot = int(slot)
            frame = int(frame)
            if frame >= 0:
                table.setdefault((sprite.upper(), letter.upper()), {})[slot] = (
                    path + "/" + model[slot],
                    frame,
                    scale,
                    skins.get(slot, ""),
                    bool(re.search(r"\bCorrectPixelStretch\b", body, re.I)),
                )
    return table


def selections(game, gallery):
    zs = gallery.read("ZSCRIPT").decode("utf8")
    modeldefs = gallery.read("MODELDEF").decode("utf8")
    for i, (title, actor, *other) in enumerate(exhibit.ANIMALS, 1):
        _, _, definition, mult = other
        cls = f"FaunaReviewAnimal{i}"
        child = re.search(r"(?is)\bclass\s+" + cls + r"\s*:.*?(?=\bclass\s|$)", zs)[0]
        poses = {}
        for name in ("Closed", "Open"):
            mark = re.search(r"(?im)\bJaw" + name + r"\s*:\s*(\w+)\s+([A-Z])\s+", child)
            if not mark:
                raise ValueError(f"{cls}: missing Jaw{name} drawable frame")
            poses[name] = (mark[1].upper(), mark[2].upper())
        runtime = block_frames(game.read(definition).decode("utf8"), actor)
        preview = block_frames(modeldefs, cls)
        for name, key in poses.items():
            assert key in runtime and preview[key] == runtime[key], (
                actor,
                name,
                key,
                preview.get(key),
                runtime.get(key),
            )
        yield i, title, actor, mult, {k: runtime[v] for k, v in poses.items()}, poses


def mesh_for(game, binding, mult):
    points = []
    faces = []
    offset = 0
    for slot, (name, frm, scale, _, _) in sorted(binding.items()):
        for surface in read_model(game.read(name)):
            p = surface.positions[frm].astype(float) * np.array(scale) * mult
            points.append(p)
            faces.append(surface.faces + offset)
            offset += len(p)
    return np.vstack(points), np.vstack(faces)


def interval_gaps(triangles, x, zmin, zmax):
    # Union of the triangles projected onto the lateral X/Z plane. A gap is genuinely transparent through both sides.
    lo = triangles[:, :, 0].min(1)
    hi = triangles[:, :, 0].max(1)
    subset = triangles[(lo < x) & (hi > x)]
    if not len(subset):
        return []
    xs = subset[:, :, 0]
    zs = subset[:, :, 2]
    nx = np.roll(xs, -1, axis=1)
    nz = np.roll(zs, -1, axis=1)
    cross = ((xs < x) & (nx >= x)) | ((nx < x) & (xs >= x))
    t = np.divide(x - xs, nx - xs, out=np.full(xs.shape, np.nan), where=cross)
    z = zs + t * (nz - zs)
    items = sorted(zip(np.nanmin(z, axis=1), np.nanmax(z, axis=1)))
    union = []
    for a, b in items:
        if b <= a + 1e-5:
            continue
        if union and a <= union[-1][1] + 0.012:
            union[-1][1] = max(union[-1][1], b)
        else:
            union.append([a, b])
    return [
        (bottom, top)
        for (_, bottom), (top, _) in zip(union, union[1:])
        if zmin <= bottom < top <= zmax
    ]


def measure(i, closed, faces, opened, opened_faces):
    # Search only the distal muzzle/beak; neck, limbs, horns and gaps under the belly do not count.
    x0, z0, d, *_ = SHOTS[i]
    closed_tri = closed[faces]
    open_tri = opened[opened_faces]
    xmin = min(closed[:, 0].max(), opened[:, 0].max()) - d * 0.40
    xmax = max(closed[:, 0].max(), opened[:, 0].max())
    zmin = z0 - d * 0.48
    zmax = z0 + d * 0.48
    observations = []
    for x in np.linspace(xmin, xmax, 91)[1:-1]:
        cl = interval_gaps(closed_tri, x, zmin, zmax)
        op = interval_gaps(open_tri, x, zmin, zmax)
        for a, b in op:
            # Compare a closed aperture near the same point, retaining teeth and lips in the silhouette.
            near = [
                top - lo for lo, top in cl if abs((top + lo - a - b) / 2) < d * 0.12
            ]
            old = max(near, default=0.0)
            observations.append((b - a - old, b - a, old, x, a, b))
    result = max(observations, default=(0.0, 0.0, 0.0, 0.0, 0.0, 0.0))
    return {
        k: round(float(v), 4)
        for k, v in zip(
            ("opening_change", "open_gap", "closed_gap", "x", "bottom_z", "top_z"),
            result,
        )
    }


def audit(game, gallery):
    out = {}
    for i, title, actor, mult, bind, poses in selections(game, gallery):
        c, f = mesh_for(game, bind["Closed"], mult)
        o, g = mesh_for(game, bind["Open"], mult)
        if len(c) == len(o) and np.array_equal(f, g):
            delta = np.linalg.norm(o - c, axis=1)
            moving = int(np.count_nonzero(delta > 0.015 * mult))
            largest = float(delta.max())
            assert moving > 0 and largest > 0.025 * mult, (actor, moving, largest)
        else:
            moving = None
            largest = None
        record = measure(i, c, f, o, g)
        if record["opening_change"] < 0.025 * SHOTS[i][2]:
            raise ValueError(
                f"{actor} has no clearly separated opening on the lateral export: {record}"
            )
        out[actor] = dict(
            station=i,
            name=title,
            geometry=record,
            changed_vertices=moving,
            max_vertex_travel=largest,
            static_frames={
                k: [
                    dict(
                        file=v[0],
                        index=v[1],
                        sha256=hashlib.sha256(game.read(v[0])).hexdigest(),
                    )
                    for v in b.values()
                ]
                for k, b in bind.items()
            },
            native_states={k: " ".join(v) for k, v in poses.items()},
        )
    assert len(out) == 12
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ("game", "gallery", "out"):
        p.add_argument(arg, type=Path)
    a = p.parse_args()
    a.out.mkdir(exist_ok=True, parents=True)
    with ZipFile(a.game) as game, ZipFile(a.gallery) as gallery:
        r = audit(game, gallery)
    (a.out / "geometry.json").write_text(
        json.dumps(r, indent=2, ensure_ascii=False) + "\n", encoding="utf8"
    )
    for k, v in r.items():
        print(k, v["geometry"])
