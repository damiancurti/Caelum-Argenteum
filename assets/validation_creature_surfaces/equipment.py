"""Build a reversible GZDoom fitting-room material study for the equipped catalog."""

import hashlib
import json
from pathlib import Path
import re
import struct
import sys
from zipfile import ZipFile

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [
    str(ROOT / "assets/generators"),
    str(HERE.parent / "validation_v5_18_15"),
]
from character_mesh_frames import encode, read_model
from equipment_materials import SHEET, SURFACES, surface_kind
from refine_model_materials import gear_cells, cell_boxes, role
from fitting_room import binding, fixture
from package_model_art import write_member

GEAR = "models/caelum/players/gear"
TRIAL = "models/caelum/review50"
ART = ROOT / "assets/source/art/worn_equipment_904"


def layout(record, size, tier):
    # Inventory and fitted meshes share authored rectangles. Use normalized
    # coordinates so the enlarged robe takes the same material assignments.
    cells = cell_boxes(*size) if size == (384, 192) else gear_cells(record)

    def area(cell):
        x, y, r, b = cell[1]
        return (r - x) * (b - y)

    lines = []
    for name, box in sorted(cells, key=area, reverse=True):
        kind = surface_kind(name)
        if not kind and role(name) == "weave":
            kind = "linen"
        if name == "navy":
            kind = "wool"
        if name in {"blue", "red"}:
            kind = "leather"
        if name.startswith("paper_"):
            kind = "linen"
        if record["module"].startswith("a0_") and tier > 1 and name in {"trim", "seam"}:
            kind = "steel"
        if not kind:
            continue
        col, row = SURFACES[kind][:2]
        x, y, r, b = [v / size[i % 2] for i, v in enumerate(box)]
        lines.append(
            f"if(uv.x>={x:.7f} && uv.y>={y:.7f} && uv.x<{r:.7f} && uv.y<{b:.7f})id={row * 3 + col}.;"
        )
    if not lines:
        raise ValueError(record["module"])
    return "\n    ".join(lines)


def install(out, game, records):
    plate = SHEET.read_bytes()
    meta = json.loads(SHEET.with_name("SOURCE.json").read_bytes())
    if hashlib.sha256(plate).hexdigest() != meta["sha256"]:
        raise ValueError("Sheet changed")
    write_member(out, "textures/finish50.png", plate)
    template = (HERE / "equipment.fp").read_text("utf8")
    shaders = {}
    defs = []
    keys = {r["module"] for r in records}
    for record in records:
        key = record["module"]
        slot, idx, quality = binding(key)
        size = struct.unpack(">II", game.read(f"{GEAR}/{key}.png")[16:24])
        separate = slot == 0 and f"w{idx}_2" in keys
        for tier in [quality] if separate else (1, 2, 3):
            stem = key + (f"_t{tier}" if tier > 1 else "") + ".png"
            code = layout(record, size, tier)
            name = f"{TRIAL}/{stem}"
            if code not in shaders:
                shader = f"shaders/caelum/finish50_{len(shaders)}.fp"
                shaders[code] = shader
                write_member(out, shader, template.replace("REGIONS50", code).encode())
            original = GEAR + "/" + stem
            filtered = "filter/game-doom/" + original
            write_member(
                out,
                name,
                game.read(filtered if filtered in game.NameToInfo else original),
            )
            defs.append(
                f'material texture "{name}" {{ brightmap "textures/finish50.png" shader "{shaders[code]}" }}'
            )
    skin_count = len(defs)
    # The same #1046 wardrobe frames both sides of the comparison. Project
    # the weave in the coordinate system of this stationary turntable.
    swatch = SHEET.parent.parent / "character_clothing_1046"
    cloth = json.loads((swatch / "STUDY.json").read_bytes())
    fabric = (swatch / cloth["file"]).read_bytes()
    if hashlib.sha256(fabric).hexdigest() != cloth["sha256"]:
        raise ValueError("Clothing sheet changed")
    write_member(out, "textures/fabric50.png", fabric)
    weave = (HERE / "weave.fp").read_text("utf8")
    weave = replace_one(
        weave,
        "vec2 yarn=(uv*grid-cell-vec2(.035,.04))/vec2(.93,.92);",
        "vec2 yarn=vec2(.50,.04)+vec2(pixelpos.x-.36*pixelpos.z,1.092*pixelpos.y-.17*pixelpos.z)/65.;",
    )
    weave = replace_one(
        weave,
        "normalize(vWorldNormal.xzy)",
        "normalize(vec3(-vWorldNormal.z,vWorldNormal.x,vWorldNormal.y))",
    )
    write_member(
        out, "shaders/caelum/fabric50.fp", ("#define ROWS 4.0\n" + weave).encode()
    )
    for i in range(14):
        defs.append(
            f'material texture "models/caelum/players/b{i}.png" {{ brightmap "textures/fabric50.png" shader "shaders/caelum/fabric50.fp" }}'
        )
    defs.extend(
        f'material texture {name} {{ shader "shaders/caelum/room50.fp" }}'
        for name in ("FLAPARED", "FLAPISO", "FLATECH")
    )
    write_member(
        out,
        "shaders/caelum/room50.fp",
        b"""
void SetupMaterial(inout Material material)
{
    SetMaterialProps(material,vTexCoord.st);
    float height=1.-smoothstep(0.,118.,abs(pixelpos.y-40.));
    material.Base=vec4(mix(vec3(.052,.064,.074),vec3(.19,.205,.228),height),1.);
}
""",
    )
    hud = "caelum/hud/CaelumHUDOverlay.zs"
    src = game.read(hud).decode("utf8").replace("\r\n", "\n")
    hook = "    override void RenderOverlay(RenderEvent event)\n    {"
    write_member(
        out,
        hud,
        replace_one(
            src, hook, hook + '\n        if(level.MapName=="VESTIDOR")return;'
        ).encode(),
    )
    write_member(out, "GLDEFS", ("\n".join(defs) + "\n").encode())
    return skin_count, len(shaders)


