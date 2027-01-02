"""Complete the meeting studies with articulated equipment, boots and bipedal legs.
All distances are Blender authoring centimetres. No actor stats or map dimensions.
"""

from math import sin, cos, tau, pi
from mathutils import Vector as V
import bpy
import captain as c
from captain import X, Y, Z, bead, lathe, bodypiece, band, loop, rings, cable
import grip
import studio

DYES = {
    "Caella": ("Cream", "Teal", "Petrol", "Brass"),
    "Argento": ("Habit", "Habit", "Cream", "Cord"),
    "Ronnie": ("Wine", "Carbon", "Scarlet", "Gilt"),
    "Rulo": ("Steel", "Leaf", "Gunmetal", "Brass"),
}


def transfer(label, target, scale=1, old=V(), new=V(), rotation=None):
    """Rebase just the pending geometry, before grouping meshes by joint."""
    for key in list(c.geometry):
        if key[0] != label:
            continue
        verts, faces = c.geometry.pop(key)

        def where(p):
            q = V(p) - old
            return new + scale * (rotation @ q if rotation else q)

        c.part((target, key[1]), [where(v) for v in verts], faces)


def widen(arms, legs):
    # Move the entire chain and the existing IK targets by the same rest offset.
    r = studio.rig
    r.hide_set(False)
    bpy.context.view_layer.objects.active = r
    bpy.ops.object.mode_set(mode="EDIT")
    for side, s in ((".L", 1), (".R", -1)):
        for name in (
            "upper_arm",
            "forearm",
            "hand",
            "thigh",
            "shin",
            "foot",
            "foot_ik",
            "knee_pole",
            "shield",
            "sword",
        ):
            if name == "shield" and s < 0 or name == "sword" and s > 0:
                continue
            b = r.data.edit_bones[name if name in ("shield", "sword") else name + side]
            offset = arms if name in ("upper_arm", "forearm", "hand", "shield", "sword") else legs
            b.translate(V((0, s * offset, 0)))
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.context.view_layer.update()


def sleeve(role, s, offset):
    base, skirt, contrast, metal = DYES[role]
    side = ".L" if s > 0 else ".R"
    arm = "upper_arm" + side
    fore = "forearm" + side
    r = {"Caella": 0.78, "Argento": 1.0, "Ronnie": 0.96, "Rulo": 1.18}[role]
    at = (1, (27 + offset) * s)
    curve = (-0.044, -0.19 * s)
    bodypiece(
        arm,
        base,
        [
            (107, 5.61 * r, 5.96 * r),
            (111, 6.52 * r, 6.6 * r),
            (120, 7.35 * r, 7.5 * r),
            (128, 9.03 * r, 8.75 * r),
            (135, 8.84 * r, 8.1 * r),
            (139, 6.54 * r, 6.72 * r),
            (141, 2.4 * r, 3.8 * r),
        ],
        at,
        curve,
        n=40,
        flute=0.059,
    )
    band(arm, contrast, 115, 3.1, 7.27 * r, 7.34 * r, (0.87, (26.52 + offset) * s), metal, curve)
    # Round cap over the pivot, then a tapered cuff that follows the wrist.
    bead((fore, base), (1, (27 + offset) * s, 111), (6.12 * r, 6.15 * r, 6.67 * r), Z, 24, 12)
    bodypiece(
        fore,
        base,
        [
            (87.4, 4.33, 4.54),
            (93, 5.49 * r, 5.22 * r),
            (101, 6.55 * r, 6.31 * r),
            (108, 5.92 * r, 6.01 * r),
            (112, 5.28 * r, 5.32 * r),
        ],
        (2.1, s * (28 + offset)),
        (-0.09, -0.091 * s),
        n=48,
        flute=0.055,
    )
    shell = "Gunmetal" if role == "Rulo" else "Hide" if role == "Ronnie" else contrast
    cuff = 1.09 if role == "Caella" else 0
    band(
        fore,
        shell,
        95.7,
        11,
        6.13 * r + 0.34 + cuff,
        6.01 * r + 0.51 + cuff,
        (1.44 if role == "Caella" else 2.67, s * (28.5 + offset - 1.22 * (role == "Caella"))),
        metal,
        (-0.09, -0.09 * s),
    )
    for h in (92, 95, 98):
        bead((fore, metal), (2.61 + 6.14 * r + 0.34 * (role == "Caella"), s * (28.7 + offset), h), 0.42, X)
    if role == "Ronnie":
        for j in range(2):
            band(
                arm,
                "Scarlet",
                124 + j * 4.45,
                1.12,
                (8.8 + j * 0.68) * r,
                (8.47 + j * 0.64) * r,
                (0.38, (24.45 + offset - 0.7 * j) * s),
                metal,
            )
    if role == "Rulo":
        band(fore, "Steel", 102, 3.44, 8.33, 8.01, (1.9, (27.99 + offset) * s), metal)


