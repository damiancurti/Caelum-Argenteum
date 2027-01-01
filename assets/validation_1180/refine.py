"""Non-destructive, pose-coherent surface refinement for the Caelum review cast."""

import hashlib
import json
import struct
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from catalog import OUT, PROFILES, SRC, companions, index, jobs, material


def length(a):
    return np.sqrt(np.einsum("...i,...i->...", a, a))


def unit(a):
    return a / np.maximum(length(a)[..., None], 1e-8)


def dot(a, b):
    return np.einsum("...i,...i->...", a, b)


def normal_bits(n):
    a = np.rint(np.arctan2(n[..., 1], n[..., 0]) * (128 / np.pi)).astype("i4") & 255
    b = np.rint(np.arccos(n[..., 2].clip(-1, 1)) * (128 / np.pi)).astype("i4") & 255
    return ((a << 8) | b).astype("<u2").view("<i2")


angle = np.arange(256, dtype=np.float32) * np.float32(np.pi / 128)
sn, cs = np.sin(angle), np.cos(angle)


def unpack(code):
    a, b = (code >> 8) & 255, code & 255
    return np.stack((cs[a] * sn[b], sn[a] * sn[b], cs[b]), axis=-1)


class Patch:
    def __init__(self, tri, uv, style):
        # One curved midpoint per shared edge. Never pull a split UV seam apart.
        n = len(uv)
        directed = tri[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2).astype(np.int64)
        key = np.min(directed, 1) * n + np.max(directed, 1)
        unique, inv, count = np.unique(key, return_inverse=True, return_counts=True)
        l, r = self.l, self.r = unique // n, unique % n
        a, b, c = tri.T
        x, y, z = inv.reshape(-1, 3).T + n
        self.faces = np.column_stack((a, x, z, x, b, y, z, y, c, x, y, z)).astype("<i4").reshape(-1, 3)
        mid = (uv[l] + uv[r]) * 0.5
        self.uv = np.concatenate((uv, mid)).astype("<f4")
        curvature, crease, fu, fv, taper = PROFILES["surface"][style]
        self.amount = (count == 2).astype(np.float32)
        self.curvature = curvature
        # Surface relief is a function of the original UV, never frame number.
        u, v = mid.T
        phase = (u * fu + v * fv) * np.float32(2 * np.pi)
        if style == "scale":
            grain = np.cos(phase) * np.cos((u * fu - v * fv) * np.float32(np.pi))
        elif style == "membrane":
            grain = np.sin(np.hypot(u - 0.5, v - 0.5) * 51.0)
        else:
            grain = np.sin(phase + 0.61 * np.sin(18 * v + 3 * u))
        self.bump = crease * grain
        self.taper = taper

    def shape(self, pos, norm):
        l, r = self.l, self.r
        a, b = pos[:, l], pos[:, r]
        na, nb = norm[:, l], norm[:, r]
        tangent = b - a
        size = length(tangent)
        bisector = unit(na + nb)
        smooth = np.clip((dot(na, nb) - 0.18) * 1.65, 0.0, 1.0) * self.amount
        # Project the chord midpoint toward both tangent planes. Limit relief
        # to the local span, including during folded or collapsed death poses.
        bend = dot(tangent, nb - na) * (0.125 * self.curvature)
        lift = (bend + size * self.bump).clip(-size * 0.105, size * 0.105) * smooth
        p = (a + b) * 0.5 + bisector * lift[..., None]
        direction = np.where((length(na + nb) < 1.0e-5)[..., None], na, bisector)
        direction = unit(direction - unit(tangent) * (smooth * self.bump * self.taper * 4.0)[..., None])
        return p, direction


