"""Bind the revised playable cast to the existing Caelum social skeleton and textures."""
import hashlib
import json
import sys
from types import SimpleNamespace

from build_prologue_cast import ROOT, SRC, MODEL, pack, reduce_surface
import numpy as np

sys.path.insert(0, str(ROOT / "assets/validation_1147"))
from motion import BONE, JOINTS, LONG_ARM, encode_iqm, sheet

# The manifest orders the playable pairs in CaelumAppearance.Identity order.
BODIES = (*range(1, 15), 106)
FOLDER = "models/caelum/social/cast"


def bind(joint, identity):
    if joint == "cape.upper":
        return BONE["chest"]
    if "." not in joint:
        return BONE[joint]
    limb, side = joint.split(".")
    limb = {"forearm": "fore", "upper_arm": "arm"}.get(limb, limb)
    if identity in range(4, 14) and side == "R" and limb in ("arm", "fore"):
        return LONG_ARM[("arm", "fore").index(limb)]
    return BONE[limb + side]


def fit(data, identity):
    joints = data["joints"].tolist()
    # The rehearsal's two hand meshes include the equipped items. Keep the
    # articulated palms from the social bank, including both thumbs and the index.
    skip = [i for i, name in enumerate(joints) if name.startswith("hand.")]
    assert len(skip) == 2
    data["faces"] = data["faces"][~np.isin(data["bone"][data["faces"]], skip).any(axis=1)]
    reduce_surface(data, 66 / float(data["position"][:, 2].max()))
    p, f, b = data["position"], data["faces"], data["bone"]
    assert not np.isin(b, skip).any()
    ids = np.zeros((len(p), 4), "u1")
    weights = np.zeros_like(ids)
    weights[:, 0] = 255
    for j in np.unique(b):
        name = joints[j]
        mask = b == j
        ids[mask, 0] = bind(name, identity)
        if name in ("chest", "cape.upper"):
            # Anchor low hems to the hips while leaving the shoulders free.
            ids[mask & (p[:, 2] < sheet.HIP[2]), 0] = BONE["pelvis"]
        if name.startswith("forearm.") or name.startswith("upper_arm."):
            side = name[-1]
            elbow = sheet.ELBOW[2]
            around = mask & (abs(p[:, 2] - elbow) < 5)
            weight = np.rint(255 * np.clip((p[around, 2] - elbow + 5) / 10, 0, 1)).astype("u1")
            ids[around, 0] = bind("upper_arm." + side, identity)
            ids[around, 1] = bind("forearm." + side, identity)
            weights[around, 0], weights[around, 1] = weight, 255 - weight
    x, y, z = p.T
    slot = data["material"].astype("i4")
    uv = np.stack([(slot % 8 + np.clip(.5+(y+.41*x)/360, .02, .98))/8,
                   (slot // 8 + np.clip(.26+(z-.27*x)/360, .02, .98))/8], axis=1)
    assert (weights.sum(1) == 255).all() and ids.max() < len(JOINTS)
    assert np.isfinite(p).all() and np.isfinite(uv).all()
    return encode_iqm([SimpleNamespace(positions=p[None], faces=f, uv=uv)], ids, weights, JOINTS)


def outputs():
    textures = []
    for key, (_, _, path, digest) in pack.atlas.items():
        tex = path[4:] if path.startswith("src/") else f"{MODEL}/{key}.png"
        assert hashlib.sha256((SRC / tex).read_bytes()).hexdigest() == digest
        textures.append(f'    texture {key}Tex "{tex}"')
    materials = []
    for index, station in enumerate(BODIES):
        with np.load(ROOT / f"build/atelier1186/actors/{station}.npz") as data:
            body = dict(data)
        yield f"{FOLDER}/p{index}.iqm", fit(body, index)
        if index < 14:
            # The customized head replaces the study head on this shell.
            with np.load(ROOT / f"build/atelier1186/actors/{station}.npz") as data:
                shell = dict(data)
            head = shell["joints"].tolist().index("head")
            shell["faces"] = shell["faces"][shell["bone"][shell["faces"][:,0]] != head]
            yield f"{FOLDER}/shell{index}.iqm", fit(shell, index)
        yield f"{FOLDER}/p{index}.png", (SRC / MODEL / "Domingo.png").read_bytes()
        shader = f"shaders/chapter/social{index}.fp"
        yield shader, pack.shader(json.loads(str(body["palette"]))).encode()
        materials.extend([f'material texture "{FOLDER}/p{index}.png"', "{",
                          *textures, f'    shader "{shader}"', "}"])
    yield "caelum/data/playable_social.gldefs", ("\n".join(materials)+"\n").encode()


if __name__ == "__main__":
    for path, raw in outputs():
        target = SRC / path
        if "--check" in sys.argv:
            if target.read_bytes() != raw:
                raise ValueError("Stale playable social asset " + path)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
        print(path, len(raw))
