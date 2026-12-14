"""Fixed-pose hand and expression study for the two #1046 demon outfits."""

import hashlib
import json
from pathlib import Path
import struct

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from character_mesh_frames import read_model

HERE = Path(__file__).resolve().parent
ART = HERE.parent / "source/art/demon_detail_1048"


def install(overlay):
    for plate in json.loads((ART / "STUDY.json").read_bytes())["plates"]:
        raw = (ART / plate["file"]).read_bytes()
        if hashlib.sha256(raw).hexdigest() != plate["sha256"]:
            raise ValueError("Unexpected portrait source")
        overlay.writestr("textures/" + plate["file"], raw)


def shape_face(v, ids, king, h):
    # Move lids and socket edges together. Keep the separate iris, pupil and
    # sclera surfaces and protect the nose, chin and horns.
    x, y, z = v.T / h
    cy, cz = (0.033, 0.8897) if king else (0.0295, 0.89826)
    u = np.abs(y) - cy
    dz = z / 1.2 - cz
    weight = np.clip((0.023 - np.abs(u)) / 0.007, 0, 1) * np.clip(
        (0.023 - np.abs(dz)) / 0.010, 0, 1
    )
    weight *= np.clip((x - 0.015) / 0.018, 0, 1)
    shift = np.where(dz > 0, -0.31 * dz, -0.07 * dz) + 0.191 * u - 0.00055
    weight = np.where(ids == 3, 1.0, weight)
    shift = np.where(ids == 3, 0.241 * u - (0.0054 if king else 0.0042), shift)
    if not king:
        shift += 0.00065 * np.sign(y)
    use = ((ids <= 7) | (ids == 31)) & (weight > 0)
    v[use, 2] += (1.2 * h * shift * weight)[use]


def unwrap(v, uv, part, kind):
    # Preserve the ring seams from sculpted_humanoid.hand. U records rotation
    # about the digit. V follows its joints instead of a world-space plane.
    width = {38: 9, 42: 10, 106: 13, 53: 17}[len(part)]
    rings = part[:-2].reshape(-1, width)
    for k, ring in enumerate(rings):
        center = v[ring[:-1]].mean(0)
        if kind == 6 and k == 0:
            # Taper the open sleeve-side wrist ring into the back of the hand.
            point = center.copy()
            point[2] -= 0.12 * np.linalg.norm(v[rings[1, 0]] - v[ring[0]])
            v[ring] = point + (v[ring] - center) * [0.67, 0.52, 1.0]
            v[part[-2]] = point
        if kind < 4:
            v[ring, 0] = (
                center[0] + (v[ring, 0] - center[0]) * [0.77, 0.76, 0.79, 0.95][k]
            )
        t = (
            [0.0, 0.43, 0.82, 1.0][k]
            if kind <= 4
            else [1.0, 0.97, 0.84, 0.65, 0.39, 0.18, 0.045, 0.0][k]
            if kind == 5
            else [0.99, 0.45, 0.01][k]
        )
        uv[ring, 0] = (kind + 0.025 + 0.95 * np.linspace(0, 1, width)) / 8
        uv[ring, 1] = 0.02 + 0.96 * t
    uv[part[-2:]] = uv[rings[[0, -1], 0]]


def separate(raw, king, h):
    face = bytearray(raw)
    hands = bytearray(raw)
    section = struct.unpack_from("<I", raw, 100)[0]
    found = []
    for s in read_model(raw):
        if len(s.positions) != 1:
            raise ValueError("Expected an idle pose")
        tris, st, xyz, end = struct.unpack_from("<I4x3I", raw, section + 88)
        v = s.positions[0].astype(float)
        uv = s.uv
        ids = np.floor(uv[:, 0] * 8) + 8 * np.floor(uv[:, 1] * 4)
        shape_face(v, ids, king, h)
        hand = np.zeros(len(v), dtype=bool)
        f = s.faces
        if len(f):
            edges = (f.ravel(), f[:, [1, 2, 0]].ravel())
            graph = coo_matrix((np.ones(f.size), edges), shape=(len(v), len(v)))
            _, labels = connected_components(graph, directed=False)
            # Ignore isolated vertices from the already partitioned clothes.
            groups = [np.flatnonzero(labels == g) for g in np.unique(labels[f[:, 0]])]
            for side in (-1, 1):
                parts = [
                    ix
                    for ix in groups
                    if ids[ix[0]] == 0
                    and 0.14 < side * v[ix, 1].mean() / h < 0.25
                    and 0.36 < v[ix, 2].mean() / h < 0.72
                ]
                digits = sorted(
                    [ix for ix in parts if len(ix) == 38],
                    key=lambda ix: v[ix, 0].mean(),
                )
                for part in parts:
                    kind = next((k for k, ix in enumerate(digits) if ix is part), None)
                    if kind is None:
                        kind = {42: 4, 106: 5, 53: 6}[len(part)]
                    found.append((side, kind))
                    hand[part] = True
                    unwrap(v, uv, part, kind)
        on_hand = hand[f]
        if np.any(on_hand.any(1) != on_hand.all(1)):
            raise ValueError("Unexpected shared face")
        for output, take in ((hands, on_hand.all(1)), (face, ~on_hand.any(1))):
            selected = f[take].astype("<i4")
            struct.pack_into("<I", output, section + 84, len(selected))
            start = section + tris
            output[start : start + selected.nbytes] = selected.tobytes()
            points = np.frombuffer(
                output, dtype="<i2", count=len(v) * 4, offset=section + xyz
            ).reshape(-1, 4)
            points[:, :3] = np.rint(v * 64).astype("<i2")
        hands[section + st : section + st + uv.nbytes] = uv.astype("<f4").tobytes()
        section += end
    if sorted(found) != [(s, k) for s in (-1, 1) for k in range(7)]:
        raise ValueError(("Unexpected hand groups", found))
    return bytes(face), bytes(hands)


def detail(overlay, defs, folder, raw, texture, i, h):
    face, hands = separate(raw, i == 1, h)
    kind = "KING" if i == 1 else "DEVIL"
    for part, mesh, plate, source in (
        ("stern", face, "expressions", "surface"),
        ("hands", hands, "hands", "hands"),
    ):
        shader = f"shaders/caelum/{part}{i}48.fp"
        overlay.writestr(folder + f"/{part}.md3", mesh)
        overlay.writestr(folder + f"/{part}.png", texture)
        overlay.writestr(
            shader,
            f"#define STUDY48 1\n#define TYPE_{kind} 1\n#define BODY_HEIGHT {h:.6f}\n"
            + (HERE / (source + ".fp")).read_text(encoding="utf8"),
        )
        defs.append(
            f'material texture "{folder}/{part}.png" {{ brightmap "textures/{plate}.png" shader "{shader}" }}'
        )


def cameras(i, h):
    # Sixth coordinate is lateral offset from the room origin.
    unit = 1.697 if i else 1.0
    return [
        (0, h * 0.853, h * 0.235, 0, 0),
        (0, h * 0.855, h * 0.29, -40, 1),
        (9.7 * unit, 86 * unit, 18 * unit, 82, 3, 34 * unit),
        (9.7 * unit, 85 * unit, 20 * unit, 30, 0, 34 * unit),
        (9.7 * unit, 86 * unit, 19 * unit, -86, 6, -34 * unit),
        (0, h * 0.50, h * 1.09, -14, 1),
    ]
