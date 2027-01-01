"""Encode the six review meshes and the sampled motion in an isolated GZDoom overlay."""

from pathlib import Path
from types import SimpleNamespace
import hashlib, json, sys, zipfile
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / "build/rehearsal1182"
sys.path[:0] = [str(ROOT), str(ROOT / "assets/generators")]
from player_iqm import encode_iqm
from assets.validation_1117.terminal import room

roles = ["Domingo", "Caella", "Argento", "Ronnie", "Rulo", "Minotauro"]
clips = json.loads((ROOT / "assets/source/art/domingo_3d_pilot/DESIGN.json").read_text("utf8"))[
    "export_actions"
]
labels = [
    "Respiración",
    "Caminar",
    "Correr",
    "Ataque",
    "Ataque a distancia",
    "Dolor",
    "Caída",
    "Levantarse",
    "Sentado",
    "Dormir",
    "Agachado",
    "Sentarse",
    "Ponerse de pie",
    "Acostarse",
    "Despertar",
    "Preparar salto",
    "Aterrizar",
    "En el aire",
    "Guardia",
    "Caminar en guardia",
    "Correr en guardia",
    "Preparar salto en guardia",
    "Aterrizar en guardia",
    "En el aire en guardia",
]
atlas = json.loads((HERE.parent / "validation_1177/surfaces.json").read_text("utf8"))["atlases"]
assert len(labels) == len(clips)


