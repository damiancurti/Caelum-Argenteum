"""Fit original weapons and hands to the accepted costume studies."""

from pathlib import Path
import json, sys, re, hashlib
from math import sin, cos, tau, sqrt
import numpy as np
from scipy.spatial.transform import Rotation

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ART = ROOT / "assets/source/art"
OUT = ROOT / "build/armory1192"
sys.path.insert(0, str(HERE.parent / "validation_1186"))
from sculpt import X, Y, Z, unit, V, tilt, OUT as ATELIER
from forms import Work, model


def catalogue():
    # Use the same station order as the actual player bindings.
    gear = json.loads((ART / "worn_equipment_904/MODULES.json").read_bytes())
    poses = json.loads((ART / "held_grips_1022/POSES.json").read_bytes())["weapons"]
    labels = (
        (HERE.parent / "validation_v5_18_10/build_gallery.py")
        .read_text("utf8")
        .split('translations="')[1]
        .split('"')[0]
        .split("|")
    )
    code = (ROOT / "src/caelum/equipment/CaelumWeaponModel.zs").read_text("utf8")
    raw = (ROOT / "src/caelum/core/CaelumConstants.zs").read_text("utf8")
    ids = {k: int(v) for k, v in re.findall(r"const WEAPON_TYPE_(\w+) = (\d+);", raw)}
    single = {
        ids[n]
        for n in re.findall(
            r"CaelumConstants.WEAPON_TYPE_(\w+)",
            code.split("static bool IsSingleTierType(")[1].split("}")[0],
        )
    }
    out = []
    for m in gear:
        if m["category"] != "weapon" or not m["module"].endswith("_1"):
            continue
        i = len(out)
        assert m["module"] == f"w{i}_1"
        key = m["item"]
        style = poses[key][0]
        hands = 3 if style == "pair" else 2 if style in ("wide", "close", "bow") else 1
        suit = (
            84
            if key == "carbine"
            else 146
            if style in ("wide", "close", "pair")
            else 142
            if style in ("palm", "wand")
            else 145
        )
        out.append(
            dict(
                id=i + 1,
                title=labels[i],
                key=key,
                style=style,
                hands=hands,
                levels=1 if i in single else 3,
                suit=suit,
            )
        )
    assert len(out) == len(poses) == len(labels) == ids["COUNT"]
    return out


CAT = catalogue()
LENGTHS = [32, 24, 32]
GUNS = ("carbine", "shotgun", "crossbow")
HEAVY = ("war_axe", "halberd", "greatsword")


def basis(z, x=X):
    z = unit(V(z, dtype=float))
    if abs(z @ x) > 0.99:
        x = Y
    y = unit(np.cross(z, x))
    return np.column_stack((np.cross(y, z), y, z))


def matrix(p, R=np.eye(3), pivot=np.zeros(3)):
    m = np.eye(4)
    m[:3, :3] = R
    m[:3, 3] = p - R @ pivot
    return m


def attach(a, b, x, y):
    # Minimal swing between the original sleeve axis and the fitted endpoints.
    u, v = unit(b - a), unit(y - x)
    cross = np.cross(u, v)
    return matrix(
        x, Rotation.from_rotvec(unit(cross) * np.arctan2(np.linalg.norm(cross), u @ v)).as_matrix(), a
    )


def cuff(s):
    s.tube("Lining", -1, 2.9, 5.78, 5.04)
    s.ring("Seam", 2.56, 5.08, 5.08, 0.18)
    s.ring("Trim", 0.1, 5.77, 5.77, 0.27)


