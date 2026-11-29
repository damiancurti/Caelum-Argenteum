"""Model-space landmarks for the feline silhouettes and the three carnivores' pinnae."""

from bisect import bisect_right
from math import cos, floor, pi, sin, tau

# Cross-sections from the dock, across the sacrum, loin and ribs, to the throat.
# Each section gives X, half-width, ventral Z and dorsal Z.
TORSOS = {
    "Puma": [
        (-25, 2.0, 23, 30),
        (-22, 5.2, 19, 32.4),
        (-16, 6.7, 18, 33.6),
        (-10, 5.9, 18.5, 32.2),
        (-5, 5.15, 19.3, 30.7),
        (1, 6.0, 16.2, 30.9),
        (7, 6.9, 14.4, 32),
        (12, 6.4, 15.2, 32.9),
        (16, 4.9, 18.5, 32),
        (20, 3.9, 22.1, 31.5),
        (23, 3.3, 23.9, 31.7),
    ],
    "Jaguar": [
        (-26, 2.6, 24, 31.4),
        (-22, 6.7, 18.8, 34.2),
        (-16, 8.0, 17.6, 35.1),
        (-10, 7.3, 18.2, 34.4),
        (-4, 7.0, 18.4, 34.0),
        (2, 8.7, 15.1, 35.0),
        (8, 9.9, 13.9, 36.7),
        (13, 9.1, 15, 37.5),
        (17, 7.25, 18.5, 35.3),
        (21, 5.8, 22, 34.3),
        (24, 4.8, 24, 34.2),
    ],
}


def polygon(mesh, points, color, part, normal):
    """Orient a face towards its exposed surface, including mirrored sides."""
    a, b, c = [mesh.vertices[i] for i in points[:3]]
    ab = [b[i] - a[i] for i in range(3)]
    ac = [c[i] - a[i] for i in range(3)]
    cross = (
        ab[1] * ac[2] - ab[2] * ac[1],
        ab[2] * ac[0] - ab[0] * ac[2],
        ab[0] * ac[1] - ab[1] * ac[0],
    )
    if sum(n * v for n, v in zip(normal, cross)) < 0:
        points = list(reversed(points))
    # UV vertices belong to one swatch; never let the adjacent coat recolor this face.
    if not hasattr(mesh, "coat_vertices"):
        mesh.coat_vertices = {}
    ids = []
    for i in points:
        swatches = mesh.coat_vertices.setdefault(i, {})
        if color not in swatches:
            swatches[color] = mesh.vertex(mesh.vertices[i], mesh.uv[i], part) if swatches else i
        ids.append(swatches[color])
    for i in range(1, len(ids) - 1):
        mesh.faces.append((str(color), (ids[0], ids[i], ids[i + 1])))


def pinna(mesh, kind, side, hz):
    # The outline is drawn from the inner root over the top and down the outer rim.
    if kind == "ManedWolf":
        x, y, z = 19.75, 3.75, hz + 3.0
        outline = [
            (-2.6, -1.6),
            (-3.05, 2.0),
            (-2.10, 5.25),
            (-0.40, 8.05),
            (1.17, 10.10),
            (1.85, 8.0),
            (2.77, 4.45),
            (2.95, 1.0),
            (1.95, -1.5),
        ]
        depth, center_z, outer, inner = 1.60, 3.45, 0, 1
    elif kind == "Puma":
        x, y, z = 19.15, 3.7, hz + 3.2
        outline = [
            (-2.1, -0.9),
            (-2.2, 1.55),
            (-1.5, 3.65),
            (-0.55, 4.55),
            (0.6, 4.8),
            (1.75, 4.2),
            (2.50, 2.6),
            (2.45, 0.6),
            (1.75, -0.85),
        ]
        depth, center_z, outer, inner = 0.78, 1.75, 0, 1
    else:
        x, y, z = 19.15, 4.75, hz + 4.0
        outline = [
            (-2.45, -1.15),
            (-2.7, 1.0),
            (-2.15, 2.85),
            (-1.22, 3.65),
            (0.1, 3.92),
            (1.65, 3.68),
            (2.65, 2.7),
            (2.82, 1),
            (2.15, -1.05),
        ]
        depth, center_z, outer, inner = 0.83, 1.40, 0, 1

    def point(w, h, dx):
        # The bowl faces slightly outwards and the tip sweeps back.
        yaw = 0.70 if kind == "ManedWolf" else 0.88
        sweep = 0.18 if kind == "ManedWolf" else 0.28
        return mesh.vertex(
            (x - yaw * w - sweep * h + dx, side * (y + w), z + h), (0.5, 0.5), "head"
        )

    front = [point(w, h, 0) for w, h in outline]
    lip = [point(0.72 * w, center_z + 0.74 * (h - center_z), 0.26 * depth) for w, h in outline]
    middle = point(0, center_z, -0.59 * depth)
    rear = [point(0.88 * w, center_z + 0.88 * (h - center_z), -1.14 * depth) for w, h in outline]
    spot = [point(0.43 * w, center_z + 0.32 * (h - center_z), -1.85 * depth) for w, h in outline]
    back = point(0, center_z, -2.06 * depth)
    for i in range(len(outline)):
        j = (i + 1) % len(front)
        polygon(mesh, [front[i], front[j], lip[j], lip[i]], outer, "head", (1, side * 0.23, 0))
        polygon(mesh, [lip[i], lip[j], middle], inner, "head", (1, side * 0.23, 0))
        w, h = outline[i]
        polygon(
            mesh, [front[i], rear[i], rear[j], front[j]], outer, "head", (0, side * w, h - center_z)
        )
        polygon(
            mesh,
            [rear[i], spot[i], spot[j], rear[j]],
            3 if kind != "ManedWolf" else 2,
            "head",
            (-1, 0, 0),
        )
        polygon(mesh, [spot[i], back, spot[j]], 4 if kind == "Jaguar" else 2, "head", (-1, 0, 0))


