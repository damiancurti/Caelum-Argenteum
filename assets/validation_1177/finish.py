"""Fit Caelum's existing surface studies to the low-guard review mesh in Blender and GZDoom."""

from pathlib import Path
import sys
import json
import hashlib
import bpy

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / "build/finish1177"
sys.path.insert(0, str(HERE.parent / "validation_1176"))
import grip
import captain as c
import studio

library = json.loads((HERE / "surfaces.json").read_text("utf8"))
atlases = library["atlases"]
kinds = ["skin", "hair", "metal", "brass", "stitch", "fabric", "hide", "wood"]


def engine():
    # The MD3 uses one swatch row per material in palette order.
    slots = list(c.materials)
    schedule = []
    used = set()
    for labels, atlas, x, y, mean, span, strength, _, kind in library["finishes"]:
        cols, rows, _, _ = atlases[atlas]
        assert 0 <= x < cols and 0 <= y < rows and mean > 0 and span > 0
        names = labels.split()
        assert not used.intersection(names)
        used.update(names)
        condition = " || ".join("row==" + str(slots.index(name)) for name in names)
        schedule.append(
            f"if({condition}) {{ sheet={list(atlases).index(atlas)}; cell=vec2({x}.,{y}.); grid=vec2({cols}.,{rows}.); mean={mean}; span={float(span)}; strength={strength}; kind={kinds.index(kind)}; }}"
        )
    assert set(slots) - used == {"Pupil", "Enamel", "Amber", "Line"}
    body = (HERE / "domingofinish.fp").read_text("utf8")
    body = body.replace("ROWCOUNT", f"{len(slots)}.").replace("ROWSCHEDULE", "\n    else ".join(schedule))
    (OUT / "finish.fp").write_text(body, "utf8", newline="\n")
    lines = ['material texture "models/trial/real.png"', "{"]
    lines.extend(f'    texture {key}Tex "models/trial/{key}.png"' for key in atlases)
    lines += ['    shader "shaders/caelum/finish1177.fp"', "}"]
    (OUT / "GLDEFS").write_text("\n".join(lines) + "\n", "utf8", newline="\n")
    print("MATERIALS", len(used), "/", len(slots), flush=True)


def surface(mat, img, size, x, y, mean, span, strength, relief, kind):
    nodes = mat.node_tree.nodes
    link = mat.node_tree.links.new
    p = nodes["Principled BSDF"]
    p.location = (850, 350)
    nodes["Material Output"].location = (1190, 350)

    def node(t, x, y):
        n = nodes.new("ShaderNode" + t)
        n.location = (x, y)
        return n

    def math(op, a, b, x, y, offset=None):
        n = node("Math", x, y)
        n.operation = op
        link(a, n.inputs[0])
        n.inputs[1].default_value = b
        if offset is not None:
            n.inputs[2].default_value = offset
        return n.outputs[0]

    # Mirrored repeat stays inside each swatch. Work in rest-space cm.
    coord = node("TexCoord", -2110, -555)
    uv = node("CombineXYZ", -1270, -659)
    for i, (axis, cell, count) in enumerate(
        [
            ((0.61, 1.0, 0.0), x, size[0]),
            ((-0.16, 0.07, 0.67 if kind == "hair" else 1.0), size[1] - 1 - y, size[1]),
        ]
    ):
        h = -566 - i * 270
        dot = node("VectorMath", -1900, h)
        dot.operation = "DOT_PRODUCT"
        link(coord.outputs["Object"], dot.inputs[0])
        dot.inputs[1].default_value = tuple(a / span for a in axis)
        mirror = math("PINGPONG", dot.outputs["Value"], 1.0, -1680, h)
        value = math("MULTIPLY_ADD", mirror, 0.914 / count, -1480, h, (cell + 0.043) / count)
        link(value, uv.inputs[i])
    tile = node("TexImage", -1070, -670)
    tile.image = img
    tile.label = f"{img.name}  /  {x + 1}, {y + 1}"
    link(uv.outputs[0], tile.inputs["Vector"])
    gray = node("RGBToBW", -760, -690)
    link(tile.outputs[0], gray.inputs[0])
    slope = strength * 1.76
    factor = math("MULTIPLY_ADD", gray.outputs[0], slope / mean, -565, -670, 1.0 - slope)
    factor = math("MAXIMUM", factor, 0.48 if kind == "skin" else 0.29, -368, -670)
    factor = math("MINIMUM", factor, 1.57 if kind == "skin" else 2.05, -176, -670)
    tint = node("MixRGB", 490, 364)
    tint.blend_type = "MULTIPLY"
    tint.inputs[0].default_value = 1.0
    link(p.inputs["Base Color"].links[0].from_socket, tint.inputs[1])
    link(factor, tint.inputs[2])
    link(tint.outputs[0], p.inputs["Base Color"])
    bump = node("Bump", 480, -126)
    bump.inputs["Strength"].default_value = relief
    bump.inputs["Distance"].default_value = 0.047
    link(p.inputs["Normal"].links[0].from_socket, bump.inputs["Normal"])
    link(factor, bump.inputs["Height"])
    link(bump.outputs[0], p.inputs["Normal"])


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    items = grip.prepare()
    paints = {}
    for key, (_, _, path, expected) in atlases.items():
        src = ROOT / path
        if hashlib.sha256(src.read_bytes()).hexdigest() != expected:
            raise ValueError(f"Unexpected source: {path}")
        img = bpy.data.images.load(str(src))
        img.colorspace_settings.name = "Non-Color"
        img.pack()
        paints[key] = img
    engine()
    for labels, atlas, *args in library["finishes"]:
        for name in labels.split():
            surface(c.materials[name], paints[atlas], atlases[atlas][:2], *args)
    grip.views(OUT)
    studio.picture("Retrato", -23, 148, 57, 57, 780 if "draft" in studio.args else 1250, 0.055, 3)
    studio.picture("Capa", 164, 86, 192, 170, 820 if "draft" in studio.args else 1330, 0.052)
    studio.view(13, 86, 189, 182, 1520, 0.04)
    if "save" in studio.args:
        import exchange

        exchange.editable(OUT, items, studio.rig, studio.cam, "Domingo-Texturas")


if __name__ == "__main__":
    main()
