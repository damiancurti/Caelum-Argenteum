"""Measure the two real projected sockets of each original rig; trace rays against the entire posed head."""

from copy import deepcopy
import importlib
import json
from pathlib import Path
import sys
import numpy as np
from rebuild import MODULES, ROOT

sys.path.insert(0, str(ROOT / "assets/validation_bestiary_eyes"))
from sightlines import visible
from generate_beast_men_models import prepared_design


def plane(mesh, shape, design, u, v):
    settings = design["materials"][shape["front_projection"]["material"]]
    if "uv_rect" in settings:
        x0, y0, x1, y1 = settings["uv_rect"]
        u = x0 + u * (x1 - x0)
        v = y0 + v * (y1 - y0)
    elif "tile" in settings:
        x, y = settings["tile"]
        a = design["atlas"]
        inset = a["inset"]
        u = (x + inset + u * (1 - 2 * inset)) / a["columns"]
        v = (y + inset + v * (1 - 2 * inset)) / a["rows"]
    ids = np.array(
        [
            tri
            for mat, tri in mesh.faces
            if mat == shape["front_projection"]["material"]
            and mesh.parts[tri[0]] == shape["part"]
        ]
    )
    uv = np.array(mesh.uv)[ids]
    a, b, c = uv.swapaxes(0, 1)
    e = b - a
    f = c - a
    det = e[:, 0] * f[:, 1] - e[:, 1] * f[:, 0]
    U = np.divide(
        (u - a[:, 0]) * f[:, 1] - (v - a[:, 1]) * f[:, 0],
        det,
        out=np.full(len(ids), -2.0),
        where=np.abs(det) > 1e-10,
    )
    V = np.divide(
        e[:, 0] * (v - a[:, 1]) - e[:, 1] * (u - a[:, 0]),
        det,
        out=np.full(len(ids), -2.0),
        where=np.abs(det) > 1e-10,
    )
    weights = np.array([1 - U - V, U, V]).T
    xyz = np.array(mesh.vertices)[ids]
    values = np.sum(weights * xyz[:, :, 0], axis=1)
    mask = weights.min(1) >= -1e-7
    if not mask.any():
        raise ValueError(f"Missing facial UV at {u}, {v}")
    it = np.argmax(np.where(mask, values, -np.inf))
    return weights[it] @ xyz[it], ids[it], weights[it]


def audit():
    rows = json.loads(
        (ROOT / "assets/source/art/bestiary_portraits_980/DESIGN.json").read_bytes()
    )["species"]
    out = {}
    for family in MODULES:
        mod = importlib.import_module("generate_" + family)
        cfg = json.loads((mod.SOURCE / "ANIMATION.json").read_bytes())
        which = cfg.get("species", {"pombero": {"design": cfg.get("source_design")}})
        for name, item in which.items():
            if name not in rows:
                continue
            row = rows[name]
            d = json.loads((ROOT / row["design"]).read_bytes())
            f = next(
                s
                for s in d["shapes"]
                if any(
                    b.get("source_issue") == 980 for b in s.get("front_deformation", [])
                )
            )
            original = deepcopy(d)
            for s in original["shapes"]:
                if "front_deformation" in s:
                    s["front_deformation"] = [
                        b
                        for b in s["front_deformation"]
                        if b.get("source_issue") != 980
                    ]
            post = mod.geometry(prepared_design(d))
            prior = mod.geometry(prepared_design(original))
            obj = mod.SOURCE / "editable" / (name + ".obj")
            if not obj.is_file():
                obj = mod.SOURCE / (name + ".obj")
            vertices = []
            for line in obj.read_text().splitlines():
                if line.startswith("v "):
                    x, z, y = map(float, line.split()[1:])
                    vertices.append((x, -y, z))
            vertices = np.array(vertices)
            contacts = []
            out[name] = {
                "catalogue_id": row["catalogue_id"],
                "model": mod.MODEL_PATH + "/" + name + ".md3",
                "eyes": [],
            }
            for i, (u, v) in enumerate(row["eyes_uv"]):
                center, idx, bary = plane(post, f, d, u, v)
                old, _, _ = plane(prior, f, d, u, v)
                depth = old[0] - center[0]
                if depth <= 0.03:
                    raise ValueError(f"{name} eye {i} fails recession: {depth}")
                post.vertices.append(center.tolist())
                contacts.append(
                    dict(
                        normal=[1.0, 0.0, 0.0],
                        label=name + str(i),
                        point_index=len(post.vertices) - 1,
                    )
                )
                eye_center = np.dot(bary, vertices[idx]).tolist()
                out[name]["eyes"].append(
                    dict(rest_md3=eye_center, recess=round(depth, 5))
                )
            for dest, contact in zip(out[name]["eyes"], contacts):
                try:
                    ray, degrees = visible(post, [contact])[0]
                except ValueError:
                    ray = None
                    degrees = None
                    origin = np.asarray(post.vertices[contact["point_index"]])
                    hits = []
                    for mat, tri in post.faces:
                        points = np.array([post.vertices[j] for j in tri])
                        a, b, c = points
                        e = b - a
                        g = c - a
                        d1 = e[1] * g[2] - e[2] * g[1]
                        if abs(d1) < 1e-9:
                            continue
                        off = origin - a
                        U = (off[1] * g[2] - off[2] * g[1]) / d1
                        V = (e[1] * off[2] - e[2] * off[1]) / d1
                        if min(U, V, 1 - U - V) >= -1e-7:
                            dist = a[0] + U * e[0] + V * g[0] - origin[0]
                            if dist > 1e-5:
                                hits.append((dist, post.parts[tri[0]], mat))
                    dest["front_occluders"] = [q[1:] for q in sorted(hits)[:3]]
                dest.update(direction=ray, angle=degrees)
            print(
                name,
                [e["recess"] for e in out[name]["eyes"]],
                [e["angle"] for e in out[name]["eyes"]],
                flush=True,
            )
    if len(out) != 35:
        raise ValueError("Incomplete face census")
    return out


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("output", type=Path)
    a = ap.parse_args()
    a.output.write_text(json.dumps(audit(), indent=2) + "\n")