def torso(mesh, kind):
    sections = TORSOS[kind]
    count = 20
    raw = []
    for x, w, low, high in sections:
        row = []
        for j in range(count):
            angle = tau * j / count
            row.append(
                mesh.vertex(
                    (x, w * sin(angle), (low + high + (high - low) * cos(angle)) * 0.5),
                    (x / 40, j / count),
                    "body",
                )
            )
        raw.append(row)
    for i in range(len(raw) - 1):
        for j in range(count):
            k = (j + 1) % count
            angle = tau * (j + 0.5) / count
            polygon(
                mesh,
                [raw[i][j], raw[i + 1][j], raw[i + 1][k], raw[i][k]],
                1 if cos(angle) < -0.78 else 0,
                "body",
                (0, sin(angle), cos(angle)),
            )
    for i, sgn in [(0, -1), (-1, 1)]:
        x, _, low, high = sections[i]
        center = mesh.vertex((x, 0, (low + high) * 0.5), (0.5, 0.5), "body")
        for j in range(count):
            polygon(mesh, [raw[i][j], raw[i][(j + 1) % count], center], 0, "body", (sgn, 0, 0))
    if kind != "Jaguar":
        return
    # Place rosettes directly on the triangulated surface. The two coat sides
    # span the hips, shoulder and ribs, including the change of depth at the loin.
    xs = [s[0] for s in sections]

    def skin(x, angle, side):
        i = bisect_right(xs, x) - 1
        u = (x - xs[i]) / (xs[i + 1] - xs[i])
        s = (side * angle * count / tau) % count
        j = floor(s)
        v = s - j
        xyz = sample_ring_pair(mesh, raw[i], raw[i + 1], u, j, v)
        xyz[1] += 0.12 * side * sin(angle)
        xyz[2] += 0.12 * cos(angle)
        return mesh.vertex(xyz, (0.5, 0.5), "body")

    for side in (-1, 1):
        for row, angle in enumerate((0.46, 0.91, 1.37, 1.82, 2.27)):
            for col in range(9):
                x = -21.4 + col * 4.92 + (row % 2) * 1.25
                a = angle + 0.07 * sin(row + col * 2.3)

                def mark(k, r):
                    t = tau * k / 9 + 0.30 * sin(col * 1.5 + row)
                    return skin(x + 1.50 * r * cos(t), a + 0.182 * r * sin(t), side)

                for k in range(9):
                    if (k + col + row) % 5 == 0:
                        continue
                    polygon(
                        mesh,
                        [mark(k, 0.46), mark(k, 1), mark(k + 1, 1), mark(k + 1, 0.46)],
                        3,
                        "body",
                        (0, side * sin(a), cos(a)),
                    )
                if (col + row) % 2 == 0:
                    polygon(
                        mesh,
                        [mark(k, 0.24) for k in (0, 3, 6)],
                        2,
                        "body",
                        (0, side * sin(a), cos(a)),
                    )


