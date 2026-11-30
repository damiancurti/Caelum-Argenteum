"""Register the author's 80 destinations, personal Tarot sources and regional artwork."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import re
import zipfile

ROOT = Path(__file__).resolve().parents[2]
REFERENCE = Path("assets/references/campaign_atlas_80_20261127/paquete")
CATALOGUE = REFERENCE / "catalogo/mapas.json"
MATERIALS = REFERENCE / "entornos/Caelum_48_materiales.pk3"
OPENING = {1: "mansion", 2: "sewers", 3: "port", 4: "buenos_aires"}


def destinations(root=ROOT):
    rows = json.loads((root / CATALOGUE).read_bytes())["mapas"]
    if [row["numero"] for row in rows] != list(range(1, 81)):
        raise ValueError("Expected the ordered 80 atlas destinations")
    existing = json.loads((root / "assets/map_catalogue/MAPS.json").read_bytes())["maps"]
    result = []
    for row in rows:
        sheet = row["numero"]
        lump = existing[OPENING[sheet]]["lump"] if sheet in OPENING else f"CAAT{sheet:02d}"
        if row["lump_vigente"] and lump != row["lump_vigente"]:
            raise ValueError(f"Opening lump mismatch on sheet {sheet}")
        if row["base_existente_para_revisar"] and lump != row["base_existente_para_revisar"]:
            raise ValueError(f"Existing destination mismatch on sheet {sheet}")
        result.append(dict(row, lump=lump))
    cards = [r["carta_id"] for r in result if r["carta_id"] is not None]
    if len(set(r["lump"] for r in result)) != 80 or sorted(cards) != list(range(78)):
        raise ValueError("Duplicate or missing destination or Tarot identity")
    if [r["carta_id"] for r in result[:3]] != [0, 36, 60] or cards[-1] != 21:
        raise ValueError("Protected opening or lunar source mismatch")
    if len({r["region_id"] for r in result}) != 30:
        raise ValueError("Expected 30 regional allocations")
    return result


def outputs(root=ROOT):
    rows = destinations(root)
    plan = json.loads((root / "assets/campaign/PROGRESSION.json").read_bytes())
    for index, chapter in enumerate(plan["chapters"]):
        major = [r["carta_id"] for r in rows if r["capitulo"] == index and r["carta_id"] is not None and r["carta_id"] < 22]
        if set(major) != set(chapter["major_essence_ids"]):
            raise ValueError(f"Major assignments differ in {chapter['id']}")
    with (root / REFERENCE / "catalogo/texturas.csv").open(encoding="utf-8-sig", newline="") as stream:
        aliases = [row["alias"] for row in csv.DictReader(stream)]
    if len(set(aliases)) != 48 or any(not set(row["materiales"]) <= set(aliases) for row in rows):
        raise ValueError("Unregistered regional material")
    outputs = {}
    with zipfile.ZipFile(root / MATERIALS) as source:
        definitions = source.read("TEXTURES")
        for alias in aliases:
            path = f"graphics/ca_atlas/{alias}.png"
            for namespace in ("Texture", "Flat"):
                if len(re.findall(fr'(?m)^{namespace} "{alias}"'.encode(), definitions)) != 1:
                    raise ValueError(f"Missing {namespace} binding for {alias}")
            outputs["src/" + path] = source.read(path)
        skies=json.loads((root/"assets/campaign/ATLAS_FIELD_DATA.json").read_bytes())["night_skies"]
        sky_blocks=[f'Texture "{name}", 1024, 256 {{ Patch "graphics/ca_atlas/{name}.png", 0, 0 }}'
                    for name in dict.fromkeys(skies.values())]
        outputs["src/caelum/data/campaign_atlas.textures"] = definitions+b"\n"+("\n".join(sky_blocks)+"\n").encode()
    names = ", ".join(json.dumps(r["lump"]) for r in rows)
    cards = ", ".join(str(r["carta_id"] if r["carta_id"] is not None else -1) for r in rows)
    outputs["src/caelum/data/CaelumAtlasData.zs"] = f'''// Generado a partir de las fichas regionales del autor.
class CaelumAtlasData : Object
{{
    const COUNT = 80;
    static clearscope String Destination(int sheet)
    {{
        static const String maps[] = {{{names}}};
        return sheet >= 1 && sheet <= COUNT ? maps[sheet-1] : "";
    }}
    static clearscope int Card(int sheet)
    {{
        static const int cards[] = {{{cards}}};
        return sheet >= 1 && sheet <= COUNT ? cards[sheet-1] : -1;
    }}
}}
'''.encode()
    provenance = {"issue": 906, "catalogue": CATALOGUE.as_posix(), "source": MATERIALS.as_posix(),
                  "archive_sha256": hashlib.sha256((root / MATERIALS).read_bytes()).hexdigest(),
                  "sha256": {path: hashlib.sha256(blob).hexdigest() for path, blob in outputs.items()}}
    outputs["assets/campaign/ATLAS_MATERIALS.json"] = (json.dumps(provenance, indent=2) + "\n").encode()
    return outputs


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    for name, blob in outputs().items():
        dest = ROOT / name
        if args.check:
            if not dest.is_file() or dest.read_bytes() != blob:
                raise SystemExit("Stale atlas resource: " + name)
        else:
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(blob)
    print("80 unique destinations, 78 Tarot sources, 30 regions, 48 materials")