def chausses(role, s, width):
    side = ".L" if s > 0 else ".R"
    base, skirt, contrast, metal = DYES[role]
    thigh = "thigh" + side
    shin = "shin" + side
    foot = "foot" + side
    r = 1.17 if role == "Rulo" else 0.87 if role == "Caella" else 1
    y = width * s
    bodypiece(
        thigh,
        "Carbon",
        [
            (45, 6.5 * r, 6.18 * r),
            (54, 7.6 * r, 6.95 * r),
            (70, 9.7 * r, 8.46 * r),
            (83, 10.84 * r, 9.72 * r),
            (92, 8.17 * r, 9.37 * r),
        ],
        (0, y),
        n=44,
        flute=0.031,
    )
    bead((shin, "Carbon"), (1, y, 49), (6.94 * r, 7.11 * r, 7.5), Z, 28, 16)
    leather = "Welt" if role in ("Caella", "Rulo") else "Hide"
    bodypiece(
        shin,
        leather,
        [
            (5, 5.89 * r, 5.27 * r),
            (15, 5.33 * r, 4.92 * r),
            (28, 6.3 * r, 5.53 * r),
            (36, 7.55 * r, 6.37 * r),
            (46, 7.11 * r, 6.34 * r),
            (49, 6.4 * r, 5.98 * r),
        ],
        (0.3, y),
        n=40,
        flute=0.017,
    )
    band(shin, "Hide", 42, 6.11, 7.98 * r, 6.99 * r, (0.49, y), metal)
    for z in (13.7, 18.3, 39):
        rad = (7.49 if z > 28 else 5.96) * r
        band(shin, "Blackened", z, 2.17, rad, rad * 0.937, (0.15, y), None)
        bead((shin, metal), (0.1, y + s * rad * 0.92, z), (1.53, 0.68, 1.24), Z, 16, 8)
    if role == "Rulo":
        bead((shin, "Steel"), (6.71, y, 48), (6, 8.97, 9.23), Z, 28, 16)
        c.rosette(shin, (12.5, y, 48), X, 3.45)
    bead((foot, leather), (3.44, y, 7.39), (11.24 * r, 6.02 * r, 6.32), Z, 44, 19)
    bead((foot, leather), (9.08, y, 5.27), (10.14 * r, 6.37 * r, 4.45), Z, 44, 16)
    bodypiece(
        foot,
        "Blackened",
        [
            (0.17, 12.42 * r, 6.09 * r),
            (1, 13.74 * r, 6.52 * r),
            (3.1, 13.67 * r, 6.63 * r),
            (4, 12.46 * r, 6.18 * r),
        ],
        (6.4, y),
        n=48,
    )
    # The tails separate at the hip and move independently with each leg.
    if role == "Caella":
        import caella

        caella.panels(s, thigh)
        return
    h = {"Argento": 48, "Ronnie": 29, "Rulo": 22}[role]

    def panel(a, t):
        f = (0.21 + 0.68 * t) * sin(14 * a + 0.67 * t)
        return V(
            (
                (13.96 * r + 4.57 * t + f) * cos(a),
                s * ((width + 8.74 * r + t * 6.13 + f) * sin(a)),
                95.6 - h * t + 3.4 * t * t * cos(5 * a),
            )
        )

    for j in range(3):
        start = 0.18 + j * (pi - 0.36) / 3
        rows = [[panel(start + i * (pi - 0.36) / 108, t / 20) for i in range(37)] for t in range(21)]
        rings((thigh, skirt if j != 1 else contrast), rows, caps=False, periodic=False)
        cable((thigh, metal), rows[-1], 0.19)
        cable((thigh, metal), [w[0] for w in rows], 0.139)
        if j != 1:
            cable((thigh, metal), rows[-2], 0.11)