def tail(mesh, kind):
    if kind == "Puma":
        sections = [
            (-21, 0, 27.5, 3.25),
            (-25.8, 0.25, 27, 2.96),
            (-31, 0.5, 24, 2.60),
            (-38, 0.72, 18.9, 2.25),
            (-45, 1.2, 14.8, 2.02),
            (-52, 2, 12.6, 1.78),
            (-57, 2.8, 12.8, 1.58),
            (-61, 3.7, 14.2, 1.38),
            (-63.3, 4.2, 16.3, 1.08),
            (-63.9, 4.4, 17.1, 0.52),
            (-64, 4.4, 17.36, 0.12),
        ]
    else:
        sections = [
            (-21.5, 0, 28.9, 3.95),
            (-26, 0.22, 28.0, 3.85),
            (-31, 0.42, 24.9, 3.52),
            (-36, 0.7, 21.5, 3.18),
            (-39.4, 1.1, 19.2, 2.97),
            (-42, 1.32, 17.7, 2.83),
            (-44.5, 1.65, 16.6, 2.68),
            (-47.3, 2.0, 16.2, 2.56),
            (-50.2, 2.5, 16.8, 2.31),
            (-52.2, 2.9, 17.8, 1.91),
            (-53.35, 3.2, 18.6, 1.08),
            (-53.65, 3.3, 18.9, 0.24),
        ]
    rings = []
    for i, (x, y, z, r) in enumerate(sections):
        prev = sections[max(0, i - 1)]
        nxt = sections[min(i + 1, len(sections) - 1)]
        dx, dz = nxt[0] - prev[0], nxt[2] - prev[2]
        length = (dx * dx + dz * dz) ** 0.5
        rings.append(
            [
                mesh.vertex(
                    (
                        x + r * dz / length * cos(tau * j / 12),
                        y + r * sin(tau * j / 12),
                        z - r * dx / length * cos(tau * j / 12),
                    ),
                    (i / 12, j / 12),
                    "tail",
                )
                for j in range(12)
            ]
        )
    for i in range(len(rings) - 1):
        for j in range(12):
            k = (j + 1) % 12
            mat = 3 if i >= (7 if kind == "Puma" else 9) else 0
            p, center = mesh.vertices[rings[i][j]], sections[i]
            polygon(
                mesh,
                [rings[i][j], rings[i + 1][j], rings[i + 1][k], rings[i][k]],
                mat,
                "tail",
                tuple(p[c] - center[c] for c in range(3)),
            )
    polygon(mesh, rings[-1], 3, "tail", (-1, 0, 1))

    if kind == "Jaguar":

        def on_tail(u, angle):
            i = int(u)
            j = int(floor(angle * 12 / tau)) % 12
            s = (angle * 12 / tau) % 1
            xyz = sample_ring_pair(mesh, rings[i], rings[i + 1], u - i, j, s)
            center = [
                sections[i][c] + (sections[i + 1][c] - sections[i][c]) * (u - i) for c in range(3)
            ]
            xyz = [v + 0.045 * (v - center[c]) for c, v in enumerate(xyz)]
            return mesh.vertex(xyz, (0.5, 0.5), "tail")

        for center in (1.35, 2.65, 3.85):
            for j in range(5):
                a = j * tau / 5 + 0.51 * center
                mark = [
                    on_tail(center + 0.27 * cos(tau * k / 8), a + 0.38 * sin(tau * k / 8))
                    for k in range(8)
                ]
                polygon(mesh, mark, 3, "tail", (0, sin(a), cos(a)))
        for center in (5.35, 7.10, 8.85):
            for j in range(24):
                a = j * tau / 24
                b = (j + 1) * tau / 24

                def edges(angle):
                    shift = 0.19 * sin(2 * angle + center) + 0.08 * sin(3 * angle - center)
                    width = 0.32 + 0.10 * cos(angle - center)
                    return center + shift - width, center + shift + width

                lo, hi = edges(a)
                lo2, hi2 = edges(b)
                if center < 7 and 0.6 < a < 1.08:
                    continue
                polygon(
                    mesh,
                    [on_tail(lo, a), on_tail(hi, a), on_tail(hi2, b), on_tail(lo2, b)],
                    3,
                    "tail",
                    (0, sin(a), cos(a)),
                )


def sample_ring_pair(mesh, first, second, u, j, v):
    """Sample the drawn triangles, including the last sector that wraps the seam."""
    k = (j + 1) % len(first)
    if v <= u:
        ids = (first[j], second[j], second[k])
        weights = (1 - u, u - v, v)
    else:
        ids = (first[j], second[k], first[k])
        weights = (1 - v, u, v - u)
    return [sum(mesh.vertices[idx][c] * w for idx, w in zip(ids, weights)) for c in range(3)]


