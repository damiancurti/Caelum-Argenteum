"""Register equipped geometry to named components of the game's editable models."""

from functools import lru_cache
import json
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation

from character_mesh_frames import ROOT, Surface, read_model, subset
from generate_worn_equipment import (
    ART,
    LENGTH,
    STAFF_PROPORTIONS,
    WEAPONS,
    atlas,
    load_obj,
)

SRC = ROOT / "src"
MODELS = SRC / "models/caelum"
SOURCE = ROOT / "assets/source/art/held_grips_1022"
DESIGN = json.loads((SOURCE / "POSES.json").read_bytes())
CATALOGUE = json.loads((ART / "MODULES.json").read_bytes())


def unit(vector):
    vector = np.asarray(vector, dtype=float)
    return vector / np.linalg.norm(vector, axis=-1, keepdims=True).clip(1e-9)


def basis(axis, up=(0, 0, 1)):
    x = unit(axis)
    y = unit(np.cross(up, x))
    return np.column_stack((x, y, np.cross(x, y)))


def obj_groups(path):
    vertices, groups = [], {}
    group = "body"
    named = False
    for line in path.read_text("utf8").splitlines():
        fields = line.split()
        if not fields:
            continue
        if fields[0] == "v":
            x, y, z = map(float, fields[1:4])
            vertices.append((x, -z, y))
        elif fields[0] == "g":
            group, named = fields[1], True
        elif fields[0] == "usemtl" and not named:
            group = Path(fields[1]).stem.rsplit("_", 1)[0]
        elif fields[0] == "f":
            indices = [int(v.split("/")[0]) - 1 for v in fields[1:]]
            groups.setdefault(group, []).extend(
                (indices[0], indices[i], indices[i + 1])
                for i in range(1, len(indices) - 1)
            )
    v = np.array(vertices)
    return {key: v[np.asarray(faces)] for key, faces in groups.items()}


def section(faces, axis, fraction):
    """Intersect the selected piece with a plane to locate its actual cross section."""
    distances = faces @ axis
    low, high = distances.min(), distances.max()
    center = low + (high - low) * np.clip(fraction, 0.002, 0.998)
    samples = []
    for i in range(3):
        j = (i + 1) % 3
        a, b = distances[:, i], distances[:, j]
        hit = ((a <= center) & (b > center)) | ((b <= center) & (a > center))
        t = ((center - a[hit]) / (b[hit] - a[hit]))[:, None]
        samples.extend(faces[hit, i] + t * (faces[hit, j] - faces[hit, i]))
    if not samples:
        raise ValueError("Empty handle cross section")
    local = np.asarray(samples)
    return (local.min(0) + local.max(0)) / 2


def long_axis(triangles):
    xyz = np.unique(triangles.reshape(-1, 3), axis=0)
    axis = np.linalg.eigh(np.cov(xyz.T))[1][:, -1]
    return axis if axis[2] >= 0 else -axis