def waist(role):
    base, skirt, contrast, metal = DYES[role]
    r = {"Caella": 0.80, "Argento": 0.95, "Ronnie": 0.94, "Rulo": 1.19}[role]
    bodypiece(
        "spine",
        base,
        [
            (87, 11.34 * r, 16.1 * r),
            (95, 11.7 * r, 16.62 * r),
            (107, 11.48 * r, 16.61 * r),
            (113, 11.82 * r, 17.79 * r),
            (118, 12.18 * r, 18.38 * r),
        ],
        flute=0.037,
    )
    bodypiece(
        "pelvis",
        skirt,
        [(79, 11 * r, 16.7 * r), (86, 12.91 * r, 17.82 * r), (96, 11.52 * r, 16.35 * r)],
        flute=0.02,
    )
    band("pelvis", "Hide", 95.83, 7.58, 14.14 * r, 18.28 * r, trim=metal)
    c.rosette("pelvis", (14.27 * r, 0, 95.83), X, 4.8)
    for j in range(16):
        a = tau * j / 16
        bead(("pelvis", metal), (14.18 * r * cos(a), 18.42 * r * sin(a), 95.84), 0.43)
    # Leather pouch, flap, latch and two belt keepers.
    p = V((7.83 * r, 16.62 * r, 89.46))
    bead(("pelvis", "Hide"), p, (6.45, 4.62, 7.7), Z, 24, 14)
    bead(("pelvis", "Welt"), p + Z * 2.25 + X * 1.31, (5.91, 4.89, 4.46), Z, 24, 12)
    bead(("pelvis", metal), p + X * 7.03, 1.05)
    for s in (-1, 1):
        cable(
            ("pelvis", contrast),
            [
                (12.61 * r, s * 8.28 * r, 91.64),
                (13.4 * r, s * 7.83 * r, 95.72),
                (12.61 * r, s * 8.28 * r, 100.01),
            ],
            1.21,
            10,
        )


def residents(role):
    import cast

    width = {"Rulo": 3.52, "Caella": -4.61, "Ronnie": -0.54, "Argento": 0.0}[role]
    legs = 1.56 if role == "Rulo" else -1.3 if role == "Caella" else 0.0
    widen(width, legs)
    if role == "Caella":
        import caella

        caella.portrait(cast)
        transfer("chest", "head")
    elif role != "Rulo":
        cast.portrait(role)
        transfer("chest", "head")
    else:
        cast.ucumar(articulated=True)
        for bone, mat in list(c.geometry):
            if mat not in ("Steel", "Brass", "Gunmetal", "Edge", "Leaf", "Cord"):
                c.geometry["head", mat] = c.geometry.pop((bone, mat))
    if role == "Caella":
        caella.tunic(cast)
    else:
        cast.coat(role, articulated=True)
        waist(role)
    for s in [-1, 1]:
        sleeve(role, s, width)
        chausses(role, s, 11 + legs)
        if s < 0:
            grip.glove(-1, grip.SWORD, grip.EDGE, -Y)
            anchor = grip.SWORD if role == "Caella" else V()
            transfer("hand.R", "hand.R", 0.91 if role == "Caella" else 1, anchor, anchor - Y * width)
        else:
            left = V((4.6, 30.4, 82.64))
            grip.glove(1, left, V((0.61, 0.14, 0.78)).normalized(), Y)
            anchor = left if role == "Caella" else V()
            transfer("hand.L", "hand.L", 0.91 if role == "Caella" else 1, anchor, anchor + Y * width)
    c.assemble()
    armament(role, width, cast)
    c.assemble()


