"""Attach the giant rat's mouth to the moving skull, including the lunge."""

import json
import numpy as np

from character_mesh_frames import ROOT, Surface, encode
from generate_native_creatures import rotation
from sculpted_character_art import MATERIALS, Sculpt, shaded_uv, surfaces

DESIGN = json.loads((ROOT / "assets/source/art/period/rat_bite.json").read_bytes())


def mouth():
    detail = Sculpt()
    detail.sweep("jaw", "furcream", DESIGN["chin"], 10)
    detail.sweep("head", "dark", DESIGN["palate"], 10)
    detail.loft("throat", "dark", DESIGN["throat"], 10)
    detail.sweep("jaw", "dark", DESIGN["floor"], 10)
    detail.sweep("jaw", "lip", DESIGN["tongue"], 10)
    for side in (-1, 1):
        detail.sweep("jaw", "fang", [(x, y * side, z, w, h)
                                     for x, y, z, w, h in DESIGN["incisor"]], 8)
    return detail.parts


def cell(piece):
    u, v = (piece.uv[0] * (8, 4)).astype(int)
    return MATERIALS[u + 8 * v]


def skull_tracks(source, target):
    # The movement, idle and strike tracks only pitch the head. Recover that
    # pitch and scale about the same skull in each sample, ignoring the old jaw.
    origin = source.mean(axis=0)
    local = source - origin
    x, z = local[:, 0], local[:, 2]
    length = x @ x + z @ z
    for frame in target:
        center = frame.mean(axis=0)
        X, Z = (frame - center)[:, [0, 2]].T
        c = (x @ X + z @ Z) / length
        s = (z @ X - x @ Z) / length
        transform = np.array([[c, 0, -s], [0, np.hypot(c, s), 0], [s, 0, c]])
        yield transform, center - origin @ transform


def articulate(stem, model, parts):
    angles = DESIGN["angles"][stem]
    assert len(angles) == len(model.positions)
    counts = [len(part.uv) for part in parts]
    ends = np.cumsum([0] + counts)
    # The legacy idle export appended its own tongue and lower incisors.
    # Keep the common body exactly once in both idle and combat.
    ranges = [slice(a, b) for a, b in zip(ends[:-1], ends[1:])]
    skull = [i for i, part in enumerate(parts) if part.joint == "head" and cell(part) == "fur"]
    neutral = np.vstack([parts[i].vertices for i in skull])
    frames = np.concatenate([model.positions[:, ranges[i]] for i in skull], axis=1)
    tracks = list(skull_tracks(neutral, frames))
    pivot = DESIGN["pivot"]

    def sample(piece):
        points = piece.vertices
        if piece.joint == "throat":
            # The rear of the mouth stays sealed while the lower lip moves.
            high = points[:, 2].max()
            weight = (high - points[:, 2:3]) / np.ptp(points[:, 2])
        else:
            weight = float(piece.joint == "jaw")
        poses = []
        for angle, (matrix, shift) in zip(angles, tracks, strict=True):
            opened = rotation(points, pivot, "y", angle)
            poses.append((points + weight * (opened - points)) @ matrix + shift)
        return np.stack(poses)

    keep = np.ones(len(model.uv), dtype=bool)
    keep[ends[-1]:] = False
    for part, group in zip(parts, ranges, strict=True):
        if part.joint == "jaw":
            keep[group] = False
        elif cell(part) == "fang":
            # Broaden the existing incisors without moving their roots.
            teeth = part.vertices.copy()
            teeth[:, 2] = teeth[:, 2].max() - (teeth[:, 2].max() - teeth[:, 2]) * DESIGN["upperLength"]
            teeth[:, 1] += (teeth[:, 1] - teeth[:, 1].mean()) * (DESIGN["upperWidth"] - 1)
            model.positions[:, group] = np.stack([teeth @ matrix + shift for matrix, shift in tracks])

    selected = keep[model.faces]
    assert np.all(selected.all(axis=1) == selected.any(axis=1))
    body_faces = (keep.cumsum() - 1)[model.faces[selected.all(axis=1)]]
    # Only the fur uses the sculpt's original texture coordinates. The inner
    # mouth, tongue and teeth keep the established atlas lighting.
    def chart(piece):
        return piece.uv if cell(piece) == "furcream" else shaded_uv(piece)

    extra, = surfaces(mouth(), model.shader, sample, mapping=chart)
    mesh = Surface(np.concatenate((model.positions[:, keep], extra.positions), axis=1),
                   np.vstack((body_faces, extra.faces + keep.sum())),
                   np.vstack((model.uv[keep], extra.uv)), model.shader)
    return encode(stem, [mesh])