def fist(s, side, r, plate=False):
    # The positive X axis points back to the wrist. Fingers curl around Z.
    a = -side
    s.oval("Kid", (r + 2.18, 1.08 * a, 0), (4.06, 3.33, 4.94), tilt(z=12 * a))
    s.oval("Lining", (r + 4.64, 0.2 * a, 0), (3.65, 3.52, 3.82))
    for j in range(4):
        d = r + 1.07 + (j == 0) * 0.08
        z = 3.24 - j * 2.15
        pts = [(r + 2.42, 3.02 * a, z)]
        for t in np.linspace(0.75, 4.54 - j * 0.119, 12):
            pts.append((d * cos(t), a * d * sin(t), z + 0.34 * cos(t)))
        s.path(
            "Kid",
            pts,
            [1.31, 1.24, 1.16, 1.16, 1.11, 1.06, 1.09, 1.1, 1.01, 0.98, 0.98, 0.88, 0.57],
            12,
            28,
        )
        s.oval("Kid", pts[-1], (0.78, 0.91, 0.83), n=13, h=9)
        for t in (1.55, 2.51):
            c = V([d * cos(t), a * d * sin(t), z + 0.34 * cos(t)])
            s.oval("Blue" if plate else "Plait", c, (1.33, 1.26, 1.18), n=14, h=9)
            if plate:
                v = V([cos(t), a * sin(t), 0])
                s.oval("Trim", c + v * 0.77, (1.11, 1.08, 1.02), n=12, h=8)
                s.oval("Iron", c + v * 1.35, (0.68, 0.71, 0.69))
        s.path(
            "Seam",
            [(r + 3.91, 3.73 * a, z * 0.73), (r + 2.1, 4.03 * a, z), (r + 0.84, 3.57 * a, z)],
            0.082,
            6,
            7,
        )
    s.path(
        "Kid",
        [
            (r + 3.83, 0, 2),
            (r + 1.91, -2 * a, 3.47),
            (0.21, -(r + 1.52) * a, 3.73),
            (-1.79, -(r + 1.52) * a, 2.07),
            (-2.23, -(r + 0.76) * a, 1.15),
        ],
        [1.91, 1.75, 1.62, 1.48, 1.04],
        14,
        22,
    )
    s.oval("Kid", (-2.21, -(r + 0.76) * a, 1.15), (1.16, 1.31, 1.32))
    if plate:
        s.oval("Blue", (3, 4.04 * a, 0.21), (6.68, 3.14, 6.47))
        for j in range(4):
            z = 4.73 - j * 3.19
            s.oval("Iron", (-1.35, a * 3.93, z), (4, 3, 1.83), tilt(z=-19 * a))
            s.oval("Trim", (-4.47, 3.87 * a, z), (1.6, 1.86, 1.59), n=9, h=7)
        s.sun(4, 7.17 * a, 0, 3.71, a)
        for j in range(3):
            x = 7.5 + j * 2.42
            s.path("Blue", [(x - 2, 0, 0), (x + 1.18, 0, 0)], [6.68 + j * 0.47, 6.14 + j * 0.47], 24)
            s.path("Inlay", [(x - 1, 0, 0), (x - 0.56, 0, 0)], 6.67 + j * 0.47, 24)


def palm(s):
    s.oval("Kid", (-1, 0, -2.26), (6, 4.82, 2.49))
    for j in range(4):
        y = (1.5 - j) * 2.16
        x = 10 - abs(1.38 - j) * 1.18
        s.path(
            "Kid",
            [(1, y, -2.71), (4.1, y, -1.87), (7.3, y * 1.14, -1.42), (x, y * 1.16, -0.38)],
            [1.41, 1.19, 1.12, 0.79],
            12,
            17,
        )
        s.oval("Kid", (x, y * 1.16, -0.38), (0.96, 0.84, 0.91))
    s.path(
        "Kid",
        [(-4, 0, -1.92), (-3, 4.31, -1.88), (1, 5.27, -1.02), (2.93, 6.13, 0.88)],
        [2.1, 1.84, 1.36, 0.92],
        14,
        18,
    )
    s.oval("Kid", (2.93, 6.13, 0.88), 1.02)


def rifle_hand(s, front):
    # Underhand support on the fore-end. The other wrist sits behind the guard.
    x = 1.25 if front else 0
    s.oval("Kid", (x - 3.85, 0, 0), (2.86, 4.56, 5.22))
    for j in range(4):
        z = 3.14 - 2.09 * j
        if not front and j == 0:
            s.path(
                "Kid",
                [(-3, 2.04, 2.56), (-2.78, 2, 5.78), (-3.46, 1.06, 7.27), (-3.16, -0.34, 7.52)],
                [1.15, 1.02, 0.86, 0.72],
                11,
                19,
            )
            continue
        a = 1 if front else -1
        pts = [
            (x - 4, 0, z),
            (x - 2.67, 2.48 * a, z),
            (x - 0.21, 3.1 * a, z),
            (x + 1.45, 2.27 * a, z),
            (x + 2.21, 1.11 * a, z),
        ]
        s.path("Kid", pts, [1.19, 1.21, 1.13, 1.02, 0.82], 12, 22)
        s.oval("Kid", pts[-1], 0.96, n=12, h=9)
        s.oval("Plait", pts[1], (1.33, 1.27, 1.12))
    s.path(
        "Kid",
        [(x - 4, 0, -2), (x - 2.24, -a * 2.46, -1), (x + 0.21, -a * 3, 1), (x + 1.7, -a * 2.63, 3)],
        [2.03, 1.67, 1.43, 1.05],
        12,
        19,
    )
    s.oval("Kid", (x + 1.7, -a * 2.63, 3), 1.17)
    s.oval("Lining", (x - 5.41, 0, -2.59), (3.6, 3.81, 3.41))


