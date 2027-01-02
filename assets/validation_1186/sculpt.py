"""Rest-space surfaces and articulated groups for the independent cast studies."""

from pathlib import Path
from functools import lru_cache
from math import pi, sin, cos, tau
import json, sys
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.spatial.transform import Rotation

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / "build/atelier1186"
sys.path.insert(0, str(HERE.parent / "validation_1182"))
import pack

X, Y, Z = np.eye(3)
V = np.asarray


def unit(a):
    return a / max(np.linalg.norm(a), 1e-9)


@lru_cache(None)
def pilot(name):
    with np.load(pack.OUT / name / "motion.npz") as d:
        return {k: d[k] for k in d.files}


@lru_cache(None)
def faces(rows, n, closed):
    i, j = np.mgrid[: rows - 1, : n if closed else n - 1]
    a = (i * n + j).ravel()
    b = (i * n + (j + 1) % n).ravel()
    return np.vstack([np.column_stack([a, b, b + n]), np.column_stack([a, b + n, a + n])]).astype("i4")


def lengthwise(v):
    return np.asarray(v, dtype=float).reshape(-1, 1, 1)


recipes = {
    label: r
    for labels, *r in json.loads((HERE.parent / "validation_1177/surfaces.json").read_bytes())["finishes"]
    for label in labels.split()
}


def tint(hexcode):
    return [(int(hexcode[i : i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4)]


def tilt(x=0, y=0, z=0):
    return Rotation.from_euler("xyz", [x, y, z], degrees=True).as_matrix()


class Mesh:
    def __init__(self):
        self.parts = []
        self.colors = {}
        self.joints = {}
        self.bone = "body"
        self.offset = np.zeros(3)
        self.axes = np.eye(3)
        self.sites = {}

    def paint(self, key, color, finish=""):
        self.colors[key] = [tint(color), recipes.get(finish)]
        return key

    def set(self, bone, origin=(0, 0, 0), axes=None):
        self.bone = bone
        self.offset = V(origin, dtype=float)
        self.axes = np.eye(3) if axes is None else V(axes)

    def add(self, mat, p, f):
        assert mat in self.colors, mat
        self.parts.append((self.bone, mat, (p @ self.axes.T + self.offset).astype("f4"), f))

    def grid(self, mat, points, closed=True, flip=False):
        p = np.asarray(points)
        f = faces(*p.shape[:2], closed)
        self.add(mat, p.reshape(-1, 3), f[:, ::-1] if flip else f)

    def oval(self, m, p, r, rot=None, n=20, h=13):
        a = np.arange(n) * tau / n
        b = np.linspace(-pi / 2, pi / 2, h)[:, None]
        q = np.stack(np.broadcast_arrays(np.cos(a) * np.cos(b), np.sin(a) * np.cos(b), np.sin(b)), 2) * r
        self.grid(m, (q if rot is None else q @ rot.T) + p)

    def path(self, m, points, r, n=10, steps=0, flat=1, up=None):
        # Parallel transport avoids twists at vertical sections and inflections.
        p = V(points, dtype=float)
        r = np.broadcast_to(r, (len(p),))
        if steps:
            t = np.linspace(0, len(p) - 1, steps)
            p = CubicSpline(np.arange(len(p)), p)(t)
            r = np.interp(t, np.arange(len(r)), r)
        tangents = np.gradient(p, axis=0)
        axes = []
        for u in tangents:
            d = unit(u)
            if up is None or abs(d @ up) > 0.999:
                up = X if abs(d @ X) < 0.8 else Y
            up = unit(up - (up @ d) * d)
            axes.append([up, np.cross(d, up)])
        a = np.arange(n) * tau / n
        q = np.column_stack([np.cos(a), flat * np.sin(a)]) @ V(axes)
        self.grid(m, p[:, None, :] + q * lengthwise(r))

    def loft(self, m, rings, n=32, steps=0, pleats=0, depth=0.04):
        # Each cross section is centre, front radius and side radius.
        rings = V(rings)
        if steps:
            rings = CubicSpline(np.arange(len(rings)), rings)(np.linspace(0, len(rings) - 1, steps))
        a = np.arange(n) * tau / n
        w = 1 + depth * np.cos(pleats * a) if pleats else 1
        self.grid(
            m,
            rings[:, None, :3]
            + np.stack(
                np.broadcast_arrays(
                    np.cos(a) * w * rings[:, 3, None], np.sin(a) * w * rings[:, 4, None], np.zeros(n)
                ),
                2,
            ),
        )

    def ring(self, m, z, rx, ry, r, x=0, y=0):
        self.path(m, [(x + rx * cos(a), y + ry * sin(a), z) for a in np.linspace(0, tau, 54)], r, 8, up=Z)

    def import_part(self, name, bone, mat, shape=None):
        src = pilot(name)
        tags = json.loads(str(src["palette"]))
        joints = list(src["joints"])
        f = src["faces"]
        mask = (src["bone"] == joints.index(bone)) & (src["material"] == list(tags).index(mat))
        selected = f[mask[f[:, 0]]]
        if not len(selected):
            return
        ix, tri = np.unique(selected.ravel(), return_inverse=True)
        p = src["position"][ix]
        self.colors.setdefault(mat, tags[mat])
        self.add(mat, p if shape is None else shape(p), tri.reshape(-1, 3).astype("i4"))

    def arrays(self):
        p = []
        f = []
        ids = []
        dye = []
        joints = []
        colors = {}
        n = 0
        for bone, mat, v, tri in self.parts:
            if bone not in joints:
                joints.append(bone)
            colors[mat] = self.colors[mat]
            p.append(v)
            f.append(tri + n)
            n += len(v)
            ids.append(np.full(len(v), joints.index(bone), "u1"))
            dye.append(np.full(len(v), list(colors).index(mat), "u1"))
        assert len(colors) <= 64 and len(joints) < 256
        return dict(
            position=np.concatenate(p),
            faces=np.concatenate(f),
            bone=np.concatenate(ids),
            material=np.concatenate(dye),
            joints=joints,
            palette=json.dumps(colors),
        )


def defaults(s, coat, light, dark):
    for name, hue, finish in [
        ("Coat", coat, "Sable"),
        ("Light", light, "Ash"),
        ("Dark", dark, "Umber"),
        ("Pitch", "17121a", ""),
        ("Eye", "d38434", ""),
        ("Glint", "fff6df", ""),
        ("Bone", "ebdbb9", "Hide"),
        ("Mouth", "542326", "Skin"),
        ("HornTip", "382c2a", "Hide"),
        ("GoldTrim", "cf9c50", "Brass"),
        ("Flesh", "ab7061", "Skin"),
        ("SteelTrim", "637586", "Steel"),
        ("Braid", "613b23", "Hide"),
    ]:
        s.paint(name, hue, finish)