def md3(blob, path, base):
    nf, nt, ns, _, of, _, start, end = struct.unpack_from("<8i", blob, 76)
    assert blob[:4] == b"IDP3" and not nt and ns and end == len(blob)
    output = bytearray(blob[:start])
    low = np.full((nf, 3), 32767, dtype="i4")
    high = np.full((nf, 3), -32768, dtype="i4")
    old = added = 0
    mask = np.zeros(nf, bool)
    rows = []
    for _ in range(ns):
        _, n, sh, nv, ntri, ot, osh, ost, ov, sz = struct.unpack_from("<10i", blob, start + 68)
        assert n == nf and blob[start : start + 4] == b"IDP3"
        tag = blob[start + 4 : start + 68].split(b"\0")[0].decode()
        skin = blob[start + osh : start + osh + 64].split(b"\0")[0].decode() if sh else ""
        style = material(path, tag, skin, base)
        tri = np.frombuffer(blob, "<i4", ntri * 3, start + ot).reshape(-1, 3)
        uv = np.frombuffer(blob, "<f4", nv * 2, start + ost).reshape(-1, 2)
        src = np.frombuffer(blob, "<i2", nv * 4 * n, start + ov).reshape(n, nv, 4)
        assert tri.min() >= 0 and tri.max() < nv and np.isfinite(uv).all()
        patch = Patch(tri, uv, style)
        nv2 = len(patch.uv)
        assert nv2 < 65536 and patch.faces.max() < nv2
        result = np.empty((n, nv2, 4), "<i2")
        result[:, :nv] = src
        for j in range(0, n, 8):
            frames = src[j : j + 8]
            p, norm = patch.shape(frames[:, :, :3].astype("f4"), unpack(frames[:, :, 3]))
            result[j : j + 8, nv:, :3] = np.rint(p).clip(-32768, 32767).astype("<i2")
            result[j : j + 8, nv:, 3] = normal_bits(norm)
        assert np.array_equal(result[:, :nv], src)
        mask[1:] |= np.any(src[1:, :, :3] != src[:-1, :, :3], axis=(1, 2))
        low = np.minimum(low, result[:, :, :3].min(1))
        high = np.maximum(high, result[:, :, :3].max(1))
        header = bytearray(blob[start : start + 108])
        raw = patch.faces.tobytes()
        shaders = blob[start + osh : start + osh + 68 * sh]
        coord = patch.uv.tobytes()
        t = 108
        s = t + len(raw)
        st = s + len(shaders)
        v = st + len(coord)
        struct.pack_into("<7i", header, 80, nv2, len(patch.faces), t, s, st, v, v + result.nbytes)
        output.extend(header + raw + shaders + coord + result.tobytes())
        rows.append([tag, skin, style])
        old += nv
        added += nv2 - nv
        start += sz
    assert start == end
    struct.pack_into("<i", output, 104, len(output))
    for f, (lo, hi) in enumerate(zip(low / 64, high / 64)):
        offset = of + f * 56
        bounds = np.array(struct.unpack_from("<10f", blob, offset))
        bounds[:3] = np.minimum(lo, bounds[:3])
        bounds[3:6] = np.maximum(hi, bounds[3:6])
        bounds[9] = max(bounds[9], np.linalg.norm(np.maximum(abs(lo - bounds[6:9]), abs(hi - bounds[6:9]))))
        struct.pack_into("<10f", output, offset, *bounds)
    return output, {"frames": n, "changes": int(mask.sum()), "vertices": old, "added": added, "parts": rows}


