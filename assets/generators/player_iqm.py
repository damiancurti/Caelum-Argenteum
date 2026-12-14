"""Write the IQM 2 subset consumed by GZDoom 4.14.2 for modular players."""

from struct import pack, pack_into
import numpy as np
from scipy.spatial.transform import Rotation


def encode_iqm(parts, indices, weights, joints, tracks=None):
    # Slot zero supplies the common motion. Every other slot shares its bone
    # buffer through ModelsAreAttachments, so there is only one track table.
    data = bytearray(124)

    def append(chunk):
        start = len(data)
        data.extend(chunk)
        data.extend(b"\0" * (-len(data) % 4))
        return start

    names = bytearray(b"\0")

    def label(value):
        offset = len(names)
        names.extend(value.encode("ascii") + b"\0")
        return offset

    jointbuf = b"".join(
        pack("<Ii10f", label(name), -1, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1) for name in joints
    )
    positions = np.concatenate([s.positions[0] for s in parts])
    uv = np.concatenate([s.uv for s in parts])
    tris = []
    at = 0
    for part in parts:
        tris.append(part.faces + at)
        at += len(part.uv)
    triangles = np.concatenate(tris)
    assert len(positions) == len(weights) == len(indices)
    assert indices.max() < len(joints) <= 256 and (weights.sum(1) == 255).all()
    normals = np.zeros_like(positions)
    a, b, c = positions[triangles].transpose(1, 0, 2)
    face = np.cross(b - a, c - a)
    for v in triangles.T:
        np.add.at(normals, v, face)
    normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-8)
    arrays = [
        (0, 7, positions),
        (1, 7, uv),
        (2, 7, normals),
        (4, 1, indices),
        (5, 1, weights),
    ]
    vap = append(bytes(20 * len(arrays)))
    for i, (slot, kind, values) in enumerate(arrays):
        offset = append(values.astype("<f4" if kind == 7 else "u1").tobytes())
        pack_into("<5I", data, vap + 20 * i, slot, 0, kind, values.shape[1], offset)
    mesh = append(pack("<6I", label("player"), 0, 0, len(positions), 0, len(triangles)))
    tri = append(triangles.astype("<u4").tobytes())
    adjacency = append(b"\xff" * (12 * len(triangles)))
    bones = append(jointbuf)
    poses = anim = frames = channels = motion = bounds = 0
    if tracks is not None:
        rotations, translations = tracks
        frames = rotations.shape[0]
        # Scalar-last quaternions match the source axes. Choose a unique sign.
        q = Rotation.from_matrix(rotations.reshape(-1, 3, 3)).as_quat(canonical=True)
        samples = np.concatenate([translations, q.reshape(frames, -1, 4)], axis=2)
        lo = samples.min(0)
        step = np.ptp(samples, axis=0) / 65535.0
        values = np.rint((samples - lo) / np.where(step > 0, step, 1)).clip(0, 65535)
        poses = append(
            b"".join(
                pack("<iI20f", -1, 127, *a, 1, 1, 1, *b, 0, 0, 0)
                for a, b in zip(lo, step, strict=True)
            )
        )
        channels = len(joints) * 7
        anim = append(pack("<3IfI", label("motion"), 0, frames, 35, 0))
        motion = append(values.astype("<u2").tobytes())
        # Conservative shared bounds include all attachments in any orientation.
        radius = np.linalg.norm(translations, axis=2).max(1) + 512
        bounds = append(
            b"".join(pack("<8f", -r, -r, -r, r, r, r, r, r) for r in radius)
        )
    text = append(names)
    pack_into(
        "<16s27I",
        data,
        0,
        b"INTERQUAKEMODEL",
        2,
        len(data),
        0,
        len(names),
        text,
        1,
        mesh,
        len(arrays),
        len(positions),
        vap,
        len(triangles),
        tri,
        adjacency,
        len(joints),
        bones,
        len(joints) if frames else 0,
        poses,
        int(bool(frames)),
        anim,
        frames,
        channels,
        motion,
        bounds,
        0,
        0,
        0,
        0,
    )
    return bytes(data)