def encode(role):
    with np.load(OUT / role / "motion.npz") as f:
        points = f["position"]
        faces = f["faces"]
        slots = f["material"].astype(np.int32)
        bones = f["bone"]
        joints = f["joints"].tolist()
        matrices = f["matrices"]
        palette = json.loads(str(f["palette"]))
        source = int(f["full"])
    assert len(palette) <= 64 and len(matrices) == sum(len(d["frames"]) for d in clips.values())
    assert not np.any(np.ptp(slots[faces], axis=1))
    # Each virtual swatch has its own local UV projection in bind space.
    x, y, z = points.T
    u = (slots % 8 + np.clip(0.5 + (y + 0.41 * x) / 360, 0.02, 0.98)) / 8
    v = (slots // 8 + np.clip(0.26 + (z - 0.27 * x) / 360, 0.02, 0.98)) / 8
    part = SimpleNamespace(positions=points[None], faces=faces, uv=np.stack([u, v], 1))
    indices = np.zeros((len(bones), 4), np.uint8)
    indices[:, 0] = bones
    weights = np.zeros_like(indices)
    weights[:, 0] = 255
    rotation = matrices[:, :, :3, :3]
    translation = matrices[:, :, :3, 3]
    assert np.allclose(np.linalg.det(rotation), 1, atol=0.0001)
    result = encode_iqm([part], indices, weights, joints, (rotation, translation))
    start = 0
    moving = []
    held = []
    for name, clip in clips.items():
        stop = start + len(clip["frames"])
        delta = np.ptp(matrices[start:stop], axis=0)
        (moving if np.max(delta) > 0.0001 else held).append(name)
        start = stop
    data = dict(
        source_triangles=source,
        triangles=len(faces),
        vertices=len(points),
        joints=joints,
        materials=len(palette),
        samples=len(matrices),
        moving=moving,
        held=held,
        iqm_sha256=hashlib.sha256(result).hexdigest(),
    )
    return result, palette, data


def shader(palette):
    rows = []
    for row, (label, (tint, recipe)) in enumerate(palette.items()):
        rgb = ",".join(f"{x ** (1 / 2.2):.5f}" for x in tint)
        text = f"if(row=={row}){{ base=vec3({rgb}); "
        if recipe:
            key, x, y, mean, span, strength, _, kind = recipe
            nx, ny = atlas[key][:2]
            text += f"sheet={list(atlas).index(key)}; cell=vec2({x}.,{y}.); grid=vec2({nx}.,{ny}.); mean={mean}; span={float(span)}; strength={strength}; "
            text += (
                "kind="
                + str(["skin", "hair", "metal", "brass", "stitch", "fabric", "hide", "wood"].index(kind))
                + "; "
            )
        if label in ("Quartz", "Heat", "Core"):
            text += "glow=1.; "
        rows.append(text + "}")
    return (HERE / "review.fp").read_text("utf8").replace("ROW_SCHEDULE", "\n    else ".join(rows))


def build(target):
    io = []
    declarations = []
    models = []
    shaders = []
    report = {}
    offsets = []
    total = 0
    for clip in clips.values():
        offsets.append(total)
        total += len(clip["frames"])

    def key(i):
        return f"YQ{i // 26:02} {chr(65 + i % 26)}"

    frames = "\n".join(f"    FrameIndex {key(i)} 0 {i}" for i in range(total))
    banks = " ".join(f"YQ{i:02} A -1;" for i in range((total + 25) // 26))

    def put(path, payload):
        io.append((path, payload))

    put("maps/MAROOM.wad", room().replace(b"lightlevel=208", b"lightlevel=240"))
    for name, (_, _, path, digest) in atlas.items():
        data = (ROOT / path).read_bytes()
        assert hashlib.sha256(data).hexdigest() == digest
        put("models/review/" + name + ".png", data)
    for i, role in enumerate(roles):
        model, palette, item = encode(role)
        print(role, item["triangles"], len(item["moving"]), item["held"], flush=True)
        report[role] = item
        token = role.lower()
        put(f"models/review/{token}.iqm", model)
        put(f"models/review/{token}.png", (ROOT / atlas["weave"][2]).read_bytes())
        put(f"shaders/review/{token}.fp", shader(palette))
        shaders.append(f'material texture "models/review/{token}.png"\n{{')
        shaders.extend(f'    texture {key}Tex "models/review/{key}.png"' for key in atlas)
        shaders.append(f'    shader "shaders/review/{token}.fp"\n}}')
        models.append(f"""Model CAStudy1182_{i}
{{
    Path "models/review"
    DontCullBackFaces
    Model 0 "{token}.iqm"
    Skin 0 "{token}.png"
    Animation 0 "{token}.iqm"
{frames}
}}""")
        declarations.append(f"""class CAStudy1182_{i} : Actor
{{
    Default {{ Height 70; Radius 18; Scale 0.409091; +NOGRAVITY +NOINTERACTION }}
    States {{ Spawn: {banks} Stop; }}
}}""")
    script = (HERE / "room.zs").read_text("utf8")
    for name, items in dict(
        ROLES=roles,
        CLIPS=labels,
        FIRST=offsets,
        LENGTH=[len(x["frames"]) for x in clips.values()],
        TICS=[x["tics"] for x in clips.values()],
    ).items():
        script = script.replace("@" + name + "@", json.dumps(items, ensure_ascii=False)[1:-1])
    put("ZSCRIPT", 'version "4.14.2"\n' + "\n".join(declarations) + "\n" + script)
    put("GLDEFS", "\n".join(shaders))
    put("MODELDEF", "\n".join(models))
    put(
        "MAPINFO",
        'gameinfo { AddEventHandlers="CARehearsal1182" }\nmap MAROOM "Caelum - Ensayo" { nointermission }\n',
    )
    with zipfile.ZipFile(target, "w") as pk:
        for name, data in io:
            pk.writestr(zipfile.ZipInfo(name), data)
    return report


if __name__ == "__main__":
    path = OUT / "rehearsal.pk3"
    if "--check" in sys.argv:
        import io

        sink = io.BytesIO()
        report = build(sink)
        assert path.read_bytes() == sink.getvalue()
        assert report == json.loads((OUT / "rigs.json").read_text("utf8"))
        print("Overlay and rig report match.")
    else:
        (OUT / "rigs.json").write_text(json.dumps(build(path), indent=2) + "\n", "utf8")