def rig(blob, path, base):
    # Bind-space IQM parts carry no clips. Retain every joint, original
    # weight and text table. Animation-only IQMs stay outside the overlay.
    h = list(struct.unpack_from("<27I", blob, 16))
    assert blob[:16] == b"INTERQUAKEMODEL\0" and h[0] == 2 and h[5] == 1 and h[19] == 0
    n = h[8]
    records = {}
    for k in range(h[7]):
        code, _flags, fmt, width, off = struct.unpack_from("<5I", blob, h[9] + k * 20)
        assert fmt in (1, 7)
        records[code] = np.frombuffer(blob, "u1" if fmt == 1 else "<f4", width * n, off).reshape(n, width)
    assert set(records) == {0, 1, 2, 4, 5}
    tri = np.frombuffer(blob, "<i4", h[10] * 3, h[11]).reshape(-1, 3)
    style = material(path, "", "", base)
    patch = Patch(tri, records[1], style)
    pos, norm = patch.shape(records[0][None], records[2][None])
    l, r = patch.l, patch.r
    joints, weights = records[4], records[5]
    combos = np.zeros((len(l), h[13]), np.float32)
    for edge in [l, r]:
        np.add.at(combos, (np.arange(len(l))[:, None], joints[edge]), weights[edge])
    order = np.argsort(-combos, axis=1, kind="stable")[:, :4]
    top = np.take_along_axis(combos, order, axis=1)
    assert top.sum(1).min() > 0
    w = np.rint(top * 255.0 / top.sum(1, keepdims=True)).astype(int)
    w[:, 0] += 255 - w.sum(1)
    assert w.min() >= 0 and w.max() <= 255
    arrays = {
        0: np.concatenate((records[0], pos[0])),
        1: patch.uv,
        2: np.concatenate((records[2], norm[0])),
        4: np.concatenate((joints, order.astype("u1"))),
        5: np.concatenate((weights, w.astype("u1"))),
    }
    out = bytearray(blob[: h[9] + 20 * h[7]])
    for k in range(h[7]):
        item = h[9] + k * 20
        code = struct.unpack_from("<I", blob, item)[0]
        arr = arrays[code].astype(records[code].dtype)
        assert np.array_equal(arr[:n], records[code])
        struct.pack_into("<I", out, item + 16, len(out))
        out.extend(arr.tobytes())
    h[8] = len(patch.uv)
    mesh = list(struct.unpack_from("<6I", blob, h[6]))
    assert mesh[2] == mesh[4] == 0
    mesh[3] = h[8]
    mesh[5] = h[10] = len(patch.faces)
    h[6] = len(out)
    out.extend(struct.pack("<6I", *mesh))
    h[11] = len(out)
    out.extend(patch.faces.tobytes())
    h[12] = 0
    joint_block = blob[h[14] : h[14] + 48 * h[13]]
    h[14] = len(out)
    out.extend(joint_block)
    text = blob[h[4] : h[4] + h[3]]
    h[4] = len(out)
    out.extend(text)
    assert not any(h[15:]) and h[7] == 5
    h[1] = len(out)
    struct.pack_into("<27I", out, 16, *h)
    return out, {"frames": 0, "changes": 0, "vertices": n, "added": len(l), "parts": [["bind", "", style]]}


def build_one(pair):
    path, base = pair
    src = (SRC / path).read_bytes()
    try:
        buf, stats = (rig if path.endswith(".iqm") else md3)(src, path, base)
    except Exception as e:
        raise ValueError(path) from e
    p = OUT / ("companions" if "--companions" in sys.argv else "overlay") / path
    p.parent.mkdir(parents=True, exist_ok=True)
    stats.update(source=hashlib.sha256(src).hexdigest(), result=hashlib.sha256(buf).hexdigest())
    if "--check" in sys.argv:
        if hashlib.sha256(p.read_bytes()).hexdigest() != stats["result"]:
            raise ValueError(path)
    else:
        p.write_bytes(buf)
    return path, stats


def main():
    extra = "--companions" in sys.argv
    pairs = sorted((companions if extra else jobs)(index()).items())
    with ProcessPoolExecutor(max_workers=6) as pool:
        report = {}
        for n, (p, data) in enumerate(pool.map(build_one, pairs), 1):
            report[p] = data
            if not n % 100:
                print(n, p, flush=True)
    target = OUT / ("companions.json" if extra else "models.json")
    payload = json.dumps(report, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    if "--check" in sys.argv:
        assert target.read_bytes() == payload
    else:
        target.write_bytes(payload)
    print(len(report), "files", sum(x["added"] for x in report.values()), "new vertices")


if __name__ == "__main__":
    main()