def assemble(s, item):
    k = item["key"]
    a = np.load(ATELIER / "actors" / f"{item['suit']}.npz")
    cloth = json.loads(str(a["palette"]))
    # Reuse only the fitted body and sleeves, discarding both earlier hand banks.
    s.colors.update(cloth)
    fs = a["faces"]
    bones = a["bone"]
    mats = a["material"]
    vertices = a["position"]
    for j, b in enumerate(a["joints"]):
        if b.startswith("hand."):
            continue
        mask = bones[fs[:, 0]] == j
        s.set(str(b))
        for m in np.unique(mats[fs[mask, 0]]):
            ids, f = np.unique(fs[mask & (mats[fs[:, 0]] == m)], return_inverse=True)
            s.add(list(cloth)[m], vertices[ids], f.reshape(-1, 3).astype("i4"))
    s.set("weapon")
    model(s, k)
    for side, letter in [(-1, "R"), (1, "L")]:
        # Round the elbow where the two open sleeve sections separate on flexion.
        s.set("forearm." + letter)
        s.oval("Shell", (0, side * 25.1, 110), (7.48, 7.4, 7.52), n=28, h=18)
        s.oval("Piping", (2, 29 * side, 88.7), (6.17, 6.15, 1.32), n=26, h=8)
        s.set("wrist." + letter)
        cuff(s)
        s.set("hand." + letter)
        if k in GUNS:
            rifle_hand(s, side == 1)
        elif item["style"] == "palm" and side == -1:
            palm(s)
        else:
            r = 1.61
            if side == 1 and item["hands"] == 1 or item["hands"] == 3:
                r = 0.82
            elif k in ("halberd", "war_axe"):
                r = 1.93
            elif k == "longbow" and side == -1:
                r = 0.53
            fist(s, side, r, item["hands"] == 3)
    return a


def sockets(item, t, u):
    # World-space rigid transform and contact frames for each implement.
    k = item["key"]
    rest = 1 - u
    rock = sin(t * tau) * 0.88
    joint = V([23 + 7 * u, -30 + 4 * u, 99 + 20 * u + rock])
    vector = V([0.75 + 0.21 * u, -0.24, 0.58 - 0.54 * u])
    if k in GUNS:
        joint = V([15.35, -13.2, 123 + 12 * u + rock])
        vector = V([0.83 + 0.1 * u, 0.54 - 0.16 * u, 0.27 * rest + 0.06])
        frame = basis(vector, Z)
        return (
            joint,
            frame,
            [(joint, frame, V([-6.0, 0, -5.0])), (joint + frame[:, 2] * 24, frame, V([-5.0, 0.6, -4.0]))],
        )
    if k == "longbow":
        joint = V([42 + 2 * u, 7 + u * 2, 114 + 16 * u + rock])
        frame = tilt(x=5 * rest, z=43 - 3 * u)
        string = joint - frame[:, 0] * 33
        return joint, frame, [(string, frame @ tilt(z=172), X * 7), (joint, frame @ tilt(z=138), X * 7)]
    if k in HEAVY:
        joint = V([21 + 5 * u, -17, 103 + 10 * u + rock])
        vector = V([0.42 + 0.16 * u, 0.71, 0.62 - 0.39 * u])
    if k in ("spear", "javelin"):
        joint = V([17 + 17 * u, -30, 105 + 10 * u + rock])
        vector = V([0.89 + 0.11 * u, -0.05, 0.48 - 0.47 * u])
    if k in ("staff", "bell", "scepter", "effigy", "utility_staff", "bolas", "flail"):
        vector = V([0.28 + (0.33 if k in ("bell", "bolas") else 0.61) * u, -0.13, 0.96 - 0.59 * u])
        joint = V([26 + 7 * u, -28, 107 + 14 * u + rock])
    if item["style"] == "palm":
        joint = V([32 + 6 * u, -22, 112 + 13 * u + rock])
        frame = tilt(y=-4 + 4 * u, z=-9)
        slots = [(joint, frame, V([-6, 0, -3]))]
    elif item["hands"] == 3:
        frame = np.eye(3)
        slots = [
            (V([23 + 18 * u, -22, 119 + 12 * u + rock]), tilt(y=-11, z=170), X * 7),
            (V([32 - 9 * u, 18, 126 - 3 * u + rock]), tilt(y=6, z=197), X * 7),
        ]
    else:
        frame = basis(vector)
        slots = [(joint, frame @ tilt(z=184), X * 7)]
        if k in HEAVY:
            gap = 16 if k == "greatsword" else 27
            slots.append((joint + gap * frame[:, 2], frame @ tilt(z=141), X * 7))
    if len(slots) == 1:
        slots.append((V([10 + 5 * u, 31, 87 + 5 * u + rock]), tilt(y=-52, z=176), X * 7))
    return joint, frame, slots