def legs(mesh, kind, side, joints):
    heavy = kind == "Jaguar"
    y = (6.1 if heavy else 4.95) * side
    for front in (True, False):
        if front:
            rows = [
                (8.9, 30.3, 1.0, 2.25),
                (10.1, 28.1, 2.12, 3.10),
                (11.1, 25.7, 2.83, 3.7),
                (10.65, 22.4, 2.70, 3.35),
                (9.5, 18.7, 2.37, 2.95),
                (9.05, 15.2, 1.95, 2.05),
                (10.35, 10.3, 1.48, 1.50),
                (11.1, 5.0, 1.27, 1.39),
                (11.2, 3.15, 1.5, 1.63),
            ]
            split = 5
        else:
            rows = [
                (-17.7, 31.5, 1.05, 2.25),
                (-17.6, 29.55, 2.20, 3.45),
                (-16.65, 27.9, 2.90, 4.43),
                (-15.25, 25.8, 3.36, 4.75),
                (-13.65, 23.35, 3.27, 4.55),
                (-12.3, 20.6, 2.9, 4),
                (-11.6, 17.1, 2.35, 2.80),
                (-15.5, 12.1, 1.9, 2.42),
                (-18.4, 8.35, 1.52, 1.69),
                (-17.3, 5.8, 1.25, 1.43),
                (-15.8, 3.2, 1.48, 1.61),
            ]
            split = 6
        key = "leg" + str(len(joints))

        def ring_pose(row):
            x, z, wy, wx = row
            inset = max(0, min(1, (z - 25.4) / 5.5))
            return (
                x,
                y * (1 - 0.40 * inset),
                z * (1.05 if heavy else 1),
                wy * (1.26 if heavy else 1),
                wx * (1.14 if heavy else 1),
            )

        rows = list(map(ring_pose, rows))
        joints[key] = (rows[0][:3], rows[split][:3], 1 if front == (side > 0) else -1)
        for chain, part in [(rows[: split + 1], key), (rows[split:], key + "L")]:
            rings = []
            segments = 16
            for x, cy, z, wy, wx in chain:
                ring = [
                    mesh.vertex(
                        (x + wx * cos(tau * j / segments), cy + wy * sin(tau * j / segments), z),
                        (j / segments, z / 32),
                        part,
                    )
                    for j in range(segments)
                ]
                if rings:
                    for j in range(segments):
                        k = (j + 1) % segments
                        mesh.quad((rings[-1][j], ring[j], ring[k], rings[-1][k]), "0")
                rings.append(ring)
            if part == key:
                polygon(mesh, rings[0], 0, part, (0, 0, 1))
            if heavy:
                for i in range(1, len(chain) - 1):
                    for col in range(4 if part == key else 3):
                        a = (0.52 + col * 0.65 + 0.21 * (i % 2)) * side
                        ids = []
                        for n in range(7):
                            theta = tau * n / 7
                            angle = a + 0.17 * cos(theta)
                            along = 0.43 + 0.20 * sin(theta) + 0.06 * sin(2 * theta)
                            frac = angle * segments / tau
                            j = floor(frac)
                            xyz = sample_ring_pair(
                                mesh, rings[i], rings[i + 1], along, j % segments, frac - j
                            )
                            xyz[0] += 0.08 * cos(angle)
                            xyz[1] += 0.08 * sin(angle)
                            ids.append(mesh.vertex(xyz, (0.5, 0.5), part))
                        polygon(mesh, ids, 3, part, (cos(a), sin(a), 0))
        x, _, z, _, _ = rows[-1]
        # Rounded carpus and metatarsus overlap the lower leg throughout flexion.
        mesh.ellipsoid(
            (x + 0.18, y, 2.5), (2.2, 1.72 * (1.18 if heavy else 1), 1.92), key + "L", "0", 5, 12
        )
        paw = (3.3, 2.55, 1.48) if heavy else (2.84, 2.05, 1.30)
        mesh.ellipsoid((x + 1.38, y, paw[2] + 0.05), paw, key + "L", "0", 5, 12)
        for j in (-1.5, -0.5, 0.5, 1.5):
            mesh.ellipsoid(
                (x + 3.05 - 0.35 * abs(j), y + j * paw[1] * 0.40, 1.04),
                (1.16, paw[1] * 0.32, 0.81),
                key + "L",
                "0",
                4,
                7,
            )