def framing(row, game, art):
    key = row["module"]
    p = "models/caelum/held/players/" + key + ".md3"
    raw = art.read(p) if p in art.NameToInfo else game.read(GEAR + "/" + key + ".md3")
    xyz = np.concatenate([s.positions[0] for s in read_model(raw)]).astype(float)
    # For paired gloves the opposite hand hides some detail and doubles
    # the view width. Inspect the near side here. Z returns to the full fit.
    if key.startswith("a2_") or row["item"] == "giant_gauntlets":
        xyz = xyz[xyz[:, 1] < 0]
    xyz[:, 2] /= 1.2
    center = (xyz.min(0) + xyz.max(0)) * 0.5
    angle = -60 if key.startswith("w") else 43 if key.startswith("s") else -24
    if key.startswith("a2_") or row["item"] == "giant_gauntlets":
        angle = -68
    if key.startswith("a3_"):
        angle = -28
    tilt = 14 if key.startswith(("s", "w", "a3_")) else 7
    a, b = np.deg2rad([angle, tilt])
    right = np.array([-np.sin(a), np.cos(a), 0])
    up = np.array([-np.sin(b) * np.cos(a), -np.sin(b) * np.sin(a), np.cos(b)])
    offset = xyz - center
    depth = offset @ np.cross(right, up)
    radius = max(
        32.0,
        np.max(np.maximum(abs(offset @ right) * 1.83, abs(offset @ up) * 3.1) + depth),
    )
    factor = 0.87 if key.startswith("w") and row["item"] != "giant_gauntlets" else 0.76
    if key.startswith(("a0_", "a3_")):
        factor = 0.83
    return [*center, max(34.0, radius * factor), angle, tilt]


def replace_one(source, anchor, text):
    if source.count(anchor) != 1:
        raise ValueError("Fitting hook changed: " + anchor)
    return source.replace(anchor, text)


def slimmer_model(art, records):
    """Use the proportions of the existing long silhouette on the short mesh."""

    def artwork(label):
        stem = next(r["module"] for r in records if r["item"] == label)
        key = "models/caelum/held/players/" + stem + ".md3"
        parts = read_model(art.read(key))
        return stem, parts

    stem, parts = artwork("dagger")
    _, reference = artwork("sword")
    panel = parts[0]
    if not np.array_equal(panel.faces, reference[0].faces):
        raise ValueError("Review the matched art surfaces")

    def axes(points):
        local = points.astype(float) - points.astype(float).mean(0)
        basis = np.linalg.svd(local, full_matrices=False)[2]
        extent = np.ptp(local @ basis.T, axis=0)
        return basis, extent / extent[0]

    # Use the same local proportions in every pose. The leading axis,
    # the other surfaces, texture coordinates and pose indices remain fixed.
    ratio = axes(reference[0].positions[0])[1] / axes(panel.positions[0])[1]
    if not np.all((ratio[1:] > 0) & (ratio[1:] < 1)):
        raise ValueError("Unexpected reference")
    for pose in panel.positions:
        basis, _ = axes(pose)
        origin = pose.astype(float).mean(0)
        pose[:] = (
            np.rint((origin + (((pose - origin) @ basis.T) * ratio) @ basis) * 64) / 64
        )
    return stem, encode(stem, parts)


