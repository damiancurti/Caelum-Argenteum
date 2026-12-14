"""Bake connected sleeves, hands and fitted armor to the same animated grip sockets."""

from functools import lru_cache
import numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation

from character_mesh_frames import read_model
from held_weapon_geometry import DESIGN, MODELS, geometry, unit
from sculpted_character_art import Sculpt
from sculpted_humanoid import hand


def rotate(m, p):
    return np.einsum("fij,vj->fvi", m, p)


def apply(m, t, p):
    return rotate(m, p) + t[:, None, :]


def fit(rest, frames):
    rest_center = rest.mean(0)
    centers = frames.mean(1)
    cov = np.einsum("vi,fvj->fij", rest - rest_center, frames - centers[:, None, :])
    u, _, v = np.linalg.svd(cov)
    u[np.linalg.det(u @ v) < 0, :, -1] *= -1
    matrix = (u @ v).transpose(0, 2, 1)
    return matrix, centers - np.einsum("fij,j->fi", matrix, rest_center)


def between(a, b):
    a = unit(a)
    b = unit(b)
    cross = np.cross(a, b)
    s = np.linalg.norm(cross, axis=-1)
    angle = np.arctan2(s, np.sum(a * b, axis=-1))
    return Rotation.from_rotvec(unit(cross) * angle[:, None]).as_matrix()


def model_positions(bank, file):
    return np.concatenate(
        [s.positions for s in read_model((MODELS / bank / file).read_bytes())], axis=1
    )


@lru_cache(maxsize=2)
def motion(bank):
    shirt = model_positions("players", "b0_shirt.md3")[0]
    frame = model_positions(bank, "b0_shirt.md3")
    torso = (np.abs(shirt[:, 1]) < 13) & (shirt[:, 2] > 107)
    cm, ct = fit(shirt[torso], frame[:, torso])
    fingers = model_positions("players", "b0_hands.md3")[0]
    h = model_positions(bank, "b0_hands.md3")
    mask = fingers[:, 1] < 0
    hm, ht = fit(fingers[mask], h[:, mask])
    return relative_motion(cm, ct, hm, ht)


def relative_motion(cm, ct, hm, ht):
    """Express a sampled hand track in the local chest frame."""
    chest_inv = cm.transpose(0, 2, 1)
    local = Rotation.from_matrix(chest_inv @ hm).as_rotvec() * 0.48
    local *= np.minimum(1, 0.80 / np.maximum(np.linalg.norm(local, axis=1), 1e-8))[
        :, None
    ]
    wrist = np.array(DESIGN["wrist"]) * [1, -1, 1]
    displacement = (
        np.einsum("fij,fj->fi", chest_inv, apply(hm, ht, wrist[None])[:, 0] - ct)
        - wrist
    )
    displacement *= np.minimum(
        0.46, 13 / np.maximum(np.linalg.norm(displacement, axis=1), 1e-8)
    )[:, None]
    return cm, ct, Rotation.from_rotvec(local).as_matrix(), displacement


@lru_cache(maxsize=16)
def carry(bank, style):
    return carry_track(motion(bank), style)


def carry_track(track, style):
    cm, ct, turn, travel = track
    forward, rotations, palms, wrists = geometry(style)
    pivot = wrists[0]
    shift = pivot + travel - np.einsum("fij,j->fi", turn, pivot)
    sides = (-1, 1) if "right" in DESIGN["styles"][style] else (-1,)
    # Keep both target wrists inside the shortest body family's reach while
    # preserving the distance between them and the rigid item in every frame.
    for _ in range(5):
        for side in sides:
            wrist = np.einsum("fij,j->fi", turn, wrists[int(side > 0)]) + shift
            shoulder = np.array([-1, side * 17.5, 131])
            towards = wrist - shoulder
            excess = np.maximum(np.linalg.norm(towards, axis=1) - 42.0, 0)
            shift -= unit(towards) * excess[:, None]
    return cm @ turn, np.einsum("fij,fj->fi", cm, shift) + ct