def armament(role, width, cast):
    centre = grip.SWORD - Y * width
    bone = "hand.R"
    direction = grip.EDGE
    if role == "Ronnie":
        c.shield_and_blade("spare", V((5, 29, 86.34)), V((0.509, 0.86, 0.037)).normalized())
        for key in list(c.geometry):
            if key[0] == "spare":
                c.geometry.pop(key)
        old = V((0.287, -0.322, -1)).normalized()
        transfer(
            "sword",
            bone,
            1.0,
            V((5.84, -29.03, 86.28)),
            centre,
            old.rotation_difference(direction).to_matrix(),
        )
        return
    if role == "Caella":
        cast.wand()
        tip = centre + direction * 62.0
        transfer(
            "chest", bone, 1.0, V((16.55, -15.96, 143)), tip, Z.rotation_difference(direction).to_matrix()
        )
        span = 33.0
    elif role == "Rulo":
        cast.poleaxe()
        origin = V((-11, 26.1, 145))
        axis = V((-0.15, 0.39, 1)).normalized()
        transfer(
            "chest",
            bone,
            1.13,
            origin,
            centre + direction * 40.0,
            axis.rotation_difference(direction).to_matrix(),
        )
        span = 9.0
    else:
        span = 30.0
        head = centre + direction * span
        rig = studio.rig
        bpy.context.view_layer.objects.active = rig
        bpy.ops.object.mode_set(mode="EDIT")
        chain = rig.data.edit_bones.new("flail")
        chain.parent = rig.data.edit_bones[bone]
        chain.head = head
        chain.tail = head + V((8.44, -2.54, -18.22))
        bpy.ops.object.mode_set(mode="OBJECT")
        for i in range(7):
            p = head + V((1.14 * i, -0.34 * i, -2.19 * i))
            loop(("flail", "Steel"), p, 1.64, 0.4, X if i % 2 else Y, 14)
        p += V((1.6, -0.5, -5.12))
        bead(("flail", "Gunmetal"), p, (6.75, 6.75, 6.75), Z, 24, 16)
        for j in range(3):
            for k in range(7):
                a = (k + 0.5 * j) * tau / 7
                d = V((cos(a), sin(a), 0.83 * (j - 1))).normalized()
                lathe(("flail", "Edge"), p + 6.09 * d, d, [(0, 1.17), (3.41, 0.04)], 8)
    lathe((bone, "Oak"), centre, direction, [(-14, 1.35), (span, 1.28)], 22)
    for j in (-12, -6.7, 6.7, span - 1):
        lathe((bone, "Gilt"), centre + direction * j, direction, [(-0.69, 1.61), (0.69, 1.6)], 16)
    for j in range(-5, 6):
        loop((bone, "Hide"), centre + direction * j, 1.37, 0.24, direction, 16)