@lru_cache(maxsize=48)
def weapon(item, tier=1):
    record = next(
        r
        for r in CATALOGUE
        if r["category"] == "weapon"
        and r["item"] == item
        and r["module"].endswith("_" + str(tier))
    )
    key, path = record["module"], SRC / record["source"]
    if item == "giant_gauntlets":
        return None
    raw = load_obj(path) if path.suffix == ".obj" else read_model(path.read_bytes())
    atlas(key, raw, write_image=False)
    if path.suffix == ".obj":
        groups = obj_groups(path)
    else:
        groups = obj_groups(
            ART.parent
            / "inventory_models_647"
            / path.parent.name
            / "editable"
            / (path.stem + ".obj")
        )
    vertices = np.concatenate([s.positions[0] for s in raw])
    flat = vertices[:, [0, 2]]
    main_axis = np.linalg.eigh(np.cov(flat.T))[1][:, -1]
    profile = STAFF_PROPORTIONS.get(item, {})
    length = LENGTH[WEAPONS.index(profile.get("length_reference", item))]
    scale = length / np.ptp(flat @ main_axis)
    style, component, fraction, *support = DESIGN["weapons"][item]
    low, high = vertices.min(0), vertices.max(0)
    src_axis = np.array([0.0, 0.0, 1.0])
    view_up = np.array([-1.0, 0.0, 0.0])
    if style == "palm":
        # The book rests on its broad cover; the baseless orb hovers above an open palm.
        origin = (low + high) / 2
        if component == "cover":
            origin[1] = low[1]
            src_axis = np.array([0.0, 0.0, 1.0])
            view_up = np.array([0.0, 1.0, 0.0])
        else:
            origin[2] = low[2]
            src_axis = np.array([1.0, 0.0, 0.0])
            view_up = np.array([0.0, 0.0, 1.0])
    else:
        faces = groups[component]
        axis = long_axis(faces) if component not in ("knot", "fiber") else src_axis
        target = DESIGN["forward_components"].get(item)
        if target:
            towards = groups[target].mean(axis=(0, 1)) - faces.mean(axis=(0, 1))
            if np.dot(axis, towards) < 0:
                axis = -axis
        origin = section(faces, axis, fraction)
        src_axis = axis
        if component == "knot":
            origin = faces.reshape(-1, 3).mean(0)
            src_axis = np.array([0.0, 0.0, 1.0])
        if support:
            other = groups[support[0]]
            secondary_axis = long_axis(other)
            if target and np.dot(secondary_axis, towards) < 0:
                secondary_axis = -secondary_axis
            if style == "bow":
                other_point = section(other, secondary_axis, 0.5)
                view_up = secondary_axis
            else:
                # A plane through the shaft or fore-end at the authored hand separation.
                distance = DESIGN["styles"][style]["separation"] / scale
                lo, hi = 0.0, 1.0
                for _ in range(36):
                    mid = (lo + hi) / 2
                    p = section(other, secondary_axis, mid)
                    signed = np.linalg.norm(p - origin) * np.sign(
                        np.dot(p - origin, secondary_axis)
                    )
                    if signed < distance:
                        lo = mid
                    else:
                        hi = mid
                other_point = section(other, secondary_axis, (lo + hi) / 2)
                error = abs(
                    np.linalg.norm(other_point - origin) * scale - abs(distance) * scale
                )
                if error > 0.65:
                    raise ValueError(
                        f"{item}: support lies {error:.2f} cm outside {support[0]}"
                    )
            src_axis = unit(other_point - origin) * (
                1 if style == "bow" or DESIGN["styles"][style]["separation"] > 0 else -1
            )
    if abs(np.dot(unit(view_up), unit(src_axis))) > 0.97:
        view_up = np.array([0.0, 1.0, 0.0])
    axes = basis(src_axis, view_up)
    pieces = []
    selected = DESIGN["handheld_components"].get(item)
    if selected:
        # Inventory previews include loose ammunition next to the item.
        # Retain only triangles belonging to its handheld assembly.
        points = np.concatenate([groups[name].reshape(-1, 3) for name in selected])
        tree = cKDTree(points)
        filtered = []
        for surface in raw:
            near = tree.query(surface.positions[0])[0] < 0.015
            piece = subset(surface, near[surface.faces].all(axis=1))
            if piece is not None:
                filtered.append(piece)
        raw = filtered
    for s in raw:
        local = (s.positions[0] - origin) @ axes * scale
        local[:, 1:] *= profile.get("width_factor", 1.0)
        pieces.append(
            Surface(
                local[None], s.faces, s.uv, "models/caelum/players/gear/" + key + ".png"
            )
        )
    spacing = np.linalg.norm(other_point - origin) * scale if support else 0
    return pieces, spacing


def geometry(style):
    data = DESIGN["styles"][style]
    axis = unit(data["axis"])
    paired = "right" in data
    forward = basis(axis)
    hand_axes = []
    palms = []
    wrists = []
    for side in (-1, 1):
        hand_axis = unit([-0.20, 0.17, 0.97]) if style == "bow" else axis
        twist = data.get("roll", 0) if side == -1 else data.get("left_roll", 0)
        rotation = (
            basis(hand_axis) @ Rotation.from_euler("x", twist, degrees=True).as_matrix()
        )
        neutral_delta = np.array(DESIGN["palm"]) - DESIGN["wrist"]
        neutral_delta[1] *= side
        if paired:
            palm = np.asarray(data["right"], dtype=float)
            if side == 1:
                gap = weapon("longbow")[1] if style == "bow" else data["separation"]
                palm = palm + axis * gap
            wrist = palm - rotation @ neutral_delta
        else:
            wrist = np.array(data["wrist"], dtype=float)
            palm = wrist + rotation @ neutral_delta
        hand_axes.append(rotation)
        palms.append(palm)
        wrists.append(wrist)
    if style == "palm":
        forward = basis(unit([1.0, 0.13, 0.05]))
    if style == "bow":
        forward = basis(axis, [0, 0, 1])
    return forward, hand_axes, palms, wrists