def bend(bank, style, side, scale, female):
    cm, ct, _, _ = motion(bank)
    return bend_track(cm, ct, carry(bank, style), style, side, scale, female)


def bend_track(cm, ct, carried, style, side, scale, female):
    m, t = carried
    _, rot, _, wrists = geometry(style)
    i = int(side > 0)
    shoulder = np.asarray(DESIGN["shoulder"]) * [1, side, 1] * scale
    if female:
        shoulder[1] *= 0.86
    elbow = np.asarray(DESIGN["elbow"]) * [1, side, 1] * scale
    wrist = np.asarray(DESIGN["wrist"]) * [1, side, 1] * scale
    start = apply(cm, ct, shoulder[None])[:, 0]
    end = apply(m, t, np.asarray(wrists[i])[None])[:, 0]
    local = np.einsum("fji,fj->fi", cm, end - start)
    d = np.linalg.norm(local, axis=1).clip(0.01)
    axis = unit(local)
    l1, l2 = np.linalg.norm(shoulder - elbow), np.linalg.norm(elbow - wrist)
    along = (l1 * l1 - l2 * l2 + d * d) / (2 * d)
    pole = np.array([-0.83, side * 0.92, -0.34])
    out = unit(pole - axis * np.sum(axis * pole, axis=1)[:, None])
    mid = (
        along[:, None] * axis
        + np.sqrt(np.maximum(l1 * l1 - along * along, 0))[:, None] * out
    )
    arm = cm @ between(elbow - shoulder, mid)
    fore = cm @ between(wrist - elbow, local - mid)
    joint = start + np.einsum("fij,fj->fi", cm, mid)
    palm = m @ rot[i]
    return [(arm, start, shoulder), (fore, joint, elbow), (palm, end, wrist)]


@lru_cache(maxsize=96)
def finger_offsets(side, female, scale, gloved):
    size = (0.97 if female else 1.05) if gloved else (0.92 if female else 1.0)
    forms = []
    for closed in (False, True):
        s = Sculpt()
        hand(s, side, 5.25, side * 28.1, 83.8, size, closed=closed)
        forms.append(np.concatenate([p.vertices for p in s.parts]) * scale)
    return cKDTree(forms[0]), forms[1] - forms[0]


def smooth(v):
    v = np.clip(v, 0, 1)
    return v * v * (3 - 2 * v)


def deform(rest, frames, labels, bank, style, identity, scale, gloved=False):
    result = frames.copy()
    paired = "right" in DESIGN["styles"][style]
    for side in (-1, 1) if paired else (-1,):
        transforms = bend(bank, style, side, scale, bool(identity % 2))
        for kind, n in [("arm", 1), ("hand", 2)]:
            idx = labels == side * n
            if not np.any(idx):
                continue
            pts = rest[idx].astype(float)
            if kind == "hand" and style != "palm":
                tree, delta = finger_offsets(side, bool(identity % 2), scale, gloved)
                d, j = tree.query(pts, k=3)
                weights = 1 / np.maximum(d, 0.025) ** 2
                weights /= weights.sum(axis=1)[:, None]
                pts += np.sum(delta[j] * weights[:, :, None], axis=1)

            def skin(index):
                rotation, center, origin = transforms[index]
                return rotate(rotation, pts - origin) + center[:, None, :]

            if kind == "hand":
                result[:, idx] = skin(2)
                continue
            z = pts[:, 2] / scale
            lower = smooth((116 - z) / 12)[None, :, None]
            cuff = smooth((96 - z) / 8)[None, :, None]
            upper = skin(0)
            fore = skin(1)
            posed = upper + (fore - upper) * lower
            posed += (skin(2) - posed) * cuff
            seam = smooth((136 - z) / 8)[None, :, None]
            result[:, idx] += (posed - frames[:, idx]) * seam
    return result
