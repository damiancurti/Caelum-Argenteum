"""Bind the two native sky cylinders to the published regions and original art."""
import argparse
import json
import re
from pathlib import Path

from campaign_atlas import ROOT, destinations

ART = json.loads((ROOT / "assets/source/art/horizons_1095/scenery.json").read_bytes())
FIELD = json.loads((ROOT / "assets/campaign/ATLAS_FIELD_DATA.json").read_bytes())
ROWS = destinations()


def landscape(sheet):
    if sheet in ART["closed"] or str(sheet) in FIELD["night_skies"]:
        return 0
    if sheet in ART["inferno"]:
        return -1
    return ART["regions"][ROWS[sheet-1]["region_id"]]


def corridor(name):
    for prefix, region in ART["corridor"].items():
        if name.startswith(prefix):
            return ART["regions"][region]
    raise ValueError(name)


def skies(sheet, indent=" "):
    view = corridor(sheet) if isinstance(sheet, str) else landscape(sheet)
    if view <= 0:
        name = FIELD["night_skies"].get(str(sheet), "CABASKY")
        return f'sky1 = "{name}", 0'
    return ("\n" + indent).join([f'sky1 = "CAH{view:02d}D", 0', 'sky2 = "CCFAIR", 0', 'doublesky'])


def layer(name, source, start, tint, land=False, distance=1):
    width = ART["width"]
    height = ART["land_height" if land else "height"] * distance
    span = 512 / distance if land else 1024
    phase = width // 2 if land else width // 3
    # A reflected second half closes the cylinder without an exposed vertical seam.
    out = [f'Texture "{name}", {width*2}, {height}', '{',
           f'    XScale {width*2/span:.9f}', f'    YScale {height/256:.9f}']
    for i in range(3):
        out.append(f'    Patch "{source}", {width*i-phase}, {-start}')
        if i % 2 or tint:
            out.append('    {')
            if i % 2:
                out.append('        FlipX')
            if tint:
                out.append(f'        Blend {tint}')
            out.append('    }')
    return "\n".join(out + ['}', ''])


def bindings():
    lines = [layer("CC"+key, "graphics/ca_horizon/weather.png", *spec) for key, spec in ART["clouds"].items()]
    for i, (source, start, ground) in enumerate(ART["layers"], 1):
        patch = f"CHBAND{i:02d}"
        lines.append(f'Graphic "{patch}", {ART["width"]}, {ground+12} {{ Patch "graphics/ca_horizon/{source}.png", 0, {-start} }}')
        # Keep the ground at the same elevation while reducing both angular dimensions.
        distance = ART["tree_distance_scale"] if i in ART["tree_layers"] else 1
        anchor = ART["land_baseline"] * distance + (distance - 1) * ART["tree_ground_margin"]
        lines.extend(layer(f'CAH{i:02d}'+key, patch, ground-anchor, tint, True, distance)
                     for key, tint in ART["light"].items())
    lines.append('Texture "CAHELFL", 2172, 724 { Patch "graphics/ca_horizon/fire.png", 0, 0 }')
    lines.append('Flat "CAHELROK", 256, 256 { XScale 1 YScale 1 WorldPanning Patch "graphics/ca_atlas/CXROCTAL.png", 0, 0 }')
    return "\n".join(lines)+"\n"


def transport_sky(name):
    return skies(name, "").replace("\n", " ")


def registry():
    views = ", ".join(str(landscape(n)) for n in range(1, len(ROWS)+1))
    routes = "\n".join(
        f'        if(map.Left({len(prefix)})=="{prefix}")return {ART["regions"][region]};'
        for prefix, region in ART["corridor"].items())
    return f'''// Generado por regional_horizons.py. Solo presentación, sin efectos sobre el clima.
class CaelumSceneryData : Object
{{
    const CLOUD_COVER = {ART["cloud_cover"]};
    const WIND_SCROLL = {ART["wind_scroll"]};
    const TWILIGHT = {ART["twilight_hours"]};
    static clearscope int Corridor(String map)
    {{
{routes}
        return 0;
    }}
    static clearscope int Landscape(int sheet)
    {{
        static const int view[] = {{{views}}};
        return sheet>=1 && sheet<=view.Size()?view[sheet-1]:0;
    }}
}}
'''


def outputs():
    yield "src/caelum/data/regional_skies.textures", bindings()
    yield "src/caelum/data/CaelumSceneryData.zs", registry()
    names={"MAP03":3, "CABARRAS":3, "CABAIRES":4, "CABAPLAN":4, "TCOAST":"TCOAST"}
    names.update({f"CAAT{n:02}":n for n in range(5,81)})

    def declaration(match):
        name, indent = match[1], match[2]
        if name not in names:
            return match[0]
        return match[0].split("sky1 =")[0]+skies(names[name], indent)
    for filename in ("src/MAPINFO", "src/caelum/data/transport.mapinfo", "src/caelum/data/atlas_layouts.mapinfo"):
        before=(ROOT/filename).read_text("utf8")
        yield filename, re.sub(r'^map (\w+) [^{}]*\{[^{}]*?\n([ \t]+)sky1 = [^\n]+(?:\n[ \t]+sky2 = [^\n]+\n[ \t]+doublesky)?',
                               declaration, before, flags=re.M)
    filename = "src/caelum/data/transport_scenes.mapinfo"
    before = (ROOT / filename).read_text("utf8")
    yield filename, re.sub(r'^(map (\w+) [^{}]*\{ cluster=\d+ )sky1.*? music=',
                           lambda m: m[1]+transport_sky(m[2])+" music=", before, flags=re.M)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    check = parser.parse_args().check
    for name, content in outputs():
        path = ROOT / name
        if check:
            if path.read_text("utf8") != content:
                raise SystemExit("Stale " + name)
        else:
            nl = "\r\n" if path.exists() and b"\r\n" in path.read_bytes() else "\n"
            path.write_text(content, encoding="utf8", newline=nl)
    print(sum(landscape(n)>0 for n in range(1,81)), "outdoor sheets")