def study(script, game, art, records, cases, stem, silhouette):
    # Reuse the game's equipment binder verbatim apart from class and skin path.
    # Both branches therefore use the same pose, fit, visibility and tier rules.
    binder = game.read("caelum/character/CaelumWornEquipment.zs").decode("utf8")
    binder = replace_one(binder, "class CaelumWornEquipment", "class StudyEquipment50")
    binder = replace_one(binder, '"' + GEAR + '"', '"' + TRIAL + '"')
    previous = ""
    if silhouette:
        previous = replace_one(
            binder, "class StudyEquipment50", "class PriorEquipment51"
        )
    binder = replace_one(
        binder,
        "body.A_ChangeModel(",
        f'if(part==0 && mesh=="{stem}" && bank=="players")folder="{TRIAL}";\n        body.A_ChangeModel(',
    )
    poses = [(0, 0, 0, 0, 0, 0)] + [framing(r, game, art) for r in records]
    shots = ",".join(f"{q:.5f}" for pose in poses for q in pose)
    picks = ",".join(str(q) for case in cases for q in case[1:])
    hook = """bool preview50;
    override void NetworkProcess(ConsoleEvent e)"""
    script = replace_one(script, "override void NetworkProcess(ConsoleEvent e)", hook)
    # With the full capture table compiled into NetworkProcess, 4.14.2
    # lost subsequent manual selections. Leave that branch out of live rooms.
    capture_event = """if(e.Name=='study44')
        {
            static const int shots[]={PICKS50};
            int cursor=e.Args[0]*3;
            form=0;
            SelectItem(shots[cursor]);
            static const int slots50[]={SLOTS50};
            selectedTiers[slots50[item]]=shots[cursor+1];
            preview50=shots[cursor+2]!=0;
            rotation=0;
            combination=false;detail=true;still=true;hideHUD=true;
            Console.Printf("STUDY44 %d %d %d %d",e.Args[0],item,shots[cursor+1],preview50);
        }
        else """.replace("PICKS50", picks).replace(
        "SLOTS50",
        ",".join(["-1"] + [str(binding(r["module"])[0]) for r in records]),
    )
    script = replace_one(
        script,
        "if(e.Name=='outfit_portrait')",
        (capture_event if cases else "")
        + """if(e.Name=='finish50')preview50=!preview50;
        else if(e.Name=='outfit_portrait')""",
    )
    script = replace_one(
        script,
        "p.UpdateWorldCarbineVisual();",
        """// La comparación usa la pose quieta, sin el gesto de cambio de equipo.
        if(still){p.VisualWeaponKey=0;p.VisualGestureDuration=0;}
        p.UpdateWorldCarbineVisual();
        if(report)
        {
            int key=CaelumWornEquipment.WeaponKey(p);
            if(preview50)StudyEquipment50.Sync(p,key,true);
            else CaelumWornEquipment.Sync(p,key,true);
        }""",
    )
    script = replace_one(
        script,
        "eye.SetOrigin(eyePos,false);",
        """if(detail && !portrait && !seated && !onFloor && item>0 && form==0)
        {
            static const double shots50[]={VIEWS50};
            int frame50=ItemFor(chosen,kinds[item],selectedTiers[chosen]);
            int k=6*(frame50?frame50:item);
            direction=p.Angle+shots50[k+4]+rotation*30;
            pitch=shots50[k+5];
            double radius=shots50[k+3]*p.Scale.X;
            vector3 center50=(shots50[k+1]*p.Scale.X,-shots50[k]*p.Scale.X,shots50[k+2]*p.Scale.Y-eye.CameraHeight);
            eyePos=p.Pos+center50+(cos(direction)*cos(pitch),sin(direction)*cos(pitch),sin(pitch))*radius;
        }
        eye.SetOrigin(eyePos,false);
        eye.ClearInterpolation();""".replace("VIEWS50", shots),
    )
    script = replace_one(
        script,
        "if(onFloor && item>0)mode=",
        """if(!portrait && !onFloor)mode=mode..(preview50?"   |   Propuesta":"   |   Original").."   |   X: alternar";
        if(onFloor && item>0)mode=""",
    )
    if silhouette:
        script = replace_one(
            script, "else CaelumWornEquipment.Sync(", "else PriorEquipment51.Sync("
        )
        script = replace_one(
            script,
            "rotation=0;\n            combination=false;detail=true;still=true;hideHUD=true;",
            "rotation=e.Args[0]/6;\n            combination=false;detail=true;still=true;hideHUD=true;",
        )
        script = replace_one(
            script,
            "pitch=shots50[k+5];",
            """pitch=shots50[k+5];
            if(rotation==1){direction=p.Angle-105;pitch=0;}
            if(rotation==2){direction=p.Angle-22;pitch=-56;}""",
        )
    return script + "\n" + binder + "\n" + previous + "\n"


