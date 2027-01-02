"""Draped wool with a woven geometric border and twisted fringe."""

from sculpt import V, Z, np, pi, tau, sin, cos


def wrap(s, width, depth, color="Dye", trim="Accent", short=False, royal=False):
    s.set("chest")
    if royal:
        width += 4.75
    s.paint("Warp", "382324", "Broadcloth")

    # Bias at the neck, higher free side corners and long front/back points.
    def point(theta, t, relief=0):
        a = np.asarray(theta)
        q = np.asarray(t)
        c = np.cos(a)
        b = np.sin(a)
        drop = (40 if short else 72 if royal else 61) - (16 if short else 31) * b * b
        drop += 3.1 * np.sin(a * 3 + 0.6) + 1.44 * np.sin(a * 8) + (0.5 if short else 4.3) * b
        shoulder = np.sin(np.minimum(q * drop / 17, 1) * pi / 2)
        neck = 12 if royal else 10
        rx = neck + (depth + 6 - neck) * shoulder + q * 3
        ry = neck + 1 + (width + 11 - neck) * shoulder + q * 2.7
        phase = a + 0.045 * np.sin(q * 5 + a * 3) + 0.11 * q
        crease = (np.cos(phase * 11) + 0.47 * np.cos(phase * 19) + 0.28 * np.sin(phase * 27)) * (
            0.33 + q * 1.27
        )
        z = (
            145.5
            - q * drop
            + 1.6 * np.sin(a * 2 + q * 3)
            + 0.33 * crease
            - (13 if royal else 7.5) * np.maximum(0, c) ** 3 * (1 - q) ** 2
        )
        return np.stack(
            np.broadcast_arrays((rx + relief + crease) * c - 3.4 * q * q, (ry + relief + crease) * b, z), -1
        )

    angles = np.arange(240)[None, :] * tau / 240
    s.grid(color, point(angles, np.linspace(0, 1, 53)[:, None]), flip=True)
    for c, lo, hi in [
        ("Warp", 0.717, 0.955),
        (trim, 0.731, 0.746),
        (trim, 0.754, 0.76),
        (trim, 0.907, 0.916),
        (trim, 0.923, 0.938),
        (trim, 0.975, 0.99),
    ]:
        s.grid(c, point(angles, np.linspace(lo, hi, 9)[:, None], 0.13 if c == "Warp" else 0.24), flip=True)
    # A continuous woven lozenge crosses every fold of the border.
    for flip in [-1, 1]:
        a = np.linspace(0, tau, 1001)[None, :]
        wave = np.arcsin(np.sin((28 if short else 24) * a)) * 2 / pi
        s.grid(trim, point(a, 0.833 + flip * 0.063 * wave + np.array([[-0.013], [0.013]]), 0.33), False, True)
    for i in range(48):
        a = tau * (i + 0.5) / 48
        s.oval(trim, point(a, 0.833, 0.37), (0.5, 0.49, 0.69), n=7, h=6)
    for i in range(164):
        a = i * tau / 164
        p = point(a, 0.991)
        d = V([cos(a), sin(a), 0])
        tangent = V([-sin(a), cos(a), 0])
        length = (5.4 if short else 8.6) + 1.78 * sin(7 * i) + 0.9 * cos(i * 3)
        s.path(color, [p, p + d * 0.4 - Z * 1.31, p + d * 0.44 - Z * 2.2], [0.34, 0.57, 0.33], 6)
        for j in (-1, 1):
            s.path(
                color if j == 1 or i % 7 else "Warp",
                [
                    p - Z * 1.44,
                    p + d * 0.74 + tangent * 0.29 * j - Z * 3.1,
                    p + d * 0.85 + tangent * (j * 0.41 + 0.48 * sin(i)) - Z * (length * 0.73),
                    p
                    + d * (0.54 + 0.71 * sin(i))
                    + tangent * (0.63 * j + 0.8 * sin(i))
                    - Z * (length + j * 0.51),
                ],
                [0.27, 0.32, 0.22, 0.027],
                5,
                6,
            )
    # Fill the throat behind the rolled rim and bias the folds over one shoulder.
    neck = np.linspace(0, 1, 19)[:, None, None]
    p = point(angles, 0.207, 1.84)
    opening = np.stack(
        np.broadcast_arrays(8.4 * np.cos(angles), 9.7 * np.sin(angles), 144.1 - 1.98 * np.cos(angles)), 2
    )
    if royal:
        p = point(angles, 0.26, 1.1)
    cowl = opening * (1 - neck) + p * neck
    cowl[:, :, 2] += np.sin(neck[:, :, 0] * pi) * 3.41
    s.grid(color, cowl, flip=True)
    # Rolled cloth gathered diagonally around the neckline.
    for j in range(3 if royal else 2):
        a = np.linspace(2.81, 2.81 + tau, 105)
        q = (
            0.18
            - j * 0.057
            + 0.051 * np.sin(a + 0.62)
            + (0.105 if royal else 0.042) * np.maximum(0, np.cos(a + 0.36))
        )
        p = point(a, q, 1.9)
        if royal:
            p[:, 2] += 2.31 * np.sin(a - 0.51) + 1.34 * np.cos(3 * a)
        s.path(color, np.vstack([p, p[1:4]]), 2.63 if royal else 1.81, 12)
        if j == 0:
            s.path(
                trim,
                p
                - Z * 1.54
                + np.stack([np.cos(a), np.sin(a), np.zeros_like(a)], 1) * (2.14 if royal else 1.14),
                0.31,
                7,
            )
