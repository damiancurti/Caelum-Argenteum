"""Check the ocular surfaces of each packed soldier against the complete rendered mesh."""

import argparse
from io import BytesIO
import json
from pathlib import Path
import sys
from zipfile import ZipFile

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "assets/generators"))
from character_mesh_frames import read_model
from sculpted_character_art import MATERIALS

PREFIX = "models/caelum/troops/"


def triangle_material(surface):
    u, v = surface.uv.T
    ids = np.floor(u * 8).astype(int) + 8 * np.floor(v * 8).astype(int)
    ids[v >= 0.5] = -1
    assert np.all(ids[surface.faces] == ids[surface.faces[:, 0], None])
    return ids[surface.faces[:, 0]]


def hits(tris, point, direction):
    """Oriented line/triangle depth. Include backfaces like the production MODELDEF."""
    a = tris[:, 0]
    e1, e2 = tris[:, 1] - a, tris[:, 2] - a
    h = np.cross(direction, e2)
    det = (e1 * h).sum(1)
    good = abs(det) > 1e-7
    inv = np.divide(1, det, out=np.zeros_like(det), where=good)
    s = point - a
    u = inv * (s * h).sum(1)
    q = np.cross(s, e1)
    v = inv * (q * direction).sum(1)
    t = inv * (e2 * q).sum(1)
    mask = good & (u >= -1e-5) & (v >= -1e-5) & ((u + v) <= 1 + 1e-5)
    return t[mask]


def eye_checks(s):
    tri = s.positions[0, s.faces].astype(float)
    mat = triangle_material(s)
    eye_ids = np.array([MATERIALS.index(x) for x in ("ivory", "iris", "pupil")])
    skin = tri[mat == MATERIALS.index("skin")]
    area = (
        np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1)
        * 0.5
    )
    values = []
    for side in (-1, 1):
        by_side = (tri[:, :, 1].mean(1) * side > 0) & (area > 0.00001)
        pupil = by_side & (mat == eye_ids[2])
        center = np.average(tri[pupil].mean(1), axis=0, weights=area[pupil])
        ledges = []
        for dz in (-2.2, 2.2):
            pts = hits(skin, center + [0, 0, dz], np.array([1.0, 0, 0]))
            ledges.append(float(pts.max()))
        view = {}
        for degree in (0, 35, 70):
            a = np.deg2rad(degree)
            ray = np.array([np.cos(a), side * np.sin(a), 0.0])
            fractions = {}
            for material in eye_ids:
                indices = np.flatnonzero(by_side & (mat == material))
                visible = 0
                for i in indices:
                    # The sampled centroid lies strictly inside its own triangle.
                    depth = hits(tri, tri[i].mean(0), ray)
                    if not (depth > 0.025).any():
                        visible += area[i]
                fractions[MATERIALS[material]] = round(
                    float(visible / area[indices].sum()), 4
                )
            view[str(degree)] = fractions
        values.append(
            dict(
                side=side,
                pupil_x=round(float(center[0]), 3),
                cheek_brow_depth=[round(x, 3) for x in ledges],
                mean_recess=round(float(np.mean(ledges)), 3),
                visible_area_fraction=view,
            )
        )
    return values


def render(s, texture, angle):
    size = 224
    scale = 6.4
    a = np.deg2rad(angle)
    view = np.array([np.cos(a), np.sin(a), 0.0])
    right = np.array([-np.sin(a), np.cos(a), 0.0])
    up = np.array([0.0, 0.0, 1.0])
    p = s.positions[0].astype(float) - [0.0, 0.0, 157.5]
    screen = np.stack(
        (size * 0.5 - scale * (p @ right), size * 0.5 - scale * (p @ up)), axis=1
    )
    depth = p @ view
    rgb = np.full((size, size, 3), 34, dtype=np.uint8)
    zbuf = np.full((size, size), -1e30)
    tex = np.asarray(texture.convert("RGB"))
    for f in s.faces:
        loc = screen[f]
        lo = np.maximum(np.floor(loc.min(0)).astype(int), 0)
        hi = np.minimum(np.ceil(loc.max(0)).astype(int), size - 1)
        if np.any(lo > hi):
            continue
        (x0, y0), (x1, y1), (x2, y2) = loc
        den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if abs(den) < 1e-9:
            continue
        y, x = np.mgrid[lo[1] : hi[1] + 1, lo[0] : hi[0] + 1] + 0.5
        w0 = ((y1 - y2) * (x - x2) + (x2 - x1) * (y - y2)) / den
        w1 = ((y2 - y0) * (x - x2) + (x0 - x2) * (y - y2)) / den
        weights = np.stack((w0, w1, 1 - w0 - w1), axis=-1)
        z = weights @ depth[f]
        sl = np.s_[lo[1] : hi[1] + 1, lo[0] : hi[0] + 1]
        mask = (weights.min(-1) >= -1e-5) & (z > zbuf[sl])
        if not mask.any():
            continue
        uv = np.clip(weights @ s.uv[f], 0, 0.99999)
        pixel = tex[
            (uv[:, :, 1] * len(tex)).astype(int),
            (uv[:, :, 0] * tex.shape[1]).astype(int),
        ]
        n = np.cross(p[f[1]] - p[f[0]], p[f[2]] - p[f[0]])
        light = 0.74 + 0.26 * abs(float(n @ np.array([0.75, -0.3, 0.58]))) / max(
            1e-12, np.linalg.norm(n)
        )
        rgb[sl][mask] = np.clip(pixel[mask] * light, 0, 255).astype("uint8")
        zbuf[sl][mask] = z[mask]
    return Image.fromarray(rgb)