def prepare_room(
    game, folder, wardrobe, selection=(), *, interactive=False, silhouette=False
):
    records = json.loads((ART / "MODULES.json").read_bytes())
    base = [j for j, r in enumerate(records, 1) if binding(r["module"])[2] == 1]
    labels = [
        re.sub(r" \(T[123]\)$", "", r["label"])
        for r in json.loads((folder / "roster.json").read_bytes())
        if r["group"] == "Equipo"
    ]
    names = [
        [str(i), labels[j - 1], records[j - 1]["category"]] for i, j in enumerate(base)
    ]
    if len(labels) != len(records):
        raise ValueError("Equipment catalog mismatch")
    if len(set(selection)) != len(selection) or any(
        not 0 <= i < len(base) for i in selection
    ):
        raise ValueError("Select unique indices from the equipment list")
    (folder / "equipment.js").write_text(
        "window.equipment=" + json.dumps(names, ensure_ascii=False) + ";\n",
        encoding="utf8",
    )
    cases = (
        []
        if interactive
        else [
            (f"{i}-{tier - 1}-{side}", base[i], tier, side)
            for i in selection or range(len(base))
            for tier in (1, 2, 3)
            for side in range(2)
        ]
    )
    if silhouette:
        if selection:
            raise ValueError("The silhouette review has one subject")
        subject = next(j for j in base if records[j - 1]["item"] == "dagger")
        cases = [
            (f"{angle}-{tier - 1}-{side}", subject, tier, side)
            for angle in range(3)
            for tier in (1, 2, 3)
            for side in range(2)
        ]
    with (
        ZipFile(game) as z,
        ZipFile(game.with_name("caelum_art.pk3")) as art,
        ZipFile(wardrobe) as source,
        ZipFile(folder / "probe.pk3", "w") as out,
    ):
        stem, slim = slimmer_model(art, records)
        write_member(out, TRIAL + "/" + stem + ".md3", slim)
        for file in source.namelist():
            data = source.read(file)
            if file == "ZSCRIPT":
                data = study(
                    data.decode("utf8"), z, art, records, cases, stem, silhouette
                ).encode()
            write_member(out, file, data)
        count, layouts = install(out, z, records)
    if count != len(base) * 3:
        raise ValueError("Incomplete skin coverage")
    print(
        f"Equipment: {len(base)} items, {count} finishes, {layouts} layouts", flush=True
    )
    return [c[0] for c in cases]


def verify(report, cases, silhouette=False):
    """Match the requested finish and actual player slot to each ordered capture."""
    records = json.loads((ART / "MODULES.json").read_bytes())
    base = [
        (index, binding(record["module"])[:2])
        for index, record in enumerate(records, 1)
        if binding(record["module"])[2] == 1
    ]
    events = re.findall(
        r"STUDY44 (\d+) (\d+) (\d+) ([01])\s+FITTING form=0 resolved=0 item=(\d+) slots=[^\n]+\n"
        r"EQUIPMENT slot=(\d+) kind=(\d+) tier=(\d+) floor=0\s+(?:HELMET [^\n]+\n)?FITPOSE pose=(\d+) seated=0\s+Captured ([\d-]+)\.png",
        report,
    )
    if len(events) != len(cases):
        raise ValueError("Incomplete equipment capture log")
    poses = {}
    for j, (case, event) in enumerate(zip(cases, events, strict=True)):
        i, t, s = map(int, case.split("-"))
        if silhouette:
            i = next(
                q for q, (k, _) in enumerate(base) if records[k - 1]["item"] == "dagger"
            )
        index, (slot, kind) = base[i]
        expected = (j, index, t + 1, s, index, slot, kind, t + 1)
        if tuple(map(int, event[:8])) != expected or event[-1] != case:
            raise ValueError(("Wrong equipment", case, event, expected))
        if poses.setdefault((i, t), event[-2]) != event[-2]:
            raise ValueError(("Different poses", case))


def build(game, folder, selection, silhouette=False):
    wardrobe, _ = fixture(folder, game)
    return prepare_room(game, folder, wardrobe, selection, silhouette=silhouette)
