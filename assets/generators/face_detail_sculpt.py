"""Sculpt face details directly on the registered heads in their resting pose."""

import numpy as np
from numba import njit


@njit(cache=True)
def surface(points, faces, samples):
    # Trace the visible cheek or chin along X without touching the back of the head.
    result = np.full(len(samples), -100.)
    for i, j, k in faces:
        a, b, c = points[i], points[j], points[k]
        if max(a[0], b[0], c[0]) < 0:
            continue
        by, bz = b[1] - a[1], b[2] - a[2]
        cy, cz = c[1] - a[1], c[2] - a[2]
        det = by * cz - bz * cy
        if abs(det) < 1.e-7:
            continue
        low, high = min(a[1], b[1], c[1]), max(a[1], b[1], c[1])
        for n in range(len(samples)):
            if not low <= samples[n, 0] <= high:
                continue
            y, z = samples[n, 0] - a[1], samples[n, 1] - a[2]
            u, v = (y * cz - z * cy) / det, (z * by - y * bz) / det
            if u >= -1.e-6 and v >= -1.e-6 and u + v < 1.000001:
                result[n] = max(result[n], a[0] + u * (b[0] - a[0]) + v * (c[0] - a[0]))
    return result


def sculpt(points, faces, female, style, landmarks):
    lip, chin, eye, height, width, span = landmarks
    pieces, indices, uv = [], [], []
    index = 0

    def patch(cols, rows, tile, draw):
        nonlocal index
        u, v = np.meshgrid(np.linspace(-1, 1, cols), np.linspace(0, 1, rows))
        y, z, lift, drop = np.broadcast_arrays(*draw(u, v))
        pieces.append(np.column_stack([a.ravel() for a in (y, z, lift, drop)]))
        uv.append(np.column_stack([(tile + 0.5 + 0.47 * u.ravel()) / 4, 0.02 + 0.96 * v.ravel()]))
        q = index + np.arange(u.size).reshape(u.shape)[:-1, :-1].ravel()
        for tri in [(q, q+1, q+cols), (q+1, q+cols+1, q+cols)]:
            indices.append(np.stack(tri, 1))
        index += u.size

    if female:
        # Keep the centre of the lips readable. Feathered colour sits on each lip separately.
        if style != 2:
            for sign in (-1, 1):
                patch(17, 4, 0, lambda u, v: (
                    span*u, lip + sign*(0.06 + v*(0.56 + 0.15*np.cos(10*u)))*(1-u*u),
                    0.085 + 0.055*np.sin(v*np.pi), 0))
        for side in (-1, 1):
            if style in (2, 3, 4):
                patch(15, 4, 1, lambda u, v: (
                    side*(eye + width*(u+0.06 + (0.25 if style == 4 else 0.08)*v)),
                    height + (1-u*u)*0.62 + 0.2*u + v*(0.65 if style == 2 else 0.93)
                    + (0.56 if style == 4 else 0.08)*u**4, 0.14, 0))
            if style in (1, 3):
                patch(11, 6, 2, lambda u, v: (
                    side*(eye + 0.45 + 2.21*u),
                    height-2.57+0.52*u+0.94*(2*v-1)*np.sqrt(1-u*u), 0.115, 0))
            if style in (2, 4):
                patch(14, 3, 3, lambda u, v: (
                    side*(eye + width*(u*0.95+0.04)), height-0.55*(1-u*u)+0.11*u-v*0.26,
                    0.14, 0))
    else:
        # The beard bends under the jaw. Strands taper independently along the free edge.
        length = (2.45, 1.2, 1.9, 5.95)[style-1]
        spread = (0.55, 1.03, 1.72, 1.90)[style-1]
        def jaw(u, v):
            away = abs(u)
            start = lip - 0.92 + (style >= 3)*(2.05*away + 2.28*away**3)
            finish = chin + 0.57 + away*away*(1.15 if style < 3 else 3.55)
            wave = np.sin(37*u+v*2) * 0.26 + np.sin(19*u)*0.11
            return (span*spread*u*(1 - v**3*(0.45 if style == 1 else 0.28 if style == 4 else 0.075)),
                    start*(1-v) + finish*v, 0.22 + 0.41*v + wave*0.35,
                    (length + wave)*v**3*(1-0.8*away**2))
        patch(31, 8, 0, jaw)
        if style != 1:
            for side in (-1, 1):
                patch(13, 5, 1, lambda u, v: (
                    side*span*(0.54 + u*0.55 + 0.06*v),
                    lip + 0.64 - 0.51*u - 0.43*u**2 + (0.55-v)*(0.92-0.24*u*u),
                    0.24 + 0.45*np.sin(np.pi*v), max(style-2, 0)*0.28*v))
                patch(6, 6, 2, lambda u, v: (
                    side*span*(0.95 - 0.19*v + 0.14*u), lip + 0.23 - 2.46*v,
                    0.2 + 0.27*(1-u*u), 0))
        if style == 4:
            for side in (-1, 1):
                patch(8, 8, 3, lambda u, v: (
                    side*span*(1.56 + 0.36*u + 0.21*v), lip-0.8 + 6.6*v + u*0.46,
                    0.32 + 0.15*np.sin(u*9), 0))
    samples = np.vstack(pieces)
    y, z, lift, drop = samples.T
    depth = surface(points, faces, samples)
    tri = np.vstack(indices)
    tri = tri[(depth[tri] > 0).all(1)]
    used, remap = np.unique(tri, return_inverse=True)
    vertices = np.column_stack((depth + lift + drop*0.25, y, z-drop))
    return vertices[used], remap.reshape(-1,3).astype('i4'), np.vstack(uv)[used]