def inspect(read, out):
    meshes = sorted(
        [
            f"{stem}_{weapon}.md3"
            for stem in (
                "uniform0",
                "uniform1",
                "uniform2",
                "uniform3",
                "subcaptain0",
                "bandit0",
            )
            for weapon in ("blade", "rifle")
        ]
    )
    report = {}
    sheet = Image.new("RGB", (3 * 224, 6 * 245), (22, 24, 28))
    draw = ImageDraw.Draw(sheet)
    for name in meshes:
        (s,) = read_model(read(PREFIX + name))
        assert np.max(s.faces) < len(s.uv) and len(s.positions) == 35
        topology = {}
        for i, pts in enumerate(s.positions):
            t = pts[s.faces]
            cross = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
            topology[i] = int(np.count_nonzero(np.linalg.norm(cross, axis=1) < 1e-7))
        ids = triangle_material(s)
        optical = np.flatnonzero(
            np.isin(ids, [MATERIALS.index(k) for k in ("ivory", "iris", "pupil")])
        )
        skin_and_brow = np.flatnonzero(
            np.isin(ids, [MATERIALS.index("skin"), MATERIALS.index("brow")])
        )
        ring = np.unique(s.faces[skin_and_brow])
        bound = s.positions[0, ring]
        near = (
            (bound[:, 0] > 3)
            & (abs(bound[:, 1]) > 1.5)
            & (abs(bound[:, 1]) < 8)
            & (bound[:, 2] > 154)
            & (bound[:, 2] < 162)
        )
        vertices = np.unique(np.concatenate((s.faces[optical].ravel(), ring[near])))

        rest = s.positions[0, vertices].astype(float)
        rest -= rest.mean(0)
        drift = []
        for placed in s.positions[:, vertices]:
            target = placed.astype(float) - placed.astype(float).mean(0)
            u, _, v = np.linalg.svd(rest.T @ target)
            sign = np.eye(3)
            sign[2, 2] = np.sign(np.linalg.det(u @ v))
            rot = u @ sign @ v
            drift.append(float(np.linalg.norm(rest @ rot - target, axis=1).max()))
        report[name] = {
            "max_eye_motion_residual": round(max(drift), 4),
            "frame_count": len(s.positions),
            "triangles": len(s.faces),
            "surfaces": 1,
            "zero_area_per_frame": list(topology.values()),
            "eyes": eye_checks(s),
        }
        if name.endswith("blade.md3"):
            stem = name.split("_")[0]
            tex = Image.open(BytesIO(read(PREFIX + stem + ".png")))
            row = (
                "uniform0",
                "uniform1",
                "uniform2",
                "uniform3",
                "subcaptain0",
                "bandit0",
            ).index(stem)
            for j, a in enumerate((0, 35, 85)):
                sheet.paste(render(s, tex, a), (224 * j, 245 * row))
                draw.text(
                    (224 * j + 3, 245 * row + 225), f"{stem} / {a} deg", fill="white"
                )
    out.mkdir(exist_ok=True, parents=True)
    (out / "geometry.json").write_text(json.dumps(report, indent=2), encoding="utf8")
    sheet.save(out / "heads-cpu.jpg", quality=93)
    for model, record in report.items():
        assert max(record["zero_area_per_frame"]) == 0, model
        for eye in record["eyes"]:
            assert eye["mean_recess"] > 0, model
            for angle in ("0", "35"):
                for material in ("iris", "pupil"):
                    assert eye["visible_area_fraction"][angle][material] > 0.4, (
                        model,
                        eye,
                    )
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    p.add_argument("--game", type=Path)
    args = p.parse_args()
    if args.game:
        with ZipFile(args.game) as z:
            report = inspect(z.read, args.out)
    else:
        report = inspect(lambda n: (ROOT / "src" / n).read_bytes(), args.out)
    for n, r in report.items():
        l = r["eyes"][0]
        print(
            n,
            l["mean_recess"],
            l["visible_area_fraction"]["0"],
            max(r["zero_area_per_frame"]),
        )
