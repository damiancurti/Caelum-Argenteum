"""Fit small corneal caps to the surface of the skull in bind space."""

from sculpt import Z, tau, unit, np


def socket(s, shells, p, n, w, h, *, round_eye=False, slit=False, skin="Coat", iris="Iris"):
    n = unit(n)
    p = p - n * (0.18 if round_eye else 0.135) * w
    e = unit(np.cross(Z, n))
    up = np.cross(n, e)
    frame = np.stack([n, e, up], 1)
    # Only sculpt the supplied skin pieces. Work in local coordinates even
    # on scaled, rotated heads, then move the displaced vertices back once.
    to_local = np.linalg.inv(s.axes).T
    for _, _, vertices, _ in shells:
        d, u, v = (((vertices - s.offset) @ to_local - p) @ frame).T
        radius = np.hypot(u / w, v / h)
        weight = np.clip((1.53 - radius) / 0.52, 0, 1)
        cut = np.where(d < w, np.maximum(d + 0.38 * w, 0) * weight, 0)
        vertices -= cut[:, None] * (s.axes @ n)

    a = np.arange(40) * tau / 40
    x = np.cos(a)
    y = np.sin(a)
    # Taper the canthi of mammalian eyes without pinching the pupil.
    opening = y if round_eye else y * (0.42 + 0.58 * abs(y))
    edge = x[:, None] * w * e + opening[:, None] * h * up

    def ring(radius, depth):
        return p + edge * radius + w * depth * n

    # The upper lid overlaps the cornea. Fade the outer rim into the cheek.
    brow = (0.045 if round_eye else 0.10) * np.maximum(y[:, None], 0)
    liner = "Liner" if iris == "Iris" else "Pitch"
    pupil = "Pupil" if iris == "Iris" else "Pitch"
    s.grid(skin, [ring(r, z + brow * t) for r, z, t in (
        (1.88, -0.64, 0), (1.58, -0.21, 0), (1.32, -0.02, 0.3),
        (1.16, 0.035, 1), (1.03, 0.015, 1), (0.96, -0.08, 0.45),
    )])
    s.grid(liner, [ring(1.05, 0.006 + brow), ring(0.97, 0.008 + brow * 0.63),
                   ring(0.91, -0.055), ring(0.87, -0.13)])
    s.grid("Pitch", [ring(1.02, -0.12), ring(0.84, -0.054), ring(0.01, -0.03)])
    s.grid(iris, [ring(r, 0.089 - 0.18 * r**2) for r in np.linspace(0.96, 0.001, 10)])
    s.oval(pupil, p + n * w * 0.025,
           (0.088 * w, (0.20 if slit else 0.53) * w, (0.79 if slit else 0.62) * h),
           frame, 24, 14)
    s.oval("Glint", p + 0.098 * w * n + up * h * 0.31 + e * w * 0.16,
           (w * 0.026, h * 0.073, h * 0.074), frame, 10, 7)