def solve(shoulder, wrist, side):
    elbow0 = V([0, 25.1 * side, 110.0])
    wrist0 = V([2, 29.0 * side, 88.0])
    d = wrist - shoulder
    r = np.linalg.norm(d)
    upper = np.linalg.norm(elbow0 - V([0, 23 * side, 134]))
    lower = np.linalg.norm(wrist0 - elbow0)
    if not (5 < r < upper + lower + 0.1):
        raise ValueError((r, side, wrist))
    n = d / r
    pole = V([-0.56, side * 0.61, -1.0])
    f = (r * r + upper * upper - lower * lower) / (2 * r)
    elbow = shoulder + n * f + unit(pole - (pole @ n) * n) * sqrt(max(0.0, upper * upper - f * f))
    return elbow, elbow0, wrist0


def pose(item, src, frame, t, u):
    joints = list(src["joints"])
    bones = {str(b): src["matrices"][frame % 14, i] for i, b in enumerate(joints)}
    point, axes, hands = sockets(item, t, u)
    bones["weapon"] = matrix(point, axes)
    if item["key"] == "flail":
        v = unit(V([0.29 + u * 0.79, -0.18, -1 + u * 0.74]))
        bones["chain"] = matrix(point + axes[:, 2] * 36, basis(v))
    for (P, R, offset), letter, side in zip(hands, "RL", [-1, 1]):
        wrist = P + R @ offset
        start = V([0, 23 * side, 134.0])
        shoulder = start + V([0, 0, 0.4])
        elbow, elbow0, wrist0 = solve(shoulder, wrist, side)
        bones["upper_arm." + letter] = attach(start, elbow0, shoulder, elbow)
        bones["forearm." + letter] = attach(elbow0, wrist0, elbow, wrist)
        bones["wrist." + letter] = matrix(wrist, basis(wrist - elbow))
        bones["hand." + letter] = matrix(P, R)
    return bones


def study(item):
    s = Work()
    src = assemble(s, item)
    d = s.arrays()
    frames = []
    for action, n in enumerate(LENGTHS):
        for j in range(n):
            t = j / n
            u = [0.04 * (1 - cos(t * tau)), 0.72 + 0.03 * sin(t * tau), 0.5 - 0.5 * cos(t * tau)][action]
            poses = pose(item, src, round(14 * t), t, u)
            frames.append([poses[k] for k in d["joints"]])
    d.update(
        matrices=V(frames, dtype="f4"),
        length=np.array(LENGTHS),
        tics=np.array(LENGTHS),
        label=np.array(["Porte", "Preparación", "Gesto de uso"]),
    )
    return d


if __name__ == "__main__":
    from build import encode

    dest = OUT / "actors"
    dest.mkdir(parents=True, exist_ok=True)
    tests = [int(x) for x in sys.argv if x.isdigit()]
    for item in CAT:
        i = item["id"]
        if tests and i not in tests:
            continue
        try:
            data = study(item)
        except ValueError as e:
            print(item["key"], e, flush=True)
            raise
        path = dest / str(i)
        blob = encode(data)
        if "--check" in sys.argv:
            assert path.with_suffix(".iqm").read_bytes() == blob
            with np.load(path.with_suffix(".npz")) as previous:
                for key, val in data.items():
                    assert np.array_equal(previous[key], val), (i, key)
        else:
            np.savez(path.with_suffix(".npz"), **data)
            path.with_suffix(".iqm").write_bytes(blob)
        print(i, item["key"], len(data["faces"]), hashlib.sha256(blob).hexdigest()[:16], flush=True)