def brute():
    import minotaur as m

    widen(9, 5)
    m.muzzle()
    transfer("chest", "head")
    m.regalia(articulated=True)
    bodypiece("spine", "Ox", [(80, 13, 22), (90, 16, 25), (102, 16, 23), (112, 15, 22)], n=54, flute=0.04)
    bodypiece(
        "pelvis", "HideRed", [(72, 14, 23), (78, 16, 25), (89, 19, 27), (98, 16, 24)], n=54, flute=0.027
    )
    band("pelvis", "Iron", 91.4, 5.31, 19.37, 27.84, trim="Bronze")
    # Lamellar tassets with a torn central apron.
    for j in range(15):
        a = j * tau / 15
        bone = "pelvis" if j == 0 else "thigh.L" if j < 8 else "thigh.R"

        def panel(i, t):
            angle = a + 0.216 * i
            length = 33 if j == 0 else 17 + 2.1 * sin(j * 3)
            return V(
                (
                    (19.24 + t * 5.8) * cos(angle),
                    (28.43 + t * 6.4) * sin(angle),
                    92 - t * (length - 3.7 * i * i + 1.34 * cos(8 * i)),
                )
            )

        rows = [[panel(k / 8, t / 12) for k in range(-8, 9)] for t in range(13)]
        rings((bone, "Iron" if j % 2 else "HideRed"), rows, caps=False, periodic=False)
        cable((bone, "Bronze"), rows[-1], 0.36)
        for i in (-1, 1):
            cable((bone, "Bronze"), [panel(i, t / 16) for t in range(17)], 0.23)
            bead((bone, "Gold"), panel(i * 0.64, 0.12), 0.68)
    loop(("pelvis", "Bronze"), (20, 0, 83), 5.14, 0.92, X)
    for s in (-1, 1):
        side = ".L" if s == 1 else ".R"
        thigh = "thigh" + side
        shin = "shin" + side
        foot = "foot" + side
        fore = "forearm" + side
        hand = "hand" + side
        y = s * 16
        bodypiece(
            thigh,
            "Ox",
            [(45, 7.4, 7.96), (52, 9.78, 10.03), (66, 12.67, 12.13), (77, 13.1, 12.8), (88, 10, 11.4)],
            (1.4, y),
            n=44,
            flute=0.054,
        )
        bead((thigh, "Russet"), (5.3, y + s * 3, 68), (9.42, 9.81, 16.6), Z, 26, 14)
        bead((shin, "Ox"), (1.46, y, 49), (9.6, 9.31, 10.78), Z, 26, 15)
        bead((shin, "Iron"), (9.3, y, 49), (5.5, 8.91, 9.7), Z, 25, 16)
        lathe((shin, "Horn"), V((13, y, 48)), V((1, 0, 0.27)).normalized(), [(0, 3), (4, 2), (9, 0.06)], 16)

        # The hock curves backwards, the two toes spread forward from the fetlock.
        def flank(a, t):
            rad = (6.16 + 3.71 * t + 1.6 * sin(2 * t * pi) ** 2) * (1 + 0.046 * cos(a * 9))
            return V((0.82 - 8.7 * sin(pi * t) ** 2 + rad * cos(a), y + rad * 0.91 * sin(a), 8.34 + 41 * t))

        rings((shin, "Russet"), [[flank(k * tau / 48, i / 32) for k in range(48)] for i in range(33)])
        band(shin, "Iron", 29.33, 8.54, 11.74, 10.01, (-7.03, y), "Bronze")
        band(shin, "Bronze", 14.82, 3.36, 9.47, 8.93, (-1.1, y))
        bead((foot, "Coal"), (1.8, y, 9.93), (10.51, 9.51, 6.21), Z, 27, 14)
        for i in (-1, 1):
            bodypiece(
                foot,
                "Striae",
                [
                    (0.18, 12.94, 5),
                    (1.36, 13.85, 5.32),
                    (5.72, 12.73, 5.17),
                    (10.93, 8.97, 4.56),
                    (13, 6.97, 3.81),
                ],
                (6.61, y + i * 5.36),
                (-0.33, -0.051 * i),
                n=38,
                flute=0.04,
            )
        y = s * 38
        bead((fore, "Ox"), (1.37, 36 * s, 110), (10, 10, 11.3), Z, 26, 14)
        bodypiece(
            fore,
            "Ox",
            [(85, 7.6, 7.61), (93, 9.22, 9.21), (102, 11.37, 11.43), (110, 10.3, 10.47)],
            (2.54, y),
            (-0.07, -0.08 * s),
            n=48,
            flute=0.052,
        )
        band(fore, "Iron", 96, 14.8, 11.54, 11.84, (2.16, y), "Bronze", (-0.07, -0.08 * s))
        band(fore, "HideRed", 87.9, 5.82, 9.84, 10.1, (3, y), "Gold")
        for j in range(7):
            a = tau * j / 7
            d = V((cos(a), sin(a), 0))
            p = V((2.4, y, 97)) + d * 11.74
            bead((fore, "Bronze"), p, 1.72)
            lathe((fore, "Horn"), p, d + Z * 0.36, [(0, 1.56), (3, 0.94), (5, 0.05)], 10)
        bead((hand, "Ox"), (5, y, 80.97), (9.45, 8.21, 10.2), Z, 27, 14)
        for j in range(4):
            p = V((12.31 - 4.33 * j, y + 3.82 * s, 77 + 1.55 * cos(j * 1.46)))
            bead((hand, "Russet"), p, (2.93, 4.45, 6.27), Z, 20, 12)
            q = p - Z * 4.71 - Y * s * 3.16
            bead((hand, "Ox"), q, (2.8, 4.1, 3.32), Z, 17, 9)
            lathe((hand, "Horn"), q, -Y * s, [(0, 2.13), (4.7, 1.5), (7.14, 0.07)], 12)
        bead((hand, "Ox"), (11.81, y - s * 5.1, 80.88), (5.1, 4.3, 5.2), Z, 20, 10)
    c.assemble()
    studio.lamp("Embers", (59, 3, 87), 165000, 43, (1, 0.114, 0.039), (12, 0, 149))
    studio.scene.view_settings.exposure = -1.26
