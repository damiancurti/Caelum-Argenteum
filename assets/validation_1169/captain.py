"""Parametric costume and sculpted details for Domingo's review rig. Units are cm."""

import bpy
import bmesh
import random
from math import cos, sin, pi, tau, radians, sqrt, exp
from mathutils import Vector as V, Matrix
from mathutils.bvhtree import BVHTree
from collections import defaultdict

rand = random.Random(1169)
U = rand.uniform
X, Y, Z = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))
materials = {}
geometry = defaultdict(lambda: ([], []))
objects = []
arm = None


def colorcode(h):
    return tuple((int(h[i : i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4))


def material(label, shade, metal=0, rough=0.54, scale=3.0, detail=0.07, contrast=0.22, grain=1):
    m = bpy.data.materials.new(label)
    m.use_nodes = True
    materials[label] = m
    c = colorcode(shade)
    m.diffuse_color = (*c, 1)
    m.metallic, m.roughness = metal, rough
    nodes, links = m.node_tree.nodes, m.node_tree.links

    def new(kind, x, y):
        node = nodes.new("ShaderNode" + kind)
        node.location = (x, y)
        return node

    p = nodes.get("Principled BSDF")
    p.inputs["Metallic"].default_value = metal
    p.inputs["Roughness"].default_value = rough
    p.inputs["Base Color"].default_value = (*c, 1)
    if label == "Skin":
        p.inputs["Subsurface Weight"].default_value = 0.073
        p.inputs["Subsurface Scale"].default_value = 0.15
    if not detail:
        return m
    tex = new("TexCoord", -1150, 200)
    shape = new("VectorMath", -962, 100)
    shape.operation = "MULTIPLY"
    shape.inputs[1].default_value = (1, 1, grain)
    links.new(tex.outputs["Object"], shape.inputs[0])

    def noise(size, y):
        a = new("TexNoise", -738, y)
        a.inputs["Scale"].default_value = size
        a.inputs["Detail"].default_value = 3.2
        a.inputs["Roughness"].default_value = 0.7
        links.new(shape.outputs[0], a.inputs[0])
        return a

    n = noise(scale * 0.28, 330)
    fine = noise(scale * 3, -36)
    ramp = new("ValToRGB", -453, 300)
    for e, pos, fac in zip(ramp.color_ramp.elements, (0.23, 0.77), (1 - contrast, 1 + contrast)):
        e.position = pos
        e.color = tuple(min(1, fac * x) for x in c) + (1,)
    links.new(n.outputs[0], ramp.inputs[0])
    if label == "Skin":
        att = new("Attribute", -420, 590)
        att.attribute_name = "Complexion"
        mul = new("MixRGB", -154, 418)
        mul.blend_type = "MULTIPLY"
        mul.inputs[0].default_value = 1.0
        links.new(ramp.outputs[0], mul.inputs[1])
        links.new(att.outputs[0], mul.inputs[2])
        links.new(mul.outputs[0], p.inputs["Base Color"])
    else:
        links.new(ramp.outputs[0], p.inputs["Base Color"])
    bump = new("Bump", -260, -68)
    bump.inputs["Strength"].default_value = detail
    bump.inputs["Distance"].default_value = 0.07
    links.new(fine.outputs[0], bump.inputs["Height"])
    links.new(bump.outputs[0], p.inputs["Normal"])
    rm = new("MapRange", -429, -280)
    rm.inputs[3].default_value = max(0, rough - 0.20)
    rm.inputs[4].default_value = min(1, rough + 0.20)
    links.new(n.outputs[0], rm.inputs[0])
    links.new(rm.outputs[0], p.inputs["Roughness"])
    return m


def palette():
    material("Skin", "9e644a", 0, 0.54, 3.3, 0.32, 0.19)
    material("Lid", "854332", 0, 0.56, 8, 0.09)
    material("Line", "421f19", 0, 0.64)
    material("Umber", "241615", 0, 0.61, 4, 0.23, 0.56)
    material("Chestnut", "402621", 0, 0.63, 4, 0.23, 0.39)
    material("Sable", "191314", 0, 0.59, 3, 0.16, 0.36)
    material("Ash", "765543", 0, 0.56, 6, 0.08)
    material("Amber", "693415", 0, 0.25, 10, 0.08)
    material("Enamel", "b89f87", 0, 0.32, 3, 0)
    material("Pupil", "100e0c", 0, 0.13, 3, 0)
    material("Steel", "465265", 0.87, 0.35, 1.37, 0.17, 0.43, 2.8)
    material("Edge", "97a5b6", 0.84, 0.28, 1.6, 0.09, 0.29, 4)
    material("Blade", "b9c8d4", 0.9, 0.21, 1.8, 0.11, 0.12, 0.07)
    material("Gunmetal", "273040", 0.82, 0.42, 1.62, 0.17, 0.33)
    material("Blackened", "131620", 0.67, 0.45, 3, 0.09)
    material("Brass", "b17a3d", 0.81, 0.36, 2.2, 0.16, 0.35)
    material("Gilt", "e7b464", 0.83, 0.295, 1.7, 0.11, 0.21)
    material("Cord", "c19255", 0.33, 0.52, 7, 0.22, 0.31)
    material("Indigo", "162340", 0.03, 0.76, 6, 0.27, 0.34, 1.3)
    material("Broadcloth", "21355c", 0, 0.77, 5, 0.23, 0.33, 1.4)
    material("Velvet", "731218", 0, 0.68, 5, 0.21, 0.32)
    material("Crimson", "92211e", 0, 0.68, 6, 0.21, 0.26)
    material("Hide", "42241c", 0.025, 0.48, 4, 0.24, 0.46)
    material("Welt", "75402a", 0.04, 0.54, 4, 0.21, 0.48)
    material("Glove", "271b1a", 0.04, 0.50, 5, 0.16, 0.47)
    material("Carbon", "151623", 0.07, 0.62, 5, 0.19, 0.31)
    material("Garnet", "7e120c", 0.45, 0.19, 1, 0.02)
    material("Oak", "36201a", 0, 0.53, 3, 0.21, 0.39, 0.10)


def part(k, verts, faces):
    vs, fs = geometry[k]
    n = len(vs)
    vs.extend(verts)
    fs.extend(tuple(n + i for i in f) for f in faces)


def rings(key, rows, closed=False, caps=True, periodic=True):
    n, m = len(rows), len(rows[0])
    faces = []
    for j in range(n if closed else n - 1):
        a, b = j * m, ((j + 1) % n) * m
        for i in range(m if periodic else m - 1):
            l = (i + 1) % m
            faces.append((a + i, a + l, b + l, b + i))
    if caps and not closed and periodic:
        faces.extend([tuple(range(m - 1, -1, -1)), tuple(range((n - 1) * m, n * m))])
    part(key, [tuple(p) for row in rows for p in row], faces)


def smooth(path, steps=4):
    pts = list(map(V, path))
    q = [pts[0], *pts, pts[-1]]
    s = []
    for i in range(len(pts) - 1):
        a, b, c, d = q[i : i + 4]
        for j in range(steps):
            t = j / steps
            s.append(
                (b * 2 + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t**3)
                * 0.5
            )
    return s + [pts[-1]]


def cable(key, path, r, sides=7, closed=False, wide=1.0, axis=None):
    pts = list(map(V, path))
    rows = []
    last = None
    for i, p in enumerate(pts):
        t = i / (len(pts) - 1)
        tan = (
            pts[(i + 1) % len(pts) if closed or i + 1 < len(pts) else i] - pts[i - 1 if closed or i else 0]
        ).normalized()
        ref = V(axis) if axis is not None else (last if last is not None else (Z if abs(tan.z) < 0.91 else X))
        u = (ref - tan * ref.dot(tan)).normalized()
        if u.length < 0.01:
            u = tan.orthogonal().normalized()
        v = tan.cross(u)
        last = u
        rad = max(0.002, r(t) if callable(r) else r)
        rows.append(
            [p + rad * (cos(tau * k / sides) * u + wide * sin(tau * k / sides) * v) for k in range(sides)]
        )
    rings(key, rows, closed)


def axes(axis):
    w = V(axis).normalized()
    u = (Z if abs(w.z) < 0.9 else Y).cross(w).normalized()
    return u, w.cross(u), w


def bead(key, center, size, axis=Z, n=12, m=7):
    u, v, w = axes(axis)
    a, b, c = size if isinstance(size, (list, tuple)) else (size,) * 3
    p = V(center)
    rings(
        key,
        [
            [
                p + w * (c * sin(t)) + (u * (a * cos(tau * j / n)) + v * (b * sin(tau * j / n))) * cos(t)
                for j in range(n)
            ]
            for t in [-1.56 + 3.12 * i / m for i in range(m + 1)]
        ],
    )


def loop(key, center, radius, depth, normal=Z, n=36, sides=6):
    u, v, w = axes(normal)
    cable(
        key,
        [V(center) + radius * (cos(tau * i / n) * u + sin(tau * i / n) * v) for i in range(n)],
        depth,
        sides,
        True,
    )


def lathe(key, center, axis, profile, n=32):
    u, v, w = axes(axis)
    rings(
        key,
        [
            [V(center) + w * t + r * (u * cos(i * tau / n) + v * sin(i * tau / n)) for i in range(n)]
            for t, r in profile
        ],
    )


def assemble():
    for (bone, mat), (vs, fs) in geometry.items():
        name = bone + " | " + mat
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(vs, [], fs)
        mesh.update()
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bm.to_mesh(mesh)
        bm.free()
        mesh.materials.append(materials[mat])
        ob = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(ob)
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
        group = ob.vertex_groups.new(name=bone)
        group.add(list(range(len(vs))), 1.0, "REPLACE")
        ob.modifiers.new("Domingo", "ARMATURE").object = arm
        objects.append(ob)
    geometry.clear()
    bpy.context.view_layer.update()


def face(head):
    ob = head.copy()
    ob.data = head.data.copy()
    ob.name = "Domingo | Portrait"
    bpy.context.scene.collection.objects.link(ob)
    ob.hide_set(False)
    ob.hide_render = False
    ob.data.materials.clear()
    ob.data.materials.append(materials["Skin"])
    objects.append(ob)
    col = ob.data.color_attributes.new(name="Complexion", type="FLOAT_COLOR", domain="POINT")
    for v in ob.data.vertices:
        x, y, z = v.co
        d = abs(y)

        def mask(c, h, s, b):
            return exp(-(((d - c) / s) ** 2) - ((z - h) / b) ** 2) * max(0, min(1, (x - 2) / 3))

        brow = mask(2.9, 157.4, 2.7, 1.08)
        cheek = mask(4, 153.58, 1.9, 1.32)
        eye = mask(3.1, 155.86, 1.86, 1.26)
        lip = mask(0, 148, 2.9, 0.63)
        chin = mask(0, 145.1, 4.1, 1.6)
        beard = mask(4, 146.1, 4.2, 3.6)
        hue = (
            1
            - 0.109 * mask(4.1, 151.7, 1.26, 2.3)
            - 0.52 * eye
            - 0.31 * mask(3.4, 155.4, 2.6, 1.91)
            - 0.45 * beard
        )
        v.co.x += (
            0.85 * brow
            + 0.54 * cheek
            + 0.46 * chin
            - 0.13 * mask(4.4, 150.9, 1.34, 1.3)
            + 0.18 * mask(0, 153, 1, 2.4)
        )
        v.co.y *= 1 + 0.119 * exp(-(((z - 147) / 3.9) ** 2))
        v.co.z += (
            0.21 * mask(3.7, 155.99, 1, 1.58)
            - 0.49 * mask(1.65, 157.25, 1.22, 1.03)
            - 0.17 * mask(2.34, 147.94, 0.89, 0.87)
        )
        flush = 0.12 * cheek + 0.24 * mask(0, 151.2, 1.7, 1.05) + 0.55 * lip
        col.data[v.index].color = (hue, hue * (1 - flush), hue * (1 - 0.72 * flush), 1)
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    sub = ob.modifiers.new("Facial planes", "SUBSURF")
    sub.levels = sub.render_levels = 2
    bpy.context.view_layer.update()
    tree = BVHTree.FromObject(ob, bpy.context.evaluated_depsgraph_get())

    def skin(y, z):
        hit = tree.ray_cast(V((24, y, z)), -X)[0]
        return hit.x if hit else 3

    def K(m):
        return ("head", m)

    for s in [-1, 1]:

        def surf(y, z, o=0):
            return V((skin(y * s, z) + o, s * y, z))

        eye = V((6.39, 3.14 * s, 155.89))
        bead(K("Enamel"), eye, (1.53, 1.6, 1.6), X, 36, 22)
        iris = eye + V((1.56, -0.073 * s, 0.055))
        bead(K("Sable"), iris, (0.594, 0.594, 0.088), X, 28, 9)
        bead(K("Amber"), iris + X * 0.028, (0.519, 0.519, 0.094), X, 28, 9)
        bead(K("Pupil"), iris + X * 0.095, (0.292, 0.292, 0.045), X, 26, 10)
        # Contours follow the sculpt, with rising temples and compressed inner brows.
        for upper in (False, True):
            curve = []
            for i in range(24):
                t = i / 23
                y = 2.02 + 2.23 * t
                z = 155.81 + 0.2 * t + (0.285 if upper else -0.41) * sin(pi * t) ** 0.86
                curve.append(V((6.39 + sqrt(2.56 - (3.14 - y) ** 2 - (z - 155.89) ** 2), s * y, z)))
            cable(K("Sable" if upper else "Lid"), curve, lambda t: 0.027 + 0.037 * sin(pi * t), 8)
        for offset, w in [(0, 0.314), (0.21, 0.195), (-0.24, 0.16)]:
            arc = [
                surf(1.03, 156.69 + offset, -0.07),
                surf(1.62, 156.85 + offset, 0.065),
                surf(2.9, 157.29 + offset, 0.105),
                surf(4.07, 157.79 + offset, 0.067),
                surf(4.96, 157.65 + offset, 0.044),
                surf(5.58, 157.33 + offset, -0.04),
            ]
            cable(
                K("Umber" if offset == 0 else "Sable"),
                smooth(arc),
                lambda t: w * (1.1 - 0.66 * t) * sin(pi * t) ** 0.32,
                10,
                wide=1.43,
                axis=X,
            )
        for i in range(94):
            y = U(1.2, 4.95)
            z = 156.5 + 0.39 * (y - 1) + U(-0.31, 0.19) - 0.57 * max(0, y - 3.97)
            cable(
                K(rand.choice(["Sable", "Umber", "Chestnut"])),
                [surf(y, z), surf(y + 0.26, z + 0.19, 0.418), surf(y + 0.55, z + 0.35, 0.36)],
                0.031,
                5,
            )
        for y, z, h, w in (
            (1.4, 154.95, -0.36, 2.78),
            (3.1, 154.13, -0.14, 1.5),
            (4.4, 155.83, 0.06, 1.1),
            (0.44, 158.39, 1.05, 0.24),
            (0.08, 160.54, 0.12, 3.74),
            (0.21, 161.24, 0.23, 3.36),
            (1.28, 150.83, -1.68, 1.66),
        ):
            curve = [
                surf(y + w * j / 16, z + h * j / 16 - 0.105 * sin(pi * j / 16), -0.016) for j in range(17)
            ]
            cable(K("Lid"), curve, lambda t: 0.036 * sin(pi * t) ** 0.5, 5)

        # The beard follows cheek and jaw curvature, including its outline in profile.
        def jaw(t, u):
            y = 0.02 + 6.4 * t
            top = 147.44 - 1.24 * sin(pi * t) ** 2 + 6.83 * t**2.35
            end = 141.19 + 5.68 * t**2
            z = top + (end - top) * u
            x = skin(s * y, max(z, 144.1 + 2.74 * t * t))
            return V(
                (
                    x + 0.22 + 1.02 * sin(pi * u) - 0.43 * (1 - u) ** 7 - 0.16 * u - 0.18 * t * t,
                    s * y * (1 + 0.046 * sin(u * pi)),
                    z,
                )
            )

        rings(
            K("Umber"),
            [[jaw(i / 32, j / 14) - 0.17 * X for i in range(33)] for j in range(15)],
            caps=False,
            periodic=False,
        )
        for layer in range(3):
            for i in range(39):
                t = (i + U(0.0, 0.95)) / 39
                start, end = [(0.0, 1.0), (-0.055, 0.63), (0.33, 1.06)][layer]
                start += U(-0.064, 0.084)
                end += U(-0.11, 0.03)
                path = []
                for j in range(7):
                    u = start + (end - start) * j / 6
                    path.append(
                        jaw(t * (1 - 0.17 * u * u), u)
                        + V(
                            (U(-0.12, 0.12) + 0.22 * layer + 0.16 * sin(j * pi / 6), s * 0.15 * sin(j + i), 0)
                        )
                    )
                mat = rand.choice(["Umber"] * 5 + ["Chestnut", "Sable"] * 2)
                cable(K(mat), smooth(path, 2), lambda t: 0.29 * sin(pi * t) ** 0.68, 7)
                for k in range(3):
                    mat = rand.choice(["Ash"] + ["Chestnut"] * 6 + ["Sable"] * 14 + ["Umber"] * 12)
                    cable(
                        K(mat),
                        [p + V((0.256, U(-0.071, 0.071) + 0.13 * (k - 1), 0)) for p in path],
                        lambda t: 0.037 * sin(pi * t) ** 0.6,
                        5,
                    )
        for i in range(94):
            t = (i + 0.35) / 94
            path = [
                surf(0.005 + 0.48 * t, 149.03 + 0.92 * t, -0.08),
                surf(0.86, 148.93 + 1.12 * t, 0.52),
                surf(2.17, 148.67 + 0.71 * t, 0.46),
                surf(2.84 + 0.36 * t, 147.98 + 0.84 * t, 0.47),
                surf(3 + 0.98 * t, 146.63 + 0.95 * t, 0.59),
            ]
            pts = smooth(path, 4)
            k = rand.choice(["Umber"] * 7 + ["Chestnut"] * 3 + ["Sable"] * 4)
            r = 0.2 if i % 5 == 0 else 0.046
            cable(
                K(k),
                [p + X * (sin(j * pi / 16) * U(0.08, 0.28)) for j, p in enumerate(pts)],
                lambda u: r * sin(pi * u) ** 0.5,
                7,
            )
    hair()


def hair():
    def K(m):
        return ("head", m)

    # Dark cap under the parted locks, higher hairline towards the temples.
    def dome(a, t):
        b = t * (1.212 + 0.53 * (1 - cos(a)) + 0.31 * sin(a) ** 2)
        return V((-1.44 + 10.88 * cos(a) * sin(b), 8.79 * sin(a) * sin(b), 158.36 + 11.94 * cos(b)))

    rings(K("Umber"), [[dome(i * tau / 72, j / 24) for i in range(72)] for j in range(1, 25)])
    bead(K("Sable"), (-6.1, 0, 149.9), (6.9, 9.35, 13.7), Z, 34, 19)

    def lock(path, radius, shade, n):
        curve = smooth(path, 4)

        def size(t):
            return radius * (0.56 + 0.46 * sin(pi * t) ** 0.6) * (1 - t**4) ** 0.71

        cable(K(shade), curve, size, 12)
        normals = []
        last = None
        for j, p in enumerate(curve):
            tangent = (curve[min(j + 1, len(curve) - 1)] - curve[max(j - 1, 0)]).normalized()
            ref = last if last is not None else V((p.x + 1, p.y, max(0, p.z - 156))).normalized()
            normal = (ref - tangent.dot(ref) * tangent).normalized()
            normals.append((normal, normal.cross(tangent)))
            last = normal
        for k in range(n):
            a = k * tau / n + U(-0.12, 0.12)
            r = U(1.04, 1.19)
            strand = []
            for j, (p, (v, w)) in enumerate(zip(curve, normals)):
                t = j / (len(curve) - 1)
                b = a + 0.36 * sin(5 * t + a)
                strand.append(p + (v * cos(b) + w * sin(b)) * (r * size(t) + 0.017 + U(-0.04, 0.04)))
            tone = rand.choice(["Umber"] * 7 + ["Sable"] * 4 + ["Chestnut"] * 4 + ["Ash"])
            cable(K(tone), strand, lambda t: 0.064 * (1 - t**3), 5)

    for i in range(15):
        a = (i - 7) * 0.13
        x = -1.56 - 11.33 * cos(a)
        y = 10.16 * sin(a)
        lock(
            [
                (-6.7, y * 0.21, 167.89),
                (-10.27, y * 0.53, 166.79),
                (-11.83, y * 0.81, 163.73),
                (x - 1.15, y, 158.7),
                (x - 0.26, y + 1.1, 153.5),
                (x - 1.09, y + 0.57, 149.23),
                (x + 1.83, y, U(140, 143)),
            ],
            U(0.96, 1.48),
            "Umber",
            11,
        )
    for s in [-1, 1]:
        for i in range(22):
            a = 0.72 + 2.49 * i / 21
            x = -1.52 + 11.08 * cos(a)
            y = 9.77 * sin(a)
            mid = U(-1.4, 1.4)
            z = U(133, 141) + (3 if i < 4 else 0)
            path = [
                (-1.14 + 6.88 * cos(a), s * 2, 164.3),
                (-1.14 + 7.45 * cos(a), s * (y * 0.69), 163.3),
                (x, s * y, 159.1),
                (x + mid, s * (y + 0.7), 153.4),
                (x - 1.5, s * (y + mid), 147.9),
                (x - 0.5, s * (y + 1.09), z + 4),
                (x + U(-2, 2), s * (y + U(0.1, 2.45)), max(z, 139)),
            ]
            lock(path, U(1.36, 1.76), rand.choice(["Umber", "Sable"]), 12)
        for i in range(23):
            t = i / 22
            x = 8.62 - 18.32 * t
            z = 158.71 + 11.39 * sqrt(max(0, 1 - ((x + 1.15) / 10.5) ** 2))
            shift = U(-0.77, 0.93)
            path = [
                (x, -s * 0.11, z - 0.87),
                (x + 0.42, s * 2.5, z + shift + 0.12),
                (x + 0.64, s * 5.46, z - 1.65),
                (x - 0.56, s * (8.65 + shift), 159.9 + shift),
                (x - 0.23 + shift, s * (9.24 + shift), 154.37 + 2 * shift),
                (x - 1.89, s * (9.28 + shift), 149.5 + 3 * shift),
                (x + 0.31, s * (10.1 + shift), 145.21),
                (x - 2.66, s * 9.08, U(136.9, 142.2)),
            ]
            lock(path, U(0.67, 1.19), rand.choice(["Sable", "Umber", "Umber"]), 13)
        for i in range(5):
            a = U(-0.68, 0.76)
            path = [
                (8.2, s * 0.45, 163.55),
                (9.13, s * (2.88 + a), 163.15),
                (9, s * (4.74 + a), 161),
                (8.28, s * (5.89 + a), 158.4),
                (7.67, s * (5.56 + 1.42 * a), 155.6),
                (7.23, s * (6.92 + a), 151.8),
                (6.61, s * 5.8, 146 + 1.88 * i),
            ]
            lock(path, U(0.13, 0.47), rand.choice(["Umber", "Sable"]), 6)


def build(rig, head, bust=False):
    global arm
    arm = rig
    palette()
    face(head)
    if not bust:
        torso()
        for s in (-1, 1):
            arms(s)
            legs(s)
        skirt()
        cloak()
        weapons()
    assemble()
    groom()
    return objects


def path(fn, n=48, closed=False):
    return [fn(i / n) for i in range(n if closed else n + 1)]


def rim(k, fn, r, n=48):
    cable(k, path(lambda t: fn(t * tau), n, True), r, 8, True)


def bodypiece(bone, mat, profile, base=(0, 0), tilt=(0, 0), n=42, flute=0, number=8):
    def section(z, rx, ry, a):
        h = z - profile[0][0]
        w = 1 + flute * cos(a * number)
        return V((base[0] + tilt[0] * h + rx * w * cos(a), base[1] + tilt[1] * h + ry * w * sin(a), z))

    rings((bone, mat), [[section(z, x, y, i * tau / n) for i in range(n)] for z, x, y in profile])
    return section


def band(bone, mat, z, h, x, y, at=(0, 0), trim="Brass", tilt=(0, 0)):
    section = bodypiece(
        bone,
        mat,
        [
            (z - h / 2, x - 0.23, y - 0.23),
            (z - h * 0.41, x, y),
            (z + h * 0.41, x, y),
            (z + h / 2, x - 0.23, y - 0.23),
        ],
        at,
        tilt,
    )
    if trim:
        for t in [-0.392, 0.392]:
            rim((bone, trim), lambda a: section(z + t * h, x, y, a), min(0.15, h * 0.093))


def sun(bone, c, w, r, face="Gilt", count=8):
    c = V(c)
    u, v, w = axes(w)

    def pol(a, d, h):
        return c + r * (d * (u * cos(a) + v * sin(a)) + w * h)

    for i in range(count):
        a = tau * i / count
        length = 1 if i % 2 == 0 else 0.78
        verts = [
            pol(a - 0.196, 0.31, 0.031),
            pol(a, length, 0.019),
            pol(a + 0.196, 0.31, 0.031),
            pol(a, 0.2, 0.03),
            pol(a, 0.43, 0.126),
        ]
        part((bone, face), verts, [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (0, 3, 2, 1)])
    for d, m, h, b in [(0.36, "Brass", 0.088, 0.047), (0.29, face, 0.118, 0.019)]:
        loop((bone, m), c + w * r * h, d * r, b * r, w)
    bead((bone, "Brass"), c + w * 0.081 * r, (0.31 * r, 0.31 * r, 0.164 * r), w, 32, 12)
    bead((bone, face), c + w * 0.234 * r, (0.09 * r, 0.09 * r, 0.046 * r), w)
    for i in range(8):
        bead((bone, face), pol(i * pi / 4, 0.196, 0.201), 0.026 * r, n=8, m=5)


def rosette(bone, center, normal, r):
    w = V(normal).normalized()
    c = V(center)
    lathe((bone, "Brass"), c, w, [(-0.9, r * 0.85), (-0.24, r), (0, r), (0.16, r * 0.88)], 28)
    loop((bone, "Gilt"), c + w * 0.16, 0.89 * r, 0.064 * r, w)
    bead((bone, "Blackened"), c + w * 0.1, (r * 0.86, r * 0.86, 0.18), w, 28)
    sun(bone, c + w * 0.285, w, 0.828 * r)


def strap(bone, curve, width, depth=0.28):
    def point(t, y, h=0):
        a = curve(t)
        tan = (curve(t + 0.001) - curve(t - 0.001)).normalized()
        w = V((1, 0.54 * a.y / 18, 0))
        u = tan.cross(w).normalized()
        return a + u * y * width + u.cross(tan) * h

    rows = []
    for j in range(51):
        rows.append(
            [
                point(j / 50, y, d * depth)
                for y, d in [
                    (-0.46, -1),
                    (-0.52, -0.65),
                    (-0.52, 0.7),
                    (-0.47, 1),
                    (0.47, 1),
                    (0.52, 0.7),
                    (0.52, -0.65),
                    (0.46, -1),
                ]
            ]
        )
    rings((bone, "Hide"), rows)
    for s in (-1, 1):
        cable((bone, "Welt"), path(lambda t: point(t, 0.487 * s, depth)), 0.079, 6)
        for i in range(40):
            cable(
                (bone, "Cord"), [point((i + j) / 40, 0.392 * s, depth + 0.015) for j in (0, 0.57)], 0.034, 5
            )
    for i in range(11):
        if i in [4, 5, 6]:
            continue
        p = point(0.04 + i * 0.09, 0, depth)
        bead((bone, "Brass"), p, (0.185, 0.274, 0.27), n=9, m=5)
    t = 0.269
    frame = [
        point(t + dt, y, 0.54) for dt, y in [(-0.042, -0.58), (-0.042, 0.58), (0.042, 0.58), (0.042, -0.58)]
    ]
    cable((bone, "Brass"), frame, 0.219, 9, True)
    cable((bone, "Gilt"), [point(t, y, 0.54) for y in [-0.58, 0.58]], 0.21)
    cable((bone, "Gilt"), [point(t + 0.05, 0, 0.63), point(t, 0, 0.63)], 0.137)


def torso():
    b = "chest"
    bodypiece("spine", "Carbon", [(91, 11, 16), (106, 11, 15), (129, 12, 19), (137, 10, 19), (144, 6, 9)])
    bodypiece("neck", "Glove", [(137, 8, 8), (147, 6, 7), (152, 5, 5)])
    # Radial profiles are shared by the plate, relief and supporting baldric.
    prof = [
        (99, 12.1, 16.3),
        (101, 12.3, 16.5),
        (106, 11.8, 15.7),
        (114, 12.5, 16.1),
        (121, 13.3, 18.2),
        (128, 14.2, 20.5),
        (132, 13.41, 21.2),
        (137, 11.74, 20.4),
        (140, 10.32, 18.5),
        (144, 7.41, 10.6),
        (145, 6, 7),
    ]

    def plate(a, z, o=0):
        j = next((i for i in range(len(prof) - 1) if prof[i + 1][0] >= z), len(prof) - 2)
        h, x, y = V(prof[j]).lerp(V(prof[j + 1]), (z - prof[j][0]) / (prof[j + 1][0] - prof[j][0]))
        c = cos(a)
        crest = abs(c) ** 33 * (1.54 if c > 0 else 0)
        return V(((x + crest + o) * c, (y + o) * sin(a), z))

    def seam(mat, z, bow, r, off=0):
        rim((b, mat), lambda a: plate(a, z + bow * sin(a) ** 2, off), r, 96)

    rings(
        (b, "Steel"), [[plate(i * tau / 96, z) for i in range(96)] for z in [99 + j * 0.5 for j in range(93)]]
    )
    for i in range(3):
        z = 99 + i * 3.59
        rings(
            (b, "Gunmetal"),
            [
                [plate(tau * k / 80, z + h + 4.1 * sin(tau * k / 80) ** 2, o) for k in range(80)]
                for h, o in [(0, 0.36), (0.27, 0.8), (3.93, 0.69), (4.51, 0.09)]
            ],
        )
        seam("Brass", z + 0.19, 4.1, 0.163, 0.78)
        seam("Edge", z + 0.61, 4.1, 0.077, 0.74)
        for j in range(-4, 5):
            a = 0.303 * j
            bead((b, "Brass"), plate(a, z + 1.32 + 4.1 * sin(a) ** 2, 0.85), 0.216)
    for i in range(2):
        seam("Brass", 133 + i * 0.72, 6.8, 0.15, 0.13)
    for s in [-1, 1]:
        for j in range(3):
            cable(
                (b, "Brass" if j == 0 else "Gunmetal"),
                path(lambda t: plate(s * (0.079 + 0.112 * j + 0.49 * t + 0.22 * t * t), 109 + 22 * t, 0.02)),
                0.125,
            )
        for a in [0.28, 0.43, 0.58, 0.73, 0.88, 1.03]:
            bead((b, "Gilt"), plate(s * a, 132.19 + 6.8 * sin(a) ** 2, 0.06), 0.234)
        strap(
            b,
            lambda t: plate(
                s * (0.96 - 1.92 * t),
                137.8 - 33.1 * t,
                0.78 + (0.72 if s > 0 else 0) + 1.23 * exp(-(((t - 0.5) / 0.18) ** 2)),
            ),
            4.21,
        )
    rosette(b, (18.27, 0, 121.16), X, 3.28)
    band("pelvis", "Hide", 97, 7.53, 13.52, 18.36, trim="Welt")
    for z in [93.75, 100.22]:
        rim(("pelvis", "Cord"), lambda a: V((13.58 * cos(a), 18.4 * sin(a), z)), 0.083)
    for i in range(-6, 7):
        if i == 0:
            continue
        a = i * 0.24
        p = V((13.51 * cos(a), 18.39 * sin(a), 97))
        w = V((cos(a), sin(a), 0))
        loop(("pelvis", "Brass"), p + w * 0.12, 0.69, 0.154, w, 16)
        bead(("pelvis", "Gilt"), p + w * 0.13, 0.321)
        if abs(i) == 3:
            cable(
                ("pelvis", "Welt"), [p + w * 0.44 + j * Z for j in [-3.9, 3.9]], 0.56, 10, wide=2.24, axis=w
            )
    rosette("pelvis", (14.06, 0, 97), X, 4.71)
    for s in [-1, 1]:
        cable(
            ("pelvis", "Brass"),
            path(lambda t: V((15.68 * cos(t * 1.55), s * 20.52 * sin(t * 1.55), 96.8 - 5.34 * sin(pi * t)))),
            0.205,
        )
        for j in range(14):
            t = (j + 0.5) / 14
            p = V((15.76 * cos(t * 1.55), s * 20.59 * sin(t * 1.55), 96.6 - 5.34 * sin(pi * t)))
            loop(("pelvis", "Gilt"), p, 1.04, 0.137, (cos(t * 1.55), s * sin(t * 1.55), 0.46 * (-1) ** j), 14)
    scarf()


def scarf():
    b = "chest"

    def wrap(a, t):
        r = (
            13.91
            + 2.09 * sin(t * pi)
            + 1.06 * cos(t * pi * 7 + 1.87 * sin(a * 2) + a)
            + 0.41 * sin(a * 6 - 4 * t)
            + 0.23 * cos(t * pi * 17 - 2 * a)
        )
        x = cos(a)
        return V(
            (
                (r + 4.24 - 5.85 * t + 0.53 * cos(a * 3 + 2 * t) - max(0, -x) * 5.35 * (1 - t) ** 1.2) * x,
                (r + 1.34 - 1.3 * t) * sin(a),
                131.79
                + 13.51 * t
                - (4.07 - 2.26 * t) * max(0, x) ** 4
                + 4.13 * (1 - x * x)
                + 8.68 * max(-x, 0)
                + 0.91 * sin(3 * a + 3 * t)
                + 0.49 * sin(a * 8 - 6 * t),
            )
        )

    rings((b, "Velvet"), [[wrap(i * tau / 108, j / 39) for i in range(108)] for j in range(40)], caps=False)
    for j in [0, 4]:

        def fold(a):
            t = j * 0.25
            return wrap(a, t) + V((0.14 * cos(a), 0.14 * sin(a), 0))

        rim((b, "Crimson" if j in [1, 3, 4] else "Velvet"), fold, 0.375, 105)
        if j == 0:
            rim((b, "Cord"), lambda a: fold(a) + V((0.25 * cos(a), 0.25 * sin(a), -0.18)), 0.098, 105)
    for s in (-1, 1):
        rosette(b, (12.49, s * 14.37, 136.5), (1, s * 0.22, 0.2), 2.62)


def arms(s, with_hands=True):
    suffix = ".L" if s > 0 else ".R"
    arm = "upper_arm" + suffix
    fore = "forearm" + suffix
    hand = "hand" + suffix
    bodypiece(
        arm,
        "Glove",
        [(108, 5.42, 5.3), (113, 6.19, 6.1), (119, 7, 6.55), (128, 7.8, 7.1), (135, 7.4, 7.4), (140, 5, 6)],
        (1, 27 * s),
        (-0.03, -s * 0.17),
        flute=0.036,
    )
    for i in range(8):
        z = 109.56 + i * 2.18
        y = s * (27.3 - 0.17 * (z - 108))
        x = 6.32 + i * 0.21
        band(
            arm,
            "Gunmetal" if i % 3 else "Blackened",
            z,
            2.58,
            x,
            x - 0.5,
            (1, y),
            "Edge" if i % 4 == 3 else None,
        )

    def guard(b, cy, cx, z, rx, ry, h, mat, n, flutes=0.027):
        def pos(a, t):
            k = (1 - (t * 0.961) ** 2) ** 0.54 * (1 + flutes * cos(n * a) * (0.55 + 0.45 * t))
            return V(
                (
                    cx + rx * k * cos(a),
                    s * cy + ry * k * sin(a),
                    z + h * t - 1.48 * s * sin(a) * (1 - t) + 0.83 * cos(2 * a) * (1 - t),
                )
            )

        rings((b, mat), [[pos(i * tau / 80, j / 20) for i in range(80)] for j in range(21)])
        for j, m, r in [
            (0, "Brass", 0.426),
            (0.056, "Gilt", 0.127),
            (0.122, "Brass", 0.139),
            (0.965, "Edge", 0.15),
        ]:
            rim((b, m), lambda a: pos(a, j), r, 80)
        for i in range(n):
            a = tau * i / n
            bead((b, "Gilt"), pos(a, 0.205), 0.318)
            if mat == "Steel":
                cable(
                    (b, "Brass" if i % 2 == 0 else "Edge"), path(lambda t: pos(a, 0.26 + 0.73 * t), 17), 0.085
                )
        bead((b, "Brass"), (cx, s * cy, z + h), (rx * 0.279, ry * 0.28, 0.55))

    guard(arm, 24.98, 0, 121.85, 9.31, 8.57, 9.37, "Gunmetal", 10)
    guard(arm, 24.01, 0, 125.48, 10.11, 9.26, 9.96, "Steel", 10)
    guard(arm, 23.14, -0.29, 129.76, 11.39, 10.98, 12.98, "Steel", 10)
    rosette(arm, (10.93, 23.14 * s, 135.24), (1, 0.08 * s, 0.27), 2.53)
    bead((fore, "Blackened"), (1.31, s * 27.36, 110.34), (6.9, 6.7, 6.25), n=26, m=14)
    rosette(fore, (1.25, s * 33.77, 110.42), s * Y, 4.13)
    sec = bodypiece(
        fore,
        "Steel",
        [
            (89.3, 5.1, 5.3),
            (91, 5.11, 5),
            (97, 5.53, 5.41),
            (101, 6.41, 6.39),
            (107, 6.74, 6.69),
            (108, 6.54, 6.5),
        ],
        (3.62, 29 * s),
        (-0.113, -0.082 * s),
        60,
        0.037,
        10,
    )
    for j in range(10):
        a = j * tau / 10
        cable(
            (fore, "Brass" if j % 2 == 0 else "Edge"),
            [sec(91, 5.11, 5, a), sec(97, 5.53, 5.41, a), sec(101, 6.41, 6.39, a), sec(107, 6.74, 6.69, a)],
            0.105,
        )
    for z, r in [(91.9, 5.73), (104.8, 7.18)]:
        at = (3.62 - 0.113 * (z - 89), s * (29 - 0.082 * (z - 89)))
        band(fore, "Hide", z, 3.13, r, r, at)
        for a in [-0.84, 0, 0.84]:
            bead((fore, "Gilt"), (at[0] + r * cos(a), at[1] + r * sin(a), z), 0.33)
    if not with_hands:
        return
    # A padded palm, four flexed separate fingers, folded thumb and steel knuckles.
    bead((hand, "Glove"), (4.2, s * 29, 86.23), (5.27, 4.49, 6.28), Z, 24, 16)
    for i in range(4):
        z = 89.13 - 2.23 * i
        r = [1.29, 1.34, 1.23, 1.14][i]
        pts = [
            (5, s * 32.13, z + 0.72),
            (8.43, s * 31.34, z + 0.23),
            (9.13, s * 28.8, z),
            (8.11, s * 26.74, z - 0.31),
            (6.13, s * 26.55, z - 0.57),
        ]
        cable((hand, "Hide"), smooth(pts), r, 12)
        bead((hand, "Gunmetal"), (8.56, s * 31.49, z + 0.27), (1.36, 1.43, 1.17))
        bead((hand, "Brass"), (9.47, s * 32.3, z + 0.23), 0.32)
        cable((hand, "Steel"), smooth(pts[1:3]), r * 1.039, 12)
    cable(
        (hand, "Hide"),
        smooth(
            [
                (3.68, s * 27.32, 89.23),
                (6.43, s * 25.65, 89.58),
                (8.99, s * 26.02, 87.84),
                (9.37, s * 26.57, 86.68),
            ]
        ),
        lambda t: 1.62 - 0.48 * t,
        12,
    )
    bead((hand, "Gunmetal"), (4.22, 32.42 * s, 86.56), (4.53, 1.74, 5.38), n=20, m=14)


def legs(s):
    suffix = ".L" if s > 0 else ".R"
    thigh = "thigh" + suffix
    shin = "shin" + suffix
    boot = "foot" + suffix
    at = (0.2, 11 * s)
    bodypiece(
        thigh,
        "Carbon",
        [
            (43, 6.5, 6.56),
            (52, 7.29, 7.11),
            (59, 8.29, 8.35),
            (72, 9.03, 9.04),
            (86, 9.36, 8.47),
            (91, 7.74, 8.7),
        ],
        at,
        n=52,
        flute=0.055,
    )
    band(thigh, "Hide", 56.6, 3.9, 8.63, 8.45, at)
    bodypiece(
        shin,
        "Hide",
        [
            (5, 6, 5.26),
            (9, 6.75, 5.42),
            (12, 6.26, 5.78),
            (16, 5.94, 5.67),
            (22, 6.22, 5.79),
            (34, 7.78, 7.12),
            (39, 7.92, 7.4),
            (43, 7.53, 7.22),
            (48, 6.34, 6.58),
            (51, 6.67, 6.26),
        ],
        at,
        flute=0.03,
    )
    for z, r in [(9, 6.82), (12.6, 6.44), (15.6, 6.44), (22.4, 6.96), (35.2, 8.6), (40, 8.64), (47.64, 7.83)]:
        band(
            shin, "Glove" if z < 20 else "Hide", z, 2.31, r, r - 0.45, at, trim="Welt" if z < 20 else "Brass"
        )

    def plate(a, t):
        r = 6.21 + 2.03 * t + 1.01 * sin(t * pi) + 0.54 * cos(6 * a)
        return V(
            (
                1.25 + r * cos(a),
                11 * s + (r - 0.67) * sin(a),
                13.65 + 26.9 * t + (3.69 - 1.63 * t) * abs(sin(a)),
            )
        )

    rings(
        (shin, "Gunmetal"),
        [[plate(i * 1.33 / 24, j / 20) for i in range(-24, 25)] for j in range(21)],
        caps=False,
        periodic=False,
    )
    for a in [-1.33, -0.97, 0, 0.97, 1.33]:
        cable((shin, "Brass" if abs(a) > 1 else "Edge"), path(lambda t: plate(a, t)), 0.18)
        for t in [0.16, 0.8]:
            bead((shin, "Brass"), plate(a, t), 0.33)
    for t in [0, 1]:
        cable((shin, "Brass"), path(lambda u: plate(-1.33 + 2.66 * u, t)), 0.24)

    def knee(a, r):
        return V(
            (
                6.58 + 4.43 * sqrt(1 - r * r) + 0.58 * abs(sin(a)) ** 5,
                11 * s + 7.46 * r * cos(a),
                48.75 + 7.13 * r * sin(a) * (1 + 0.24 * abs(sin(a)) ** 6),
            )
        )

    rings((shin, "Steel"), [[knee(tau * i / 52, j / 20) for i in range(52)] for j in range(1, 21)])
    for r, m, d in [(0.99, "Brass", 0.51), (0.93, "Gilt", 0.126), (0.76, "Brass", 0.127)]:
        rim((shin, m), lambda a: knee(a, r), d, 52)
    for i in range(10):
        bead((shin, "Gilt"), knee(tau * i / 10, 0.847), 0.243)
    sun(shin, (10.94, s * 11, 48.75), X, 4.39)

    # Build the shoe from a heel, welt, toe and instep over a flat sole.
    def footprint(a, x, y, h):
        return V((6.2 + x * cos(a), 11 * s + y * sin(a) * (1 + 0.147 * cos(a)) + s * 1.85 * cos(a), h))

    for m, prof in [
        ("Glove", [(12.85, 5.99, 0.1), (13.43, 6.22, 0.39), (13.48, 6.32, 1.97), (13.29, 6.25, 2.39)]),
        (
            "Hide",
            [
                (13.1, 6.26, 2.12),
                (13.1, 6.26, 3.41),
                (12.56, 6, 5.23),
                (11.36, 5.66, 6.81),
                (8.62, 5.26, 7.68),
                (6.26, 5.09, 8.78),
            ],
        ),
    ]:
        rings((boot, m), [[footprint(tau * i / 40, x, y, h) for i in range(40)] for x, y, h in prof])
    rim((boot, "Welt"), lambda a: footprint(a, 13.27, 6.25, 2.32), 0.22)
    bead((boot, "Gunmetal"), (14.02, s * 12.24, 4.2), (5.39, 6.06, 2.88), n=28, m=12)
    for x in [7.3, 12.23]:
        cable(
            (boot, "Brass" if x > 10 else "Welt"),
            path(
                lambda t: V(
                    (x + 0.96 * sin(t * pi), 11.6 * s + 6.22 * cos(pi * t), 2.76 + 4.94 * sin(pi * t))
                ),
                22,
            ),
            0.26,
        )


def skirt():
    bodypiece("pelvis", "Indigo", [(79, 10.06, 16.3), (90, 12.14, 18.63), (100, 11.34, 16.22)])
    for s in [-1, 1]:
        b = "thigh.L" if s > 0 else "thigh.R"

        def flap(a, t):
            h = 96 - 34.81 * t + (2.39 * sin(a * 1.51 + 0.47) + 2.57 * sin(a * 3.21)) * t**3
            a = a + 0.065 + 0.074 * t
            f = (0.49 + 0.73 * t) * sin(13 * a + 1.2 * t + 0.61 * s) + 0.36 * sin(23 * a - 1.7 * t)
            return V(
                (
                    (12.37 + 4.29 * t + 1.02 * sin(t * pi) + f) * cos(a),
                    s * (18.39 + 5.12 * t + 2.42 * sin(t * pi) ** 0.69 + f) * sin(a),
                    h,
                )
            )

        for j in range(4):
            a0 = j * pi / 4
            rows = [[flap(a0 + pi * i / 120, j / 27) for i in range(31)] for j in range(28)]
            rings((b, "Broadcloth" if j % 2 == 0 else "Indigo"), rows, caps=False, periodic=False)
            cable((b, "Cord"), [row[0] for row in rows], 0.17)
            for t in [1, 0.948]:
                cable((b, "Cord"), path(lambda u: flap(a0 + u * pi / 4, t)), 0.151)
        for i in range(12):
            a = 0.126 + i * 0.253
            cable(
                (b, "Cord"),
                [flap(a + da, t) for da, t in [(0, 0.835), (-0.056, 0.895), (0, 0.953), (0.056, 0.895)]],
                0.114,
                6,
                True,
            )
            bead((b, "Brass"), flap(a, 0.89), 0.267)
    for j in [0, 1]:

        def tassel(u, t):
            return V(
                (
                    11.8 + 2.18 * t + 0.67 * sin(u * 7 + 5 * t) + 1.39 * j,
                    10.81 + (u - 0.5) * 7.29 + 4.87 * sin(3 * t) + t * (3.32 - j * 5.32),
                    95 - (36.1 - 4.45 * j) * t + 3.31 * u * t,
                )
            )

        rings(
            ("pelvis", "Velvet" if j else "Crimson"),
            [[tassel(i / 24, k / 36) for i in range(25)] for k in range(37)],
            caps=False,
            periodic=False,
        )
        for u in [0, 1]:
            cable(("pelvis", "Crimson"), path(lambda t: tassel(u, t)), 0.224)
        for i in range(12):
            cable(("pelvis", "Velvet"), [tassel(i / 12, 1), tassel(i / 12, U(1.02, 1.083))], 0.112)
    bead(("pelvis", "Velvet"), (11.82, 12.8, 95.18), (4.11, 4.42, 3.15), n=24, m=14)
    for j in range(3):
        rim(
            ("pelvis", "Crimson"),
            lambda a: V((11.82 + 4.15 * cos(a), 11.78 + j + sin(a), 95.18 + 3.14 * sin(a))),
            0.57,
        )


def cloak():
    b = "cape.upper"

    def cloth(u, t, o=0):
        width = 20.87 + 9.7 * t + 2.25 * sin(pi * t)
        hem = 41.56 + 15.92 * abs(u) ** 1.19 + 1.84 * sin(7 * u)
        z = 145.14 - 3.89 * u * u - (145.14 - hem) * t - 8.76 * (1 - u * u) * sin(3 * t * pi) * exp(-4 * t)
        x = (
            -15.91
            - 8.41 * t
            - 3.61 * t * t
            + 6.38 * u * u
            + 2.32 * cos(12.56 * u + 2 * t)
            + 1.34 * cos(21 * u - 1.06 * t)
            + 0.51 * sin(33 * u + 5 * t)
        )
        x -= 3.16 * exp(-4.3 * t) * (1 - u * u) + 2.01 * exp(-4 * t) * sin(6.54 * pi * t + 4 * u * u)
        x = x * (1 - exp(-24 * t)) + (-14.7 + 11.32 * u * u) * exp(-24 * t)
        return V((x - o, width * u + 3.47 * t * t * sin(5 * t - 2.55 * u), z))

    k = (b, "Cord")
    rings(
        (b, "Broadcloth"),
        [[cloth(i / 64 - 1, j / 94) for i in range(129)] for j in range(95)],
        caps=False,
        periodic=False,
    )
    for s in [-1, 1]:
        for u, r in [(1, 0.35), (0.946, 0.127)]:
            cable(k, path(lambda t: cloth(s * u, t, 0.12), 88), r)
    for t, r in [(1, 0.31), (0.979, 0.159), (0.905, 0.217), (0.886, 0.124)]:
        cable(k, path(lambda a: cloth(a * 2 - 1, t, 0.126), 162), r)

    def stitch(points, w=0.154):
        c = []
        for q, p in zip(points, points[1:]):
            for i in range(9):
                c.append(cloth(q[0] + (p[0] - q[0]) * i / 9, q[1] + (p[1] - q[1]) * i / 9, 0.18))
        c.append(cloth(*points[-1], 0.18))
        cable(k, c, w)

    for i in range(16):
        u = (i - 7.5) * 0.116
        stitch([(u, 0.91), (u + 0.057, 0.94), (u, 0.97), (u - 0.057, 0.94), (u, 0.91)], 0.197)
        bead(k, cloth(u, 0.94, 0.2), 0.48)

    def circle(a, r):
        u = r * cos(a) / 28
        return (u, 0.711 + (r * sin(a) + 14 * abs(u) ** 1.24 + 1.84 * sin(7 * u)) / 101)

    for r in [3.4, 4.63, 5.77]:
        stitch([circle(i * tau / 60, r) for i in range(61)], 0.261)
    for j in range(16):
        a = j * pi / 8
        end = 14.23 if j % 2 == 0 else 9.22
        stitch([circle(a - 0.121, 6.8), circle(a, end), circle(a + 0.121, 6.8)], 0.214)
        stitch([circle(a, 6.51), circle(a, end)], 0.208)
        bead(k, cloth(*circle(a, end + 1.3), 0.23), 0.311)
    stitch([(0, 0.69), (0.063, 0.711), (0, 0.731), (-0.063, 0.711), (0, 0.69)], 0.283)
    for s in [-1, 1]:
        for i in range(10):
            t = 0.19 + i * 0.066
            u = s * (0.86 - 0.152 * sin(pi * t))
            stitch([(u, t - 0.019), (u + 0.04, t), (u, t + 0.019), (u - 0.04, t), (u, t - 0.019)], 0.125)


def weapons(with_handle=True):
    b = "shield"
    w = V((0.509, 0.86, 0.037)).normalized()
    c = V((5, 29, 86.34))
    if with_handle:
        shield_handle(b, c, w)
    shield_and_blade(b, c, w)


def shield_handle(b, c, w):
    # A real strap and stand-off on the back hold the boss away from the hand.
    cable((b, "Hide"), [c - Z * 8, c + Z * 8], 1.24, 14)
    for s in [-1, 1]:
        cable(
            (b, "Brass"),
            smooth([c + Z * 5.1 * s, c + Z * 5.3 * s + w * 4.29, c + Z * 7.1 * s + w * 9.16]),
            1.01,
            12,
        )


def shield_and_blade(b, c, w):
    c += w * 10.81
    lathe((b, "Oak"), c, w, [(-2, 0.1), (-2, 20.92), (-1.91, 21.64), (-0.36, 21.64), (-0.19, 20.94)], 80)
    lathe(
        (b, "Gunmetal"),
        c,
        w,
        [(-0.32, 20.86), (0.02, 20.91), (0.36, 18.1), (0.84, 13), (0.98, 7.42), (1.03, 0.1)],
        80,
    )
    lathe(
        (b, "Brass"),
        c,
        w,
        [(-2.27, 20.57), (-2.15, 21.93), (-1.77, 22.17), (-0.37, 22.17), (0.36, 21.73), (0.56, 20.3)],
        80,
    )
    for off, d, r, mat in [
        (0.35, 21.65, 0.26, "Gilt"),
        (0.55, 20.49, 0.24, "Gilt"),
        (0.256, 19.37, 0.17, "Brass"),
        (0.454, 17.47, 0.227, "Brass"),
        (0.576, 16.68, 0.099, "Gilt"),
        (-2, 19.42, 0.21, "Brass"),
    ]:
        loop((b, mat), c + w * off, d, r, w, 88)
    u, v, w = axes(w)
    for j in range(32):
        a = tau * j / 32
        bead((b, "Gilt"), c + 0.42 * w + 18.53 * (u * cos(a) + v * sin(a)), 0.356, n=9, m=6)
    sun(b, c + 1.05 * w, w, 16.49)
    b = "sword"
    c = V((5.84, -29.03, 86.28))
    w = V((0.287, -0.322, -1)).normalized()
    u = V((0.35, 0.936, -0.18))
    u = (u - u.dot(w) * w).normalized()
    v = w.cross(u)
    lathe((b, "Hide"), c, w, [(-10.74, 1.13), (-9, 1.39), (6.84, 1.45), (7.43, 1.69)], 18)
    for i in range(14):
        loop((b, "Brass"), c + w * (-9.2 + i * 1.18), 1.418, 0.138, w, 18)
    bead((b, "Brass"), c - w * 11.63, (2.4, 2.4, 2.65), w, 16, 9)
    loop((b, "Gilt"), c - w * 11.63, 2.42, 0.176, w)
    h = c + w * 7.27
    cable(
        (b, "Brass"),
        [h + u * (t * 11.04) + w * (1.53 * t * t) for t in [j / 18 for j in range(-18, 19)]],
        lambda t: 0.78 + 1.3 * abs(t - 0.5) ** 1.18,
        12,
    )
    for s in [-1, 1]:
        bead((b, "Gilt"), h + u * (11.41 * s) + w * 1.49, (1.72, 1.72, 2.07), u, 16, 9)
        rosette(b, h + v * 1.29 * s, v * s, 2.88)
    lathe((b, "Brass"), h, w, [(-1.41, 2.19), (1.42, 2.87), (4, 2.27)], 20)
    levels = [(3.06, 2.67), (4, 2.97), (6, 2.93), (53, 2.29), (67, 1.54), (76.25, 0.015)]
    for s in [-1, 1]:
        for side in [-1, 1]:
            for mat, start, end in [
                ("Edge", 0, 0.18),
                ("Steel", 0.18, 0.268),
                ("Blade", 0.268, 0.71),
                ("Edge", 0.71, 1),
            ]:

                def blade(d, r, f):
                    return h + w * d + u * side * f * r + v * s * r * (1 - f) * 0.286

                rows = [[blade(d, r, start), blade(d, r, end)] for d, r in levels]
                rings((b, mat), rows, caps=False, periodic=False)
    for s in [-1, 1]:
        cable(
            (b, "Brass"),
            [h + u * 2.51 * s + w * 2, h + u * 2.41 * s + w * 6, h + u * 1.95 * s + w * 9.13],
            0.177,
        )


def stance(rig, low_guard=False):
    # Keep the original action library and give this file an independent review pose.
    if rig.animation_data and rig.animation_data.action:
        rig.animation_data.action.use_fake_user = True
        rig.animation_data.action = None

    def turn(name, axis, angle):
        bone = rig.pose.bones[name]
        pivot = Matrix.Translation(bone.head)
        bone.matrix = pivot @ Matrix.Rotation(radians(angle), 4, axis) @ pivot.inverted() @ bone.matrix
        bpy.context.view_layer.update()

    turn("forearm.L", "Y", -51 if low_guard else -30)
    turn("forearm.R", "Y", -5 if low_guard else -9)
    if not low_guard:
        turn("shield", "Z", -14)
        turn("sword", "Y", 5)
    turn("head", "Z", -4)
    turn("head", "Y", 3)
    for s, side in [(-1, ".R"), (1, ".L")]:
        turn("thigh" + side, "X", s * 2.68)
        turn("thigh" + side, "Y", -s * 2.72)
        turn("foot" + side, "Y", s * 2.72)
        turn("foot" + side, "X", -s * 2.68)
        turn("foot" + side, "Z", s * 6.4)


def groom():
    # Sweep long side locks back from the jaw and tuck their ends under the collar.
    for ob in objects:
        if ob.name not in {"head | Umber", "head | Sable", "head | Chestnut", "head | Ash"}:
            continue
        for v in ob.data.vertices:
            p = v.co
            edge = min(1, max(0, (abs(p.y) - 6.64) / 1.68))
            back = min(1, max(0, (-p.x - 3.1) / 4.3))
            t = min(1, max(0, (162 - p.z) / 15))
            p.x -= edge * t * (3.55 + 2.54 * max(0, (p.x - 3) / 6.0))
            p.x += back * t**2 * 5.9
            p.z += max(edge, back) * max(0, 153 - p.z) * 0.328
            p.y *= 1 - 0.15 * t * t * max(edge, back)
        ob.data.update()
