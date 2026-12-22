"""Bake the domestic catalogue from its original articulated meshes and colour swatches."""
import argparse
import json
import math
import struct
from pathlib import Path

from PIL import ImageColor
from campaign_atlas import ROOT
import domestic_fauna_sculpt as artisan
from wildlife_gait import letters, run_states
from generate_atlas_wildlife import build_model

SRC = ROOT/"src"
DATA = SRC/"caelum/data"
SKINS = SRC/"models/caelum/fauna"
PAGES = SRC/"graphics/caelum/domestic_fauna"
CATALOGUE = json.loads((ROOT/"assets/campaign/DOMESTIC_FAUNA.json").read_bytes())
WILD = {}
for source in ("ATLAS_NATIVE_FAUNA", "ATLAS_WILDLIFE"):
    WILD.update(json.loads((ROOT/f"assets/campaign/{source}.json").read_bytes())["species"])


def entries():
    serial = 0
    for kind, coats in CATALOGUE["coats"].items():
        for index, (suffix, es, en, palette) in enumerate(coats):
            serial += 1
            skin = kind.lower() + ("_" + suffix.lower() if index else "") + ".png"
            yield kind, kind+suffix, es, en, list(map(ImageColor.getrgb, ("#"+c for c in palette))), skin, f"D{serial:03}"


def text(path, source):
    path.write_text(source, encoding="utf8", newline="\n")


def homes():
    maps=CATALOGUE["homes"]
    rows=[entry for entries in maps.values() for entry in entries]
    positions=", ".join(str(value) for _,x,y,yaw in rows for value in (x,y,yaw))
    offsets=[]
    end=0
    for slots in maps.values():
        if not 0<len(slots)<31:
            raise ValueError("Each local population must fit its permanent slot mask")
        offsets.append(end)
        end+=len(slots)
    maps_literal=", ".join(map(json.dumps,maps))
    actors="\n".join(f'            case {i}:return "CaelumDomestic{row[0]}";' for i,row in enumerate(rows))
    sizes=", ".join(str(len(value)) for value in maps.values())
    offsets=", ".join(map(str,offsets))
    text(DATA/"CaelumDomesticAnimalHomes.zs", f'''// Generado desde los refugios domésticos publicados.
class CaelumDomesticAnimalHomes : Object
{{
    const REVISION=1;
    static int MapIndex(String mapName)
    {{
        static const String maps[]={{{maps_literal}}};
        for(int i=0;i<maps.Size();i++)if(maps[i]==mapName)return i;
        return -1;
    }}
    static int CountFor(int mapIndex)
    {{
        static const int sizes[]={{{sizes}}};
        return sizes[mapIndex];
    }}
    static int Offset(int mapIndex)
    {{
        static const int values[]={{{offsets}}};
        return values[mapIndex];
    }}
    static vector3 Spot(int mapIndex,int slot)
    {{
        static const int coordinates[]={{{positions}}};
        int i=(Offset(mapIndex)+slot)*3;
        return (coordinates[i],coordinates[i+1],coordinates[i+2]);
    }}
    static Class<Actor> Breed(int mapIndex,int slot)
    {{
        switch(Offset(mapIndex)+slot)
        {{
{actors}
        }}
        return null;
    }}
}}
''')


def make(geometry_only=False):
    from bake_world_figures import sheet

    actors = []
    models = []
    sprites = []
    tags = {"enu default": [], "es": []}
    PAGES.mkdir(exist_ok=True, parents=True)
    previous = None
    cameras=[]
    for kind, key, es, en, palette, skin, bank in entries():
        scale, pivot, _, _, head, body = artisan.landmarks(kind)
        options = {"palette": palette, "pivot": tuple(value*scale for value in pivot)}
        filename = kind.lower()+".md3"
        binary, texture = build_model(kind, species=options, artisan=artisan)
        if kind != previous:
            (SKINS/filename).write_bytes(binary)
        elif binary != (SKINS/filename).read_bytes():
            raise ValueError(f"Coat changed the skeleton of {kind}")
        previous = kind
        (SKINS/skin).write_bytes(texture)
        frames = letters(kind)
        if not geometry_only:
            for frame, letter in enumerate(frames):
                parts = [(f"models/caelum/fauna/{filename}", f"models/caelum/fauna/{skin}", {}, frame, (1,1,1))]
                sheet(parts, bank, letter, PAGES, sprites, density=3.2 if kind in artisan.BIRDS else 2)
        actor = "CaelumDomestic"+key
        models.append(f'Model {actor}\n{{\n    Path "models/caelum/fauna"\n    Model 0 "{filename}"\n'
                      f'    Skin 0 "{skin}"\n    CorrectPixelStretch\n    DontCullBackFaces\n'
                      + "".join(f'    FrameIndex {bank} {letter} 0 {i}\n' for i, letter in enumerate(frames)) + "}\n")
        minimum = struct.unpack_from("<3f", binary, 108)
        maximum = struct.unpack_from("<3f", binary, 120)
        runtime = WILD[CATALOGUE["movement"][kind]]
        length=maximum[0]-minimum[0]
        distance=round(length*1.65)
        pedestal=36 if kind in artisan.BIRDS else 0
        cameras.append(dict(key=key, name=es, sprite=bank, pedestal=pedestal, distance=distance,
                            pitch=round(math.degrees(math.atan2(41-pedestal-body[1]*scale/1.2,distance))),
                            framing=[round(head[0]*scale,2),round(head[1]*scale,2),round(length*.45,2),
                                     round(body[0]*scale,2),round(body[1]*scale,2),round(length*1.75,2)]))
        radius = math.ceil((maximum[1]-minimum[1])/2)
        label = "CA_DOMESTIC_"+key.upper()
        for locale, value in (("es", es), ("enu default",en)):
            tags[locale].append(f'{label} = "{value}";')
        running = "\n".join(run_states(kind, bank))
        actors.append(f'''class {actor} : CaelumDomesticAnimal
{{
    Default {{ Radius {radius}; Height {math.ceil(maximum[2])}; RenderRadius {math.ceil(max(-minimum[0],maximum[0]))+4}; Tag "${label}"; }}
    override double Stride() {{ return {runtime["step"]}; }}
    override double RangeFromHome() {{ return {runtime["range"]}; }}
    States
    {{
    Spawn: {bank} ABCD 8 {{ Observe(); }} Loop;
    Walk: {bank} EFGHIJKL 3 {{ Roam(); }} Loop;
{running}
    }}
}}
''')
        print(key, flush=True)
    text(DATA/"CaelumDomesticSpecies.zs", "\n".join(actors))
    text(DATA/"domestic_fauna.modeldef", "\n".join(models))
    text(ROOT/"assets/validation_domestic_fauna/framing.json",json.dumps(cameras,indent=2,ensure_ascii=False)+"\n")
    homes()
    if not geometry_only:
        text(DATA/"domestic_fauna.textures", "\n".join(sprites)+"\n")
    language = SRC/"LANGUAGE"
    before, start, rest = language.read_text("utf8").partition("// BEGIN DOMESTIC ANIMALS")
    after = rest.split("// END DOMESTIC ANIMALS", 1)[1] if start else "\n"
    block = "\n\n".join("["+locale+"]\n"+"\n".join(values) for locale, values in tags.items())
    text(language, before.rstrip()+"\n\n// BEGIN DOMESTIC ANIMALS\n"+block+"\n// END DOMESTIC ANIMALS"+after)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--geometry-only", action="store_true", help="Skip the software-sprite bake.")
    make(parser.parse_args().geometry_only)
