"""Assemble a local GZDoom material overlay from existing project swatches."""

import hashlib
import json
import re
from collections import Counter, defaultdict

from catalog import HERE, OUT, SRC, expand, material, read, room

MODES = {
    "cloth": 0,
    "skin": 1,
    "hair": 2,
    "fur": 2,
    "scale": 3,
    "plume": 4,
    "membrane": 5,
    "iron": 6,
    "bark": 7,
    "spirit": 8,
    "horn": 9,
    "leather": 9,
}


def candidates():
    choices = defaultdict(Counter)
    for path, obj in json.loads((OUT / "models.json").read_bytes()).items():
        for tag, s, style in obj["parts"]:
            if not s:
                continue
            if "/" not in s:
                s = path.rsplit("/", 1)[0] + "/" + s
            choices[s][style] += 1
    raw = expand(SRC / "MODELDEF") + "\n" + "\n".join(room.bindings(i) for i in range(14))
    for b in re.findall(r"(?is)\bmodel\s+\w+\s*\{([^}]+)\}", raw):
        path = ""
        for m in re.finditer(r'(?i)\b(?:path\s+"([^"]+)"|skin\s+\d+\s+"([^"]+)")', b):
            if m[1]:
                path = m[1].strip("/") + "/"
            else:
                s = (path + m[2]).lower()
                if (
                    re.match(
                        r"models/caelum/(?:players|characters|residents|bull|folklore|troops|creatures|fauna|tarot|portraits)/",
                        s,
                    )
                    and s not in choices
                ):
                    choices[s][material(s, "", s, "cloth")] += 1
    for f in (SRC / "models/caelum/rig/town").glob("look*.png"):
        choices[f.relative_to(SRC).as_posix()]["cloth"] += 1
    return choices


def main():
    shader = read(HERE / "surfaces.fp")
    root = OUT / "overlay"
    dest = root / "shaders/cast1180"
    dest.mkdir(exist_ok=True, parents=True)
    library = json.loads(read(HERE.parent / "validation_1177/surfaces.json"))
    for _, _, path, expected in library["atlases"].values():
        assert hashlib.sha256((SRC.parent / path).read_bytes()).hexdigest() == expected
    gear = root / "models/cast1180/gear.png"
    gear.parent.mkdir(exist_ok=True, parents=True)
    gear.write_bytes((SRC.parent / library["atlases"]["equipment"][2]).read_bytes())
    gl = read(SRC / "GLDEFS")
    gl += "\n".join(read(SRC / f) for f in re.findall(r'#include "([^"]+)"', gl))
    existing = dict(re.findall(r'(?is)material\s+texture\s+"([^"]+)"\s*\{([^}]+)\}', gl))
    for style, mode in MODES.items():
        (dest / (style + ".fp")).write_text(f"#define FORM {mode}\n" + shader, "utf8", newline="\n")
    registered = []
    for skin, hits in sorted(candidates().items()):
        if not skin.startswith("models/caelum/") and skin != "graphics/ca_period/surfaces.png":
            continue
        if skin in existing or not (SRC / skin).is_file():
            continue
        style = hits.most_common(1)[0][0]
        if style == "eye" or skin.endswith(("/iris.png", "/dark.png", "/glow.png")):
            continue
        if re.search(r"/b\d+.png$", skin):
            style = "cloth"
        if "/bull/" in skin:
            style = "fur"
        if "/tarot/" in skin:
            style = "iron"
        if "/gear/" in skin:
            style = "iron"
        if skin.endswith("/domingo_skin.png"):
            style = "iron"
        registered.append(f'''material texture "{skin}"
{{
    texture study1180 "graphics/ca_period/portstudy.png"
    texture cloth1180 "models/caelum/rig/weave46.png"
    texture gear1180 "models/cast1180/gear.png"
    shader "shaders/cast1180/{style}.fp"
}}
''')
    (root / "GLDEFS").write_text("".join(registered), "utf8", newline="\n")
    # Preserve the live wardrobe, face and rat shader logic including the
    # existing detail coordinates. Add a broad key and a cool silhouette.
    for name in [
        "cast_cloth",
        "port_uniform",
        "cast_copper",
        "cast_tint",
        "cast_hands",
        "cast_king",
        "cast_king_hands",
        "rat_fur",
    ]:
        rel = "shaders/caelum/" + name + ".fp"
        src = read(SRC / rel)
        assert "void SetupMaterial(" in src
        fp = (
            src.replace("void SetupMaterial(", "void base1180(")
            + """
void SetupMaterial(inout Material material)
{
    base1180(material);
    vec3 eye=normalize(uCameraPos.xyz-pixelpos.xyz);
    vec3 normal=normalize(vWorldNormal.xyz);
    if(dot(eye,normal)<0.)normal=-normal;
    vec3 key=normalize(vec3(-.39,.83,.44));
    float facing=max(0.,dot(eye,normal));
    float edge=pow(1.-min(facing,1.),3.);
    float light=dot(key,normal);
    float spec=pow(max(0.,dot(key,reflect(-eye,normal))),12.);
    vec3 rgb=material.Base.rgb;
    float gloss=smoothstep(.25,.76,max(rgb.r,max(rgb.g,rgb.b)));
    rgb*=.83+.29*light+.08*facing;
    rgb+=vec3(.76,.84,.99)*.091*edge+vec3(1.,.85,.70)*(.025+.065*gloss)*spec;
    material.Base.rgb=clamp(rgb,0.,1.);
}
"""
        )
        (root / rel).parent.mkdir(exist_ok=True, parents=True)
        (root / rel).write_text(fp, "utf8", newline="\n")
    print(len(registered), "texture bindings plus eight retained shader extensions")


if __name__ == "__main__":
    main()
